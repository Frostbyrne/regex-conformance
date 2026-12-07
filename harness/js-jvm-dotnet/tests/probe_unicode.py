"""Probe which UCD version each harness's \\p{Cn} (unassigned) reflects: for each version step, count how many of
the code points newly assigned in that version the engine still treats as unassigned.  Usage:
  python3 -I probe_unicode.py <cmd...>   (run with cwd = harness/js-jvm-dotnet)"""
import json, subprocess, sys, os
UCD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "data", "ucd")
def assigned(v):
    s = set(); prev = None
    for l in open(os.path.join(UCD, v, "UnicodeData.txt")):
        f = l.split(";"); cp = int(f[0], 16)
        if f[1].endswith("First>"): prev = cp; continue
        if f[1].endswith("Last>"): s.update(range(prev, cp + 1)); continue
        s.add(cp)
    return s
vs = ["15.0.0", "15.1.0", "16.0.0", "17.0.0", "18.0.0"]
A = {v: assigned(v) for v in vs}
cmd = sys.argv[1:]
flag = os.environ.get("PROBE_FLAG", "u")
p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
p.stdin.write(json.dumps({"op": "info"}) + "\n"); p.stdin.flush()
print(p.stdout.readline().strip())
for a, b in zip(vs, vs[1:]):
    new = sorted(c for c in A[b] - A[a] if not 0xD800 <= c <= 0xDFFF)
    cases = [{"re": "\\p{Cn}", "flags": [flag], "s": chr(c), "mode": "fullmatch"} for c in new]
    p.stdin.write(json.dumps({"op": "match", "cases": cases}) + "\n"); p.stdin.flush()
    r = json.loads(p.stdout.readline())["r"]
    un = sum(1 for x in r if isinstance(x, dict) and x["m"])
    bmp = [i for i, c in enumerate(new) if c < 0x10000]
    unb = sum(1 for i in bmp if isinstance(r[i], dict) and r[i]["m"])
    err = sum(1 for x in r if isinstance(x, str))
    print(f"new in {b}: {len(new)} cps ({len(bmp)} BMP); engine says unassigned: {un} ({unb} of BMP); errors: {err}")
p.stdin.close(); p.wait()
