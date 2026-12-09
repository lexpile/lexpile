"""Print envelope fields of raw records (inspection)."""
import json, sys, glob, os
for p in sorted(glob.glob(sys.argv[1])):
    for l in open(p, encoding="utf-8"):
        r = json.loads(l)
        try:
            e = json.loads(r["stdout"])
        except ValueError:
            e = {}
        print(os.path.basename(p), r["item"], r["rc"], r["secs"], "apiKeySource=", r["apiKeySource"],
              sorted(e.keys()), e.get("usage"), list((e.get("modelUsage") or {}).keys()), (e.get("result") or "")[:160])
