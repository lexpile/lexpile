"""``lexpile oa review``: review a reply written by someone else (lane REVIEW, 10 December 2026).

The command line front of ``review.review``. It reads the reply (.txt, .md, .pdf through the record loader, .docx
through the standard library's zipfile), loads the matter, and runs one review:

- ``--no-model``: no model is called. A ``--reader-cache`` file supplies the reader's section readings and a
  ``--cache`` file the judge's verdicts; anything neither holds is listed as what would have been asked (kinds and
  counts) and left not judged. With no reader cache the code-only pass runs, and the reader calls that a live run
  would make are counted by section.
- a live run needs ``--max-calls N``: every model call (one CLI child each) is counted, and the run stops with an
  error before the call that would pass N.

Imported lazily by ``lexpile.cli`` (which holds the argument parser) so the document commands load nothing of
this package.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path


class CallBudgetExceeded(RuntimeError):
    pass


def read_reply(path: str | Path) -> str:
    """The reply's text. .txt and .md are read as UTF-8; .pdf goes through the record loader's page reader; .docx is
    read from word/document.xml with the standard library (paragraphs become lines; no formatting is kept)."""
    p = Path(path)
    ext = p.suffix.lower()
    if ext in (".txt", ".md", ".markdown", ""):
        return p.read_text(encoding="utf-8-sig")
    if ext == ".pdf":
        from .load.record import _pdf_pages
        pages = _pdf_pages(p)
        if pages is None:
            raise ValueError("no PDF reader is installed (PyMuPDF or pypdf): give the reply as .txt or .md")
        return "\n\n".join(t for t in pages if t)
    if ext == ".docx":
        with zipfile.ZipFile(p) as z:
            xml = z.read("word/document.xml").decode("utf-8")
        import html
        paras = []
        for para in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
            para = re.sub(r"<w:tab/>", "\t", para)
            para = re.sub(r"<w:br/>", "\n", para)
            paras.append(html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>(.*?)</w:t>", para, flags=re.S))))
        return "\n\n".join(x for x in paras if x.strip())
    raise ValueError(f"unsupported reply file type {ext!r}: use .txt, .md, .pdf or .docx")


_RID = re.compile(r"THE REJECTION THIS SECTION ANSWERS[^\n]*\n\s*(\w+):")


def prompt_key(prompt: str) -> str:
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


class CachedReader:
    """A reader that answers from a file: a JSON object keyed by the prompt's sha256, or (the form the examples keep)
    by the rejection id the section answers. A prompt the file does not hold is recorded in ``misses`` and answered
    by ``live`` if one is given, else with nothing (the section's sentences are then unread)."""

    def __init__(self, path: str | Path | None, live=None, name: str = ""):
        self.path = Path(path) if path else None
        self.data = json.loads(self.path.read_text(encoding="utf-8")) if self.path and self.path.exists() else {}
        self.live = live
        self.misses: list[str] = []
        self.hits = 0
        self.name = name or "cached reader"

    def __call__(self, prompt: str) -> list:
        k = prompt_key(prompt)
        m = _RID.search(prompt)
        rid = m[1] if m else None
        for key in (k, rid):
            if key and key in self.data:
                self.hits += 1
                return self.data[key]
        self.misses.append(rid or "(a section answering no single rejection)")
        if self.live is None:
            return []
        items = self.live(prompt)
        self.data[k] = items
        if self.path:
            self.path.write_text(json.dumps(self.data, indent=1, ensure_ascii=False), encoding="utf-8")
        return items


class CacheOnlyJudge:
    """The judge identity of ``claude_judge(model)`` (so cache keys match), answering nothing: a question the verdict
    cache does not hold is recorded and left not judged."""

    def __init__(self, model: str):
        from . import adapters as ad
        j = ad.claude_judge(model)
        for a in ("model", "prompt_version", "effort", "system_sha256"):
            setattr(self, a, getattr(j, a, None))
        self.asked: list[tuple[str, str]] = []  # (kind, question key)

    def __call__(self, q, lookup=None):
        try:
            k = q.key()
        except Exception:  # noqa: BLE001 - a key is only for counting distinct questions here
            k = q.label
        self.asked.append((q.kind, k))
        return None


def _count_calls(max_calls: int):
    """Wrap the adapters' runner so every CLI child is counted and the one past ``max_calls`` is refused."""
    from . import adapters as ad
    real = ad.cli_runner
    n = {"calls": 0}

    def runner(argv, stdin, timeout):
        if n["calls"] >= max_calls:
            raise CallBudgetExceeded(f"--max-calls {max_calls} reached; the review stops here")
        n["calls"] += 1
        return real(argv, stdin, timeout)
    ad.cli_runner = runner
    return n


def run(args) -> int:
    from . import adapters as ad
    from . import judge as J
    from .model import Matter
    from .review import review

    if not args.no_model and args.max_calls is None:
        print("a live review calls models: give --max-calls N (or --no-model to run from caches only)",
              file=sys.stderr)
        return 2
    m = Matter.from_json(args.matter)
    text = read_reply(args.reply)
    judge_model = args.judge_model or ad.DEFAULT_MODELS["judge"]
    reader_model = args.reader_model or ad.DEFAULT_MODELS["reader"]
    counted = None
    if args.no_model:
        def _refuse(*a, **k):
            raise RuntimeError("--no-model: a model call was attempted")
        ad.cli_runner = _refuse
        ad.call = _refuse
        judge = CacheOnlyJudge(judge_model)
        live_reader = None
    else:
        counted = _count_calls(args.max_calls)
        judge = ad.claude_judge(judge_model)
        live_reader = ad.claude_reader(reader_model)
    reader = None
    if args.reader_cache or live_reader is not None:
        reader = CachedReader(args.reader_cache, live_reader,
                              name=f"{reader_model} ({'cached readings' if args.no_model else 'live, cached'})")
    J.use_judge(judge, cache=args.cache, name=f"{judge_model} {ad.JUDGE_PROMPT}", strict=False)
    if args.no_model:
        J.config.cache_path = None  # a cache-only run never writes the verdict file
    J.use_record(m.record, bound=args.bound)
    try:
        rv = review(text, m, reader, name=Path(args.reply).name,
                    reader_name=getattr(reader, "name", "") if reader else "",
                    house_rules=args.house_rules)
    except CallBudgetExceeded as e:
        print(str(e), file=sys.stderr)
        return 3
    rep = rv.report(house_rules=args.house_rules)
    if args.report:
        Path(args.report).write_text(rep, encoding="utf-8")
    if args.json:
        out = rv.to_dict()
        out["certificate"] = rv.certificate()
        Path(args.json).write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(rv.summary_line(house_rules=args.house_rules))
    if args.no_model:
        asked = Counter(k for k, _ in set(judge.asked))
        print("--no-model: no model was called")
        if reader is None:
            secs = [s for s in rv.sections if s.label not in ("claim listing",)]
            print(f"  reader: no reader cache; a live run would read {len(secs)} section(s) in one reading "
                  f"(one reader call per section); the judge questions depend on that reading")
        else:
            print(f"  reader: {reader.hits} section(s) from the cache; would have asked for "
                  f"{len(reader.misses)}: {', '.join(reader.misses) or 'none'}")
        print(f"  judge: {len({e['key'] for e in J.config.log})} verdict(s) from the cache; would have asked "
              f"{sum(asked.values())}: " + (", ".join(f"{k} {n}" for k, n in sorted(asked.items())) or "none"))
    else:
        print(f"model calls: {counted['calls']} (cap {args.max_calls})")
    if not args.report:
        print()
        print(rep)
    return 0

