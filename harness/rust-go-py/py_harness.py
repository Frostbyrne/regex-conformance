#!/usr/bin/env python3
"""Harness for CPython `re` (argv[1] == "re"), the mrab `regex` module (argv[1] == "regex") and the `regex`
module with FULLCASE always on (argv[1] == "regex-fullcase").  JSON lines in/out per PROTOCOL.md.
Python str offsets are already code points (surrogates included, which UTF-8 engines cannot represent)."""
import json
import sys
import unicodedata

ENGINE = sys.argv[1] if len(sys.argv) > 1 else "re"
BASE = 0
if ENGINE in ("regex", "regex-fullcase"):
    import importlib.metadata
    import regex as R
    FLAGS = {"i": R.IGNORECASE, "m": R.MULTILINE, "s": R.DOTALL, "x": R.VERBOSE, "u": R.UNICODE,
             "ascii": R.ASCII, "fullcase": R.FULLCASE, "v1": R.VERSION1, "uword": R.WORD}
    dist = importlib.metadata.version("regex")
    IMPL = "python-regex %s%s (module __version__ %s; Python %s; Unicode %s)" % (
        dist, " +FULLCASE" if ENGINE == "regex-fullcase" else "", R.__version__, sys.version.split()[0],
        sys.argv[2] if len(sys.argv) > 2 else "?")
    if ENGINE == "regex-fullcase":
        BASE = R.FULLCASE
elif ENGINE == "re":
    import re as R
    FLAGS = {"i": R.IGNORECASE, "m": R.MULTILINE, "s": R.DOTALL, "x": R.VERBOSE, "u": R.UNICODE, "ascii": R.ASCII}
    IMPL = "python-re %s (Unicode %s)" % (sys.version.split()[0], unicodedata.unidata_version)
else:
    sys.exit("usage: py_harness.py re|regex|regex-fullcase [unicode-version]")


def groups(m):
    return [list(m.span(i)) if m.span(i) != (-1, -1) else None for i in range(1, m.re.groups + 1)]


def run(case):
    try:
        fl = BASE
        for f in case.get("flags", []):
            if f not in FLAGS:
                return "err:unsupported flag " + f
            fl |= FLAGS[f]
        p = R.compile(case["re"], fl)
    except RecursionError as e:
        return "err:compile:RecursionError:" + str(e)[:200]
    except Exception as e:
        return "err:compile:" + type(e).__name__ + ":" + str(e)[:200]
    try:
        s, mode = case["s"], case.get("mode", "search")
        if mode == "findall":
            ms = list(p.finditer(s))
        elif mode == "fullmatch":
            m = p.fullmatch(s)
            ms = [m] if m else []
        elif mode == "search":
            m = p.search(s)
            ms = [m] if m else []
        else:
            return "err:runtime:unknown mode " + str(mode)
        return {"m": [list(m.span()) for m in ms], "groups": groups(ms[0]) if ms else []}
    except Exception as e:
        return "err:runtime:" + type(e).__name__ + ":" + str(e)[:200]


def main():
    sys.setrecursionlimit(10000)
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            op = req.get("op")
            if op == "info":
                resp = {"impl": IMPL, "flags": sorted(FLAGS)}
            elif op == "match":
                resp = {"r": [run(c) for c in req.get("cases", [])]}
            else:
                resp = {"error": "unknown op"}
        except Exception as e:
            resp = {"error": "bad request: %s: %s" % (type(e).__name__, e)}
        # ensure_ascii keeps lone surrogates (legal in Python str) serialisable
        out.write(json.dumps(resp) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
