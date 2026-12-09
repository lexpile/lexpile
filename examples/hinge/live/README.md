# Stored record of a live run (8 December 2026)

These files are the outputs of `examples/hinge_live.py` as it ran on 8 December 2026 with a live model judge,
kept as a record. They predate the rename: the package was then called `patents` and the document format
OpenLaw, and the file names and the `package` field say so.

The certificates here are at the "file" level and read `"compiles": false`. That is by design. The file level
requires, besides the judge's verdicts, that a person has confirmed the office action was read into the record
correctly, and nobody has done that for this fictional case. At the "draft" level the response compiles; see
`examples/hinge/argue.certificate.json`, which `python examples/hinge_response.py` rewrites.
