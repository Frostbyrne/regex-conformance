#!/usr/bin/env python3
"""Self-test harness: serves Python `re` (argv[1] == "re") or the `regex` module (argv[1] == "regex").
JSON lines in/out on stdin/stdout per PROTOCOL.md.  Python str offsets are already code points."""
import json
import sys
import unicodedata

ENGINE = sys.argv[1] if len(sys.argv) > 1 else "re"
if ENGINE == "regex":
    import regex as R
    FLAGS = {"i": R.IGNORECASE, "m": R.MULTILINE, "s": R.DOTALL, "x": R.VERBOSE, "u": R.UNICODE,
             "ascii": R.ASCII, "fullcase": R.FULLCASE, "v1": R.VERSION1, "uword": R.WORD}
    IMPL = "python-regex %s (Python %s; Unicode 18.0.0 per module README)" % (R.__version__, sys.version.split()[0])
else:
    import re as R
    FLAGS = {"i": R.IGNORECASE, "m": R.MULTILINE, "s": R.DOTALL, "x": R.VERBOSE, "u": R.UNICODE, "ascii": R.ASCII}
    IMPL = "python-re %s (Unicode %s)" % (sys.version.split()[0], unicodedata.unidata_version)


def spans(m):
    return [list(m.span(i)) if m.span(i) != (-1, -1) else None for i in range(1, (m.re.groups if hasattr(m, "re") else 0) + 1)]


def run(case):
    try:
        fl = 0
        for f in case.get("flags", []):
            if f not in FLAGS:
                return "err:unsupported flag " + f
            fl |= FLAGS[f]
        p = R.compile(case["re"], fl)
    except Exception as e:  # compile error
        return "err:compile:" + type(e).__name__ + ":" + str(e)[:200]
    try:
        s, mode = case["s"], case.get("mode", "search")
        if mode == "findall":
            ms = list(p.finditer(s))
        elif mode == "fullmatch":
            m = p.fullmatch(s)
            ms = [m] if m else []
        else:
            m = p.search(s)
            ms = [m] if m else []
        return {"m": [list(m.span()) for m in ms], "groups": spans(ms[0]) if ms else []}
    except Exception as e:
        return "err:runtime:" + type(e).__name__ + ":" + str(e)[:200]


def main():
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception as e:
            out.write(json.dumps({"error": "bad json: %s" % e}) + "\n")
            out.flush()
            continue
        op = req.get("op")
        if op == "info":
            resp = {"impl": IMPL, "flags": sorted(FLAGS)}
        elif op == "match":
            resp = {"r": [run(c) for c in req.get("cases", [])]}
        else:
            resp = {"error": "unknown op"}
        out.write(json.dumps(resp, ensure_ascii=False) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
