"""Lane CLAIMS: struck words out of the claims as examined, and column:line pinpoints of granted patents as candidate
paragraphs. Synthetic fixtures, no model, no network."""
import io
import json
import hashlib
import tarfile

from lexpile.patentprosecution.officeaction import Matter
from lexpile.patentprosecution.officeaction.load import claimmarks as cm
from lexpile.patentprosecution.officeaction.load import colline as cl
from lexpile.patentprosecution.officeaction.load.event import (_markers, clean_claim, load_event, patent_text,
                                                                write_atomic)

from test_event_loader import event, stub_reader  # noqa: F401  (the synthetic event folder and its reader)

# ------------------------------------------------------------------ an amended listing and its marked ST.96 copy
LAYER = ("CLM 00000001 2 4 2025-12-01 Listing of Claims: 1 1. (Currently amended) A container comprising: a base; a "
         "lid; and a hinge pivotally coupling the lid to the base a latch holding the lid. Currently amended 2 2. "
         "(Original) The container of claim 1, wherein the lid is transparent. Original 3 3. (Original) The container "
         "of claim 1, wherein teh hinge defines a pivot axis parallel to a rear edge of the base. Original 4 4. "
         "(Original) The container of claim 3, wherein the base is square. Original")

XML = ('<?xml version="1.0" encoding="utf-8"?><uspat:ClaimsDocument xmlns:uspat="u" xmlns:com="c" xmlns:pat="p" '
       'xmlns:uscom="s"><uspat:DocumentMetadata><uscom:DocumentCode>CLM</uscom:DocumentCode><uscom:ApplicationNumberText>'
       '00000001</uscom:ApplicationNumberText><uscom:OfficialDate>2025-12-01</uscom:OfficialDate></uspat:DocumentMetadata>'
       '<uscom:Heading>Listing of Claims:</uscom:Heading><uspat:Claims>'
       '<uspat:Claim><pat:ClaimNumber>1</pat:ClaimNumber><uspat:ClaimText>1. (<uspat:ClaimStatusCategory>Currently '
       'amended</uspat:ClaimStatusCategory>) A container comprising: a base; a lid; and <com:Ins>a hinge pivotally '
       'coupling the lid to the base</com:Ins> <com:Del>a latch hold</com:Del><com:Del>ing the lid</com:Del>. Currently '
       'amended</uspat:ClaimText></uspat:Claim>'
       '<uspat:Claim><pat:ClaimNumber>2</pat:ClaimNumber><uspat:ClaimText>2. (Original) The container of claim 1, '
       'wherein the lid is transparent. Original</uspat:ClaimText></uspat:Claim>'
       '<uspat:Claim><pat:ClaimNumber>3</pat:ClaimNumber><uspat:ClaimText>3. (Original) The container of claim 1, '
       'wherein teh hinge defines a pivot axis parallel to a rear edge of the base. Original</uspat:ClaimText>'
       '</uspat:Claim><uspat:Claim><pat:ClaimNumber>4</pat:ClaimNumber><uspat:ClaimText>4. (Original) The container of '
       'claim 3, wherein the base is square. Original</uspat:ClaimText></uspat:Claim></uspat:Claims>'
       '</uspat:ClaimsDocument>')

BEFORE = ("CLM 00000001 1 2 2024-01-01 1 1. A container comprising: a base; a lid; and a latch holding the lid. 2 2. The "
          "container of claim 1, wherein the lid is transparent. 3 3. The container of claim 1, wherein teh hinge "
          "defines a pivot axis parallel to a rear edge of the base. 4 4. The container of claim 3, wherein the base is "
          "square.")


def _amended_event(event):  # noqa: F811
    i = event / "inputs"
    (i / "02a_claims_as_examined.txt").write_text(LAYER, encoding="utf-8")
    (i / "05_earlier" / "2024-01-01_CLM_003.txt").write_text(BEFORE, encoding="utf-8")
    return event


def test_marked_document_read_with_its_markings():
    text, low = cm.st96_marked(XML)
    assert "<s>a latch holding the lid</s>" in text  # adjacent struck runs are one run, no space added inside a word
    assert "<u>a hinge pivotally coupling the lid to the base</u>" in text and low == 0
    assert "00000001" not in text  # the document metadata is not text
    segs = cm.marked_segments(text, _markers)
    assert sorted(segs) == [1, 2, 3, 4]
    new, _ = clean_claim(cm.new_view(segs[1]))
    old, _ = clean_claim(cm.old_view(segs[1]))
    assert new == "A container comprising: a base; a lid; and a hinge pivotally coupling the lid to the base."
    assert "a latch holding the lid" in old and cm.struck_runs(segs[1]) == ["a latch holding the lid"]


def test_load_removes_struck_words_from_the_marked_source(event, tmp_path):  # noqa: F811
    _amended_event(event)
    out = tmp_path / "real_00000001"
    out.mkdir()
    (out / cm.MARKED_FILE).write_text(XML, encoding="utf-8")
    load_event(event, out, reader=stub_reader, ocr=False)
    d = json.loads((out / "matter.json").read_text(encoding="utf-8"))
    c1 = next(c for c in d["claims"] if c["number"] == 1)
    assert c1["text"] == "A container comprising: a base; a lid; and a hinge pivotally coupling the lid to the base."
    assert "text_suspect" not in c1
    ev = d["source"]["claims_evidence"]["1"]
    assert ev["class"] == "marked source" and ev["struck"] == ["a latch holding the lid"]
    assert ev["previous"].startswith("every struck word is a word of claim 1")
    assert any(x.startswith("marked source:") for x in d["source"]["claims_cleaning"]["1"])
    assert any(c.startswith("CLAIMS: claim 1: struck words removed by code") for c in d["caveats"])
    assert d["source"]["files"]["claims_examined_marked"]["path"] == cm.MARKED_FILE
    ce = next(e for e in d["record"] if e["id"] == "claims-examined")
    assert "latch" not in ce["passages"]["claim 1"]
    # the reading's elements were held against the cleaned claim: the hinge element is mapped
    r1 = next(r for r in d["rejections"] if r["id"] == "R1")
    assert any(m["element"].startswith("1.") and m["reference"] == "smith" for m in r1["mappings"])
    # the later listing is a cross-check in matter.json only
    assert "claims_later_check" in d["source"]
    dv = json.loads((out / "matter.drafter.json").read_text(encoding="utf-8"))
    assert "claims_later_check" not in dv["source"] and dv["claims"][0]["text"] == c1["text"]
    first = (out / "matter.json").read_text(encoding="utf-8")
    load_event(event, out, reader=stub_reader, ocr=False)  # a rerun: the same matter
    assert (out / "matter.json").read_text(encoding="utf-8") == first


def test_without_a_marked_source_the_amended_claim_is_flagged(event, tmp_path):  # noqa: F811
    _amended_event(event)
    out = tmp_path / "real_00000001"
    load_event(event, out, reader=stub_reader, ocr=False)
    d = json.loads((out / "matter.json").read_text(encoding="utf-8"))
    c1 = next(c for c in d["claims"] if c["number"] == 1)
    assert "a latch holding the lid" in c1["text"]  # not removed: nothing proves which words were struck
    assert c1["text_suspect"] and "cannot show strike-through" in c1["text_suspect"][-1]
    assert any("claim 1: SUSPECTED STRUCK WORDS" in c for c in d["caveats"])
    assert not any(c.get("text_suspect") for c in d["claims"] if c["number"] != 1)  # original claims are not flagged


def test_a_marked_source_that_is_not_the_listing_is_not_used(event, tmp_path):  # noqa: F811
    _amended_event(event)
    out = tmp_path / "real_00000001"
    out.mkdir()
    (out / cm.MARKED_FILE).write_text(XML.replace("a lid; and", "a cover; and"), encoding="utf-8")
    load_event(event, out, reader=stub_reader, ocr=False)
    d = json.loads((out / "matter.json").read_text(encoding="utf-8"))
    ev = d["source"]["claims_evidence"]["1"]
    assert ev["marked_source"].startswith("not used") and ev["class"] == "flagged"


def test_reconstruction_only_where_the_action_decides_it():
    prev = "The station of claim 1, wherein the welding data relates to an input voltage of the supply."
    cur = "The station of claim 1, wherein the welding data relates to is representative of an input voltage of the supply."
    action = ("Regarding claim 4, Smith teaches the station of claim 1, wherein the welding data is representative of an "
              "input voltage of the supply (para 3).")
    text, notes, struck = cm.reconstruct(cur, prev, action)
    assert text == "The station of claim 1, wherein the welding data is representative of an input voltage of the supply."
    assert struck == ["relates to"] and "the only candidate" in notes[0]
    text, notes, struck = cm.reconstruct(cur, prev, "Claim 4 is rejected.")  # the action does not quote it: no guess
    assert text is None and "0 candidates" in notes[0]


def test_detector_signs_and_fragments():
    vocab = cm.vocabulary("The relative landmark of a welding torch. k = 3 g", ["determining a relati ve distance",
                                                                                  "the landmar k and the landmark"])
    assert vocab.is_word("landmark") and not vocab.is_word("landmar", "k") and not vocab.is_word("k")
    t, log = cm.repair_fragments("the landmar k and a relati ve distance", vocab)
    assert t == "the landmark and a relative distance" and len(log) == 2
    s = cm.suspects("based on the angles. calculating the location of the landmar k.", "", vocab)
    assert any("lower case after a period" in x for x in s) and any("landmar k" in x for x in s)
    # a gap in the action's quotation flags an amended claim only, and only old words next to inserted words
    prev = "the station of claim 1 wherein the welding data relates to an input voltage or an input current of the power"
    cur = ("the station of claim 1 wherein the welding data relates to is representative of an input voltage or an input "
           "current of the power")
    action = ("Smith: the station of claim 1 wherein the welding data is representative of an input voltage or an input "
              "current of the power")
    assert any("relates to" in x for x in cm.suspects(cur, action, vocab, amended=True, previous=prev))
    assert not cm.suspects(cur, action, vocab, amended=False)


def test_projection_of_an_element():
    old = "wherein the welding data relates to is representative of an input voltage, and a gas"
    new = "wherein the welding data is representative of an input voltage, and a gas"
    assert cm.project(old, new, "wherein the welding data relates to is representative of an input voltage") == \
        "wherein the welding data is representative of an input voltage,"  # whole tokens: the comma comes along
    assert cm.project(old, new, "relates to") is None


def test_marked_source_from_the_paced_paths_cache(tmp_path):
    cache, case = tmp_path / "netcache", tmp_path / "case"
    case.mkdir()

    def put(url, data):
        h = hashlib.sha256(url.encode()).hexdigest()
        (cache / h[:2]).mkdir(parents=True, exist_ok=True)
        (cache / h[:2] / h).write_bytes(data)
    xurl = "https://api.uspto.gov/api/v1/download/applications/00000001/DOC1/xmlarchive"
    put(cm.ODP_DOCUMENTS.format(app="00000001"), json.dumps({"documentBag": [
        {"documentCode": "CLM", "officialDate": "2025-12-01T00:00:00", "documentIdentifier": "DOC1",
         "downloadOptionBag": [{"mimeTypeIdentifier": "XML", "downloadUrl": xurl}]}]}).encode())
    assert cm.marked_source_from_cache(case, "00000001", "2025-12-01", cache)["status"] == "missing"
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        data = XML.encode()
        info = tarfile.TarInfo("00000001/DOC1/x.CLM.XML")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))
    put(xurl, buf.getvalue())
    got = cm.marked_source_from_cache(case, "00000001", "2025-12-01", cache)
    assert got["status"] == "written" and got["struck"] == 2
    assert (case / cm.MARKED_FILE).read_text(encoding="utf-8") == XML
    assert json.loads((case / cm.MARKED_META).read_text(encoding="utf-8"))["document"] == "DOC1"


def test_write_atomic_leaves_no_temporary_file(tmp_path):
    write_atomic(tmp_path / "a.json", "{}")
    write_atomic(tmp_path / "a.json", b"[]")
    assert (tmp_path / "a.json").read_bytes() == b"[]" and [p.name for p in tmp_path.iterdir()] == ["a.json"]


# ------------------------------------------------------------------ granted patents: issued claims, column:line
def _items(n=40, size=600):
    out = [{"heading": True, "text": "BACKGROUND"}]
    for i in range(n):
        out.append({"heading": False, "text": f"Paragraph {i} " + " ".join(f"w{i}x{j}" for j in range(size // 8))})
    return out


def test_parse_colline_forms():
    assert cl.parse_colline("col. 16, l 48-61") == (16, 48, 61)
    assert cl.parse_colline("16:48-61") == (16, 48, 61)
    assert cl.parse_colline("column 3, lines 1 to 5") == (3, 1, 5)
    assert cl.parse_colline("[0035]") is None and cl.parse_colline("col. 3, l. 99") is None


def test_colline_uncalibrated_is_offered_to_no_check():
    items = _items()
    passages = {f"[{i + 1:04d}]": it["text"] for i, it in enumerate(items[1:])}
    rec = cl.resolve_pinpoints(items, passages, [{"where": "col. 3, ll. 10-20", "examiner_words": "claim words only",
                                                  "element": "1.a"}])
    p = rec["pinpoints"]["col. 3, ll. 10-20"]
    assert not rec["calibrated"] and not rec["offered"] and p["status"].startswith("not calibrated")
    assert 0 < len(p["candidates"]) <= cl.MAX_CANDIDATES and p["candidates_in_window"] >= len(p["candidates"])


def test_colline_calibrated_by_the_examiners_quoted_words():
    items = _items()
    passages = {f"[{i + 1:04d}]": it["text"] for i, it in enumerate(items[1:])}
    lay = cl.layout(items, cl.CENTRE["chars_per_line"], 66, 3, 3)
    target = 21  # an item whose first line, under the central constants, gives the cite
    col, line = int(lay[target][0] // 66) + 1, int(lay[target][0] % 66) + 1
    quote = " ".join(items[target]["text"].split()[3:12])
    where = f"col. {col}, ll. {line}-{line + 3}"
    rec = cl.resolve_pinpoints(items, passages, [{"where": where, "examiner_words": f"teaches {quote} ({where})",
                                                  "element": "1.a"}])
    p = rec["pinpoints"][where]
    assert rec["calibrated"] and rec["offered"] and rec["anchors"]
    assert p["by_examiner_quoted_words"] == f"[{target:04d}]" and p["status"] == "by the examiner's quoted words"
    assert f"[{target:04d}]" in [c["key"] for c in p["candidates"]]


def test_patent_text_keys_the_issued_claims(tmp_path):
    from lexpile.patentprosecution.officeaction.load.event import reference_passages_event
    t = patent_text(label="US1B2 (Box)", number="US1B2", application="16/000,001", issued="2024-01-02", source="test",
                    abstract="A box.", paragraphs=[("[0001]", "A box has a lid."), ("[0002]", "The lid is clear.")],
                    paragraph_source="publication US20200000001A1 of the same application 16/000,001",
                    claims=[(1, "1. A box comprising a clear lid."), (2, "The box of claim 1.")],
                    publication="US20200000001A1")
    passages, notes = reference_passages_event(t, "grant", claims_issued=True)
    assert passages["claim 1"] == "A box comprising a clear lid." and passages["[0002]"] == "The lid is clear."
    assert not notes
