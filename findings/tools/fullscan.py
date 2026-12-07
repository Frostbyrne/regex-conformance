#!/usr/bin/env python3
"""Run one single-class pattern as findall over EVERY scalar value (except NUL and surrogates) through a registered
harness, and compare against oracle models under a given UCD version.

usage: python3 -I findings/tools/fullscan.py <impl-name> <pattern> <ucd-ver> [flag ...]
prints the code points the engine matches/doesn't match versus each model in oracle/models.py (w_*) or a property.
"""
import glob, json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "oracle"))
import ucd as U  # noqa
import models as M  # noqa

def impl(name):
    for p in glob.glob(os.path.join(ROOT, "harness", "*", "impls.json")):
        for im in json.load(open(p))["impls"]:
            if im["name"] == name:
                return im, os.path.dirname(p)
    raise SystemExit("no impl " + name)

def engine_set(name, pat, flags):
    im, d = impl(name)
    cps = [c for c in range(1, 0x110000) if not 0xD800 <= c < 0xE000]
    got = set()
    p = subprocess.Popen(["nice", "-n", "19"] + im["cmd"], cwd=d, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    CH = 20000
    for i in range(0, len(cps), CH):
        chunk = cps[i:i + CH]
        s = "".join(map(chr, chunk))
        p.stdin.write((json.dumps({"op": "match", "cases": [{"re": pat, "flags": flags, "s": s, "mode": "findall"}]},
                                  ensure_ascii=False) + "\n").encode()); p.stdin.flush()
        r = json.loads(p.stdout.readline())["r"][0]
        if isinstance(r, str):
            raise SystemExit(r)
        for a, b in r["m"]:
            for k in range(a, b):
                got.add(chunk[k])
    p.stdin.close(); p.wait()
    return got, cps

if __name__ == "__main__":
    name, pat, ver = sys.argv[1:4]
    flags = sys.argv[4:] or ["u"]
    got, cps = engine_set(name, pat, flags)
    u = U.load(ver)
    print(f"{name} {pat!r} flags={flags}: engine matches {len(got)} code points (UCD {ver})")
    for mname in [m for m in dir(M) if m.startswith("w_")]:
        f = getattr(M, mname)
        try:
            exp = {c for c in cps if f(u, c)}
        except Exception as e:
            continue
        miss, extra = exp - got, got - exp
        print(f"  vs {mname:12s}: missing {len(miss):6d} extra {len(extra):6d}  e.g. missing {[hex(c) for c in sorted(miss)[:6]]} extra {[hex(c) for c in sorted(extra)[:6]]}")
