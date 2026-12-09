"""Build PAPER.html and PAPER.pdf from PAPER.md (needs `pip install markdown` and Microsoft Edge)."""
import pathlib, subprocess, sys, markdown
here = pathlib.Path(__file__).resolve().parent
md = (here / "PAPER.md").read_text(encoding="utf-8")
body = markdown.markdown(md, extensions=["tables"])
css = """
@page { size: Letter; margin: 1in; }
body { font-family: Georgia, 'Times New Roman', serif; font-size: 11pt; line-height: 1.4; max-width: 6.5in; margin: auto; }
h1 { font-size: 17pt; line-height: 1.2; } h2 { font-size: 13pt; margin-top: 1.4em; } h3 { font-size: 11.5pt; }
table { border-collapse: collapse; font-size: 9.5pt; margin: 0.8em 0; width: 100%; }
th, td { border-top: 1px solid #999; border-bottom: 1px solid #999; padding: 3px 6px; text-align: left; vertical-align: top; }
th { border-top: 2px solid #000; border-bottom: 1px solid #000; }
code { font-family: Consolas, monospace; font-size: 9.5pt; }
tr, li { page-break-inside: avoid; } h2, h3 { page-break-after: avoid; }
"""
html = f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>What Can Be Checked in an AI-Drafted Patent Response</title><style>{css}</style></head><body>{body}</body></html>"
(here / "PAPER.html").write_text(html, encoding="utf-8")
edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
subprocess.run([edge, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={here / 'PAPER.pdf'}", (here / "PAPER.html").as_uri()], check=True, timeout=120)
print("ok", (here / "PAPER.pdf").stat().st_size)
