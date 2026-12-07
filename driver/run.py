#!/usr/bin/env python3
"""Conformance driver.

Runs every registered harness (harness/*/impls.json) over the corpus (corpus/*.jsonl), compares results with
the UCD-derived expectations and with each engine's documented claims (claims/claims.json), and writes

  results/<impl>.jsonl          non-PASS records (capped per category)
  results/<impl>.summary.json   counts by family / claim_key / category, implementation info
  results/<impl>.digest.jsonl.gz  per-case result hash (input for cross-engine comparison)
  results/cross_engine.jsonl    CROSS_ENGINE_SPLIT records (capped)
  results/matrix.json           engine x family x category counts
  results/SUMMARY.md

Categories: PASS, CLAIM_VIOLATION (serious), CROSS_ENGINE_SPLIT, DIALECT_DIFF, COMPILE_REJECT, ERROR, CRASH, TIMEOUT,
            KNOWN-ELSEWHERE (\\w-dependent divergence in PCRE2 / CPython re: already reported elsewhere),
            SKIP (case needs a flag the harness does not offer), UNJUDGED (no oracle and no documented model).

Usage: python3 -I driver/run.py [--impl NAME ...] [--families a_props,...] [--limit N] [--cpu N] [--summary-only]
"""
import argparse
import glob
import gzip
import hashlib
import json
import os
import selectors
import signal
import subprocess
import sys
import time
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
KNOWN_W_ENGINES = {"pcre2", "python_re"}  # \w differences already reported by another project
SERIOUS = ["CLAIM_VIOLATION", "COMPILE_REJECT", "CRASH", "TIMEOUT", "ERROR"]
CATS = ["PASS", "CLAIM_VIOLATION", "COMPILE_REJECT", "CRASH", "TIMEOUT", "ERROR", "DIALECT_DIFF", "KNOWN-ELSEWHERE",
        "UNJUDGED", "SKIP"]


# ------------------------------------------------------------------ loading
def load_corpus(families=None, limit=None):
    cases = []
    for p in sorted(glob.glob(os.path.join(ROOT, "corpus", "*.jsonl"))):
        fam = os.path.basename(p)[:-6]
        if families and fam not in families:
            continue
        with open(p, encoding="utf-8") as f:
            for i, line in enumerate(f):
                if limit and i >= limit:
                    break
                cases.append(json.loads(line))
    return cases


def load_impls(names=None):
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "harness", "*", "impls.json"))):
        d = json.load(open(p))
        for im in d.get("impls", []):
            im["_dir"] = os.path.dirname(p)
            if names and im["name"] not in names:
                continue
            out.append(im)
    return out


# ------------------------------------------------------------------ harness process
class Harness:
    def __init__(self, impl, cpu=None):
        self.impl = impl
        self.cpu = cpu
        self.proc = None
        self.stderr_path = os.path.join(RES, impl["name"] + ".stderr.log")
        self.start()

    def start(self):
        cmd = ["nice", "-n", "19"] + (["taskset", "-c", str(self.cpu)] if self.cpu is not None else []) + list(self.impl["cmd"])
        self.err = open(self.stderr_path, "ab")
        self.proc = subprocess.Popen(cmd, cwd=self.impl["_dir"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=self.err, start_new_session=True)
        self.buf = b""

    def kill(self):
        if self.proc and self.proc.poll() is None:
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)  # only the process group this driver started
            except ProcessLookupError:
                pass
        if self.proc:
            self.proc.wait()
        self.err.close()

    def restart(self):
        self.kill()
        self.start()

    def request(self, obj, timeout):
        """-> (status, response) where status in ok|timeout|crash|badjson"""
        data = (json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8")
        try:
            self.proc.stdin.write(data)
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError):
            return "crash", None
        sel = selectors.DefaultSelector()
        sel.register(self.proc.stdout, selectors.EVENT_READ)
        deadline = time.time() + timeout
        fd = self.proc.stdout.fileno()
        while b"\n" not in self.buf:
            left = deadline - time.time()
            if left <= 0:
                sel.close()
                return "timeout", None
            if not sel.select(left):
                continue
            chunk = os.read(fd, 1 << 20)
            if not chunk:
                sel.close()
                return "crash", None
            self.buf += chunk
        sel.close()
        line, self.buf = self.buf.split(b"\n", 1)
        try:
            return "ok", json.loads(line)
        except Exception:
            return "badjson", line[:300]


def wire(c):
    return {"re": c["re"], "flags": c.get("_send_flags", c["flags"]), "s": c["s"], "mode": c["mode"]}


# Integration glue: options an impl applies implicitly (judged as if the case carried the flag), keyed by impl name.
#   pcre2-*-ucp sets PCRE2_UCP together with PCRE2_UTF whenever the case has `u` (harness/c-engines/impls.json pinned.u)
#   mrab-regex-*-fullcase always compiles with regex.FULLCASE
IMPLICIT_FLAGS = {"pcre2-10.47-ucp": {"when": "u", "add": ["ucp"]},
                  "mrab-regex-2026.12.6-fullcase": {"when": None, "add": ["fullcase"]}}


def prepare_cases(im, cases, offered):
    """Return (runnable, skipped). Applies (1) implicit flags for judging and (2) the JS `v` impl rewrite: a harness
    that offers `v` but not `u` receives `u` cases with `u` replaced by `v` (UnicodeSets mode is a superset of `u`);
    such cases are judged with flags + ['v']."""
    imp = IMPLICIT_FLAGS.get(im["name"])
    runnable, skipped = [], []
    for c in cases:
        send = list(c["flags"])
        if "v" in offered and "u" not in offered and "u" in send and "v" not in send:
            send = [f if f != "u" else "v" for f in send]
        if not set(send) <= offered:
            skipped.append(c)
            continue
        judge = list(c["flags"])
        if "v" in send and "v" not in judge:
            judge.append("v")
        if imp and (imp["when"] is None or imp["when"] in judge):
            judge += [f for f in imp["add"] if f not in judge]
        if send != c["flags"] or judge != c["flags"]:
            c = dict(c)
            c["_send_flags"] = send
            c["flags"] = judge
        runnable.append(c)
    return runnable, skipped


def run_cases(h, cases, per_case, log):
    """Run cases in batches; bisect batches on timeout/crash/bad output down to the guilty case."""
    results = {}
    MAXN, MAXB = 5000, 2_000_000

    def batches(lst):
        cur, size = [], 0
        for c in lst:
            b = len(c["s"]) * 3 + len(c["re"]) * 3 + 64
            if cur and (len(cur) >= MAXN or size + b > MAXB):
                yield cur
                cur, size = [], 0
            cur.append(c)
            size += b
        if cur:
            yield cur

    def go(batch):
        to = 20 + per_case * len(batch) + sum(len(c["s"]) for c in batch) / 2e5
        st, resp = h.request({"op": "match", "cases": [wire(c) for c in batch]}, to)
        if st == "ok" and isinstance(resp, dict) and isinstance(resp.get("r"), list) and len(resp["r"]) == len(batch):
            for c, r in zip(batch, resp["r"]):
                results[c["id"]] = r
            return
        if st != "ok" or not isinstance(resp, dict):
            h.restart()
            h.request({"op": "info"}, 60)
        if len(batch) == 1:
            kind = {"timeout": "TIMEOUT", "crash": "CRASH"}.get(st, "ERROR")
            results[batch[0]["id"]] = {"_driver": kind, "detail": str(resp)[:300] if st == "ok" else st}
            log(f"  {kind}: {batch[0]['id']}")
            return
        mid = len(batch) // 2
        go(batch[:mid])
        go(batch[mid:])

    done = 0
    for b in batches(cases):
        go(b)
        done += len(b)
        log(f"  {done}/{len(cases)}")
    return results


# ------------------------------------------------------------------ judging
def pick(entries, flags):
    best = None
    for e in entries or []:
        if set(e.get("when", [])) <= set(flags):
            if best is None or len(e["when"]) >= len(best["when"]):
                best = e
    return best


def norm_res(r):
    if not isinstance(r, dict):
        return r
    return {"m": [list(x) for x in r.get("m", [])], "groups": [list(g) if g else None for g in r.get("groups", [])]}


def eq(res, exp):
    if exp is None or not isinstance(res, dict):
        return False
    if res["m"] != exp["m"]:
        return False
    if exp.get("groups") is not None and exp["m"]:
        return res["groups"][:len(exp["groups"])] == exp["groups"]
    return True


def span_diff(res, exp, s):
    a = set(map(tuple, res.get("m", []))) if isinstance(res, dict) else set()
    b = set(map(tuple, exp["m"])) if exp else set()

    def show(spans):
        out = []
        for x, y in sorted(spans)[:12]:
            seg = s[x:y]
            out.append({"span": [x, y], "cps": " ".join("U+%04X" % ord(ch) for ch in seg[:4])})
        return out
    return {"missing": show(b - a), "extra": show(a - b), "n_missing": len(b - a), "n_extra": len(a - b)}


# Integration glue: engines registered by a harness but without their own claims.json entry.
# fancy-regex delegates Unicode classes, case folding and line handling to regex-syntax/regex-automata (its README:
# "delegates to regex-automata"), so it inherits the Rust *family* claims. Its extra syntax (backrefs, atomic,
# possessive) is not covered by a verified quote here, so those syntax tags are set to "unclaimed" (None).
ENGINE_CLAIM_FALLBACK = {"fancy_regex": ("rust", {"backref": True, "atomic": None, "possessive": None})}
_EC_CACHE = {}


def engine_claims(claims, eng):
    if eng in _EC_CACHE:
        return _EC_CACHE[eng]
    E = claims["engines"].get(eng)
    if E is None and eng in ENGINE_CLAIM_FALLBACK:
        base, override = ENGINE_CLAIM_FALLBACK[eng]
        E = json.loads(json.dumps(claims["engines"][base]))
        for tag, sup in override.items():
            E["syntax"][tag] = [{"when": [], "supported": sup, "explicit": False, "note": "glue: unclaimed for " + eng}]
        # families whose model depends on backtracking syntax have no claim for fancy-regex ...
        for fam in ("backtrack.atomic", "backtrack.possessive"):
            E["families"].pop(fam, None)
        # ... except case-insensitive backreferences, which fancy-regex 0.21.0 documents explicitly
        E["families"]["casefold.backref"] = [{
            "when": ["i"], "model": "unicode", "explicit": True, "doc": "fancy-regex 0.21.0 src/lib.rs (rustdoc of RegexBuilder::backref_fold)",
            "url": "https://docs.rs/fancy-regex/0.21.0/fancy_regex/struct.RegexBuilder.html#method.backref_fold",
            "quote": "Default is `None`, which compares using Unicode simple case folding (or ASCII case folding if unicode mode is disabled)."}]
        E["_inherited_from"] = base
    if E is None:
        E = {"syntax": {}, "families": {}}
    _EC_CACHE[eng] = E
    return E


_OVR = None


def overrides():
    global _OVR
    if _OVR is None:
        p = os.path.join(ROOT, "driver", "overrides.json")
        _OVR = json.load(open(p))["rules"] if os.path.exists(p) else []
    return _OVR


def apply_overrides(c, r, eng, cat, det):
    import re as _re
    if cat not in ("CLAIM_VIOLATION", "COMPILE_REJECT"):
        return cat, det
    err = r if isinstance(r, str) else ""
    for o in overrides():
        engs = o["engine"] if isinstance(o["engine"], list) else [o["engine"]]
        if eng not in engs and ENGINE_CLAIM_FALLBACK.get(eng, (None,))[0] not in engs:
            continue
        if cat not in o["from"]:
            continue
        if "claim_keys" in o and c["claim_key"] not in o["claim_keys"]:
            continue
        if "id_regex" in o and not _re.search(o["id_regex"], c["id"]):
            continue
        if "re_regex" in o and not _re.search(o["re_regex"], c["re"]):
            continue
        if "err_regex" in o and not _re.search(o["err_regex"], err):
            continue
        if "flags_has" in o and o["flags_has"] not in c["flags"]:
            continue
        det = dict(det)
        det["sub"] = "override:" + o["id"]
        det["override_reason"] = o["reason"]
        det["was"] = cat
        return "DIALECT_DIFF", det
    return cat, det


def classify(c, r, eng, claims, uver, info_flags):
    """-> (category, detail dict)"""
    cat, det = _classify(c, r, eng, claims, uver, info_flags)
    return apply_overrides(c, r, eng, cat, det)


def _classify(c, r, eng, claims, uver, info_flags):
    aliases = claims["family_key_aliases"]
    key = aliases.get(c["claim_key"], c["claim_key"])
    E = engine_claims(claims, eng)
    if isinstance(r, dict) and "_driver" in r:
        return r["_driver"], {"detail": r.get("detail")}
    states = []
    for tag in c.get("syntax", []):
        e = pick(E["syntax"].get(tag), c["flags"])
        states.append((tag, None if e is None else e.get("supported")))
    syntax_ok = all(st is True for _, st in states)
    if isinstance(r, str):
        low = r.lower()
        if "unsupported flag" in low:
            return "SKIP", {"err": r[:200]}
        if "timeout" in low:
            return "TIMEOUT", {"err": r[:200]}
        if "runtime" in low:
            return "ERROR", {"err": r[:200]}
        if syntax_ok:
            cl = pick(E["families"].get(key), c["flags"])
            if not states and (cl is None or cl.get("model") is None):
                return "DIALECT_DIFF", {"sub": "rejected (construct not claimed)", "err": r[:200]}
            return "COMPILE_REJECT", {"err": r[:200], "syntax": states}
        sub = "documented-unsupported" if any(s is False for _, s in states) else "unclaimed-syntax-rejected"
        return "DIALECT_DIFF", {"sub": sub, "err": r[:200], "syntax": states}
    res = norm_res(r)
    ue = c.get("unicode_expected")
    alt = c.get("alt_expected", {})
    uev = alt.get("ucd:" + uver, ue) if uver else ue
    cl = pick(E["families"].get(key), c["flags"])
    model = cl.get("model") if cl else None
    explicit = bool(cl and cl.get("explicit"))

    def exp_for(m):
        if m is None or m not in c.get("models", []):
            return None
        if m == "unicode":
            return uev
        if uver and (m + "@ucd:" + uver) in alt:  # model evaluated under the UCD version the engine reports
            return alt[m + "@ucd:" + uver]
        return alt.get(m, ue)
    ec = exp_for(model)
    det = {"model": model, "explicit": explicit}
    if ec is not None:  # identifies the expectation actually used (model under the engine's UCD version)
        det["_eh"] = hashlib.sha1(json.dumps(ec, sort_keys=True).encode()).hexdigest()[:10]
    if model is not None and model not in c.get("models", []):
        det["note"] = "claimed model not modelled for this case"
    matches_u = eq(res, ue) or eq(res, uev)
    known_w = eng in KNOWN_W_ENGINES and "depends_w" in c.get("tags", [])
    if not syntax_ok and not matches_u and not (ec is not None and eq(res, ec)):
        # pattern uses syntax the engine does not document (or documents as unsupported) yet it compiled:
        # a silent re-interpretation, informational only
        det.update(span_diff(res, ue if ue is not None else {"m": []}, c["s"]))
        det["sub"] = "compiled-undocumented-syntax" if any(st is None for _, st in states) else "compiled-documented-unsupported-syntax"
        det["syntax"] = states
        return ("KNOWN-ELSEWHERE" if known_w else "DIALECT_DIFF"), det
    if ec is not None:
        if eq(res, ec):
            if matches_u or ue is None:
                return "PASS", det
            det["sub"] = "documented-dialect"
            if E.get("uts18_claim") and model != "unicode":
                det["doc_conflict"] = "engine claims UTS#18 Level 1 but documents this dialect"
            return ("KNOWN-ELSEWHERE" if known_w else "DIALECT_DIFF"), det
        det.update(span_diff(res, ec, c["s"]))
        others = [k for k, v in alt.items() if v is not None and eq(res, v)]
        if eq(res, ue):
            others.append("unicode")
        if others:
            det["matches_models"] = others
        if known_w:
            return "KNOWN-ELSEWHERE", det
        if explicit:
            return "CLAIM_VIOLATION", det
        det["sub"] = "deviates-from-inferred-claim"
        return "DIALECT_DIFF", det
    if ue is None:
        return "UNJUDGED", det
    if matches_u:
        return "PASS", det
    det.update(span_diff(res, ue, c["s"]))
    others = [k for k, v in alt.items() if v is not None and eq(res, v)]
    if others:
        det["matches_models"] = others
    det["sub"] = "unclaimed"
    return ("KNOWN-ELSEWHERE" if known_w else "DIALECT_DIFF"), det


def rhash(r):
    return hashlib.sha1(json.dumps(norm_res(r) if isinstance(r, dict) and "_driver" not in r else
                                   ("ERR" if isinstance(r, str) else r), sort_keys=True).encode()).hexdigest()[:12]


# ------------------------------------------------------------------ main per-impl run
def run_impl(im, cases, claims, args, log):
    name, eng = im["name"], im["engine"]
    os.makedirs(RES, exist_ok=True)
    h = Harness(im, args.cpu)
    try:
        st, info = h.request({"op": "info"}, 120)
        if st != "ok" or not isinstance(info, dict) or "impl" not in info:
            log(f"{name}: info failed ({st}: {info})")
            return None
        flags = set(info.get("flags", []))
        log(f"{name}: {info['impl']} flags={sorted(flags)}")
        runnable, skipped = prepare_cases(im, cases, flags)
        t0 = time.time()
        results = run_cases(h, runnable, args.per_case, log)
        elapsed = time.time() - t0
    finally:
        h.kill()
    uver = im.get("unicode_version")
    if not uver:  # fall back to the version the harness reports, e.g. "Unicode 15.1"
        import re as _re
        mm = _re.search(r"Unicode[ :]*(\d+)\.(\d+)(?:\.(\d+))?", info.get("impl", ""))
        if mm:
            uver = f"{mm.group(1)}.{mm.group(2)}.{mm.group(3) or 0}"
    counts = defaultdict(Counter)
    by_key = defaultdict(Counter)
    recs, percat = [], Counter()
    digest = []
    viol_cps = defaultdict(Counter)
    for c in skipped:
        counts[c["family"]]["SKIP"] += 1
    for c in runnable:
        r = results.get(c["id"], {"_driver": "ERROR", "detail": "no result"})
        cat, det = classify(c, r, eng, claims, uver, flags)
        counts[c["family"]][cat] += 1
        by_key[c["claim_key"]][cat] += 1
        digest.append({"id": c["id"], "h": rhash(r), "cat": cat, "model": det.get("model"), "explicit": det.get("explicit"),
                       "eh": det.pop("_eh", None)})
        if cat in ("PASS", "SKIP"):
            continue
        for x in det.get("missing", []) + det.get("extra", []):
            if x["span"][1] - x["span"][0] == 1:
                viol_cps[(cat, c["claim_key"])][x["cps"]] += 1
        percat[cat] += 1
        if percat[cat] <= args.cap:
            rec = {"id": c["id"], "cat": cat, "family": c["family"], "claim_key": c["claim_key"], "re": c["re"],
                   "flags": c["flags"], "mode": c["mode"], "s": c["s"] if len(c["s"]) <= 120 else c["s"][:120] + "…",
                   "result": r if not isinstance(r, dict) or len(json.dumps(r)) < 600 else "(large; see diff)", **det}
            recs.append(rec)
    with open(os.path.join(RES, name + ".jsonl"), "w", encoding="utf-8") as f:
        for rec in recs:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with gzip.open(os.path.join(RES, name + ".digest.jsonl.gz"), "wt", encoding="utf-8") as f:
        for d in digest:
            f.write(json.dumps(d) + "\n")
    summ = {"impl": name, "engine": eng, "info": info, "unicode_version": uver, "pinned": im.get("pinned"),
            "elapsed_s": round(elapsed, 1), "cases": len(cases), "ran": len(runnable), "skipped": len(skipped),
            "by_family": {k: dict(v) for k, v in sorted(counts.items())},
            "by_claim_key": {k: dict(v) for k, v in sorted(by_key.items())},
            "totals": dict(sum(counts.values(), Counter())),
            "top_divergent_cps": {f"{k[0]}|{k[1]}": v.most_common(15) for k, v in viol_cps.items()},
            "records_written": len(recs), "cap_per_category": args.cap,
            "generated": time.strftime("%Y-%m-%dT%H:%M:%S")}
    json.dump(summ, open(os.path.join(RES, name + ".summary.json"), "w"), indent=1, ensure_ascii=False)
    log(f"{name}: {summ['totals']} in {elapsed:.0f}s")
    return summ


# ------------------------------------------------------------------ cross-engine + summary
def cross_engine(cases_by_id, cap):
    digests = {}
    for p in glob.glob(os.path.join(RES, "*.digest.jsonl.gz")):
        name = os.path.basename(p)[:-len(".digest.jsonl.gz")]
        with gzip.open(p, "rt") as f:
            digests[name] = {d["id"]: d for d in map(json.loads, f)}
    splits = []
    for cid in sorted(set().union(*[set(v) for v in digests.values()]) if digests else []):
        groups = defaultdict(dict)
        for name, dd in digests.items():
            d = dd.get(cid)
            if not d or d["cat"] in ("SKIP", "CRASH", "TIMEOUT", "ERROR", "COMPILE_REJECT", "KNOWN-ELSEWHERE") or d["h"] == rhash("err"):
                continue
            if d.get("model") is None:
                continue
            # same claimed model AND same expectation (i.e. same UCD version where it matters): version skew is
            # never reported as a split
            groups[(d["model"], d.get("explicit"), d.get("eh"))][name] = d
        for (model, explicit, _eh), mem in groups.items():
            hs = {d["h"] for d in mem.values()}
            if len(mem) >= 2 and len(hs) >= 2:
                c = cases_by_id.get(cid, {})
                splits.append({"id": cid, "family": c.get("family"), "claim_key": c.get("claim_key"), "model": model,
                               "explicit": explicit, "re": c.get("re"), "flags": c.get("flags"),
                               "engines": {n: {"h": d["h"], "cat": d["cat"]} for n, d in mem.items()}})
    with open(os.path.join(RES, "cross_engine.jsonl"), "w", encoding="utf-8") as f:
        for s in splits[:cap]:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    return splits


def write_summary(splits):
    summs = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(RES, "*.summary.json")))]
    manifest = json.load(open(os.path.join(ROOT, "corpus", "MANIFEST.json")))
    fams = sorted(manifest["families"])
    matrix = {s["impl"]: s["by_family"] for s in summs}
    split_by = defaultdict(Counter)
    for sp in splits:
        for n in sp["engines"]:
            split_by[n][sp["family"]] += 1
    json.dump({"matrix": matrix, "cross_engine_splits": {k: dict(v) for k, v in split_by.items()}},
              open(os.path.join(RES, "matrix.json"), "w"), indent=1)
    L = ["# Regex Unicode conformance — SUMMARY", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M')}. Corpus UCD {manifest['ucd_latest']} (alt expectations for "
         f"{', '.join(manifest['ucd_versions'][:-1])}); {sum(v['cases'] for v in manifest['families'].values())} cases.", "",
         "Categories: CLAIM_VIOLATION = engine contradicts its OWN documentation (serious); COMPILE_REJECT = documented "
         "syntax rejected; DIALECT_DIFF = differs from UTS#18/UCD but no documented claim is broken (informational); "
         "KNOWN-ELSEWHERE = \\w-dependent divergence in PCRE2/CPython re, already reported by another project; "
         "CROSS_ENGINE_SPLIT = engines claiming the same model disagree.", "",
         "## Totals per implementation", "",
         "| impl | engine | Unicode | ran | " + " | ".join(CATS[:-1]) + " | SKIP | splits |",
         "|" + "---|" * (len(CATS) + 5)]
    for s in summs:
        t = s["totals"]
        L.append(f"| {s['impl']} | {s['engine']} | {s.get('unicode_version') or '?'} | {s['ran']} | "
                 + " | ".join(str(t.get(c, 0)) for c in CATS[:-1]) + f" | {t.get('SKIP', 0)} | "
                 + str(sum(split_by[s['impl']].values())) + " |")
    L += ["", "## Engine x family matrix (CLAIM_VIOLATION / COMPILE_REJECT / DIALECT_DIFF / KNOWN-ELSEWHERE / PASS)", "",
          "| impl | " + " | ".join(fams) + " |", "|" + "---|" * (len(fams) + 1)]
    for s in summs:
        row = []
        for f in fams:
            c = s["by_family"].get(f, {})
            row.append(f"{c.get('CLAIM_VIOLATION', 0)}/{c.get('COMPILE_REJECT', 0)}/{c.get('DIALECT_DIFF', 0)}/"
                       f"{c.get('KNOWN-ELSEWHERE', 0)}/{c.get('PASS', 0)}")
        L.append(f"| {s['impl']} | " + " | ".join(row) + " |")
    L += ["", "## Serious findings (CLAIM_VIOLATION, COMPILE_REJECT, CRASH, TIMEOUT, ERROR) by claim key", ""]
    any_serious = False
    for s in summs:
        for k, v in s["by_claim_key"].items():
            ser = {c: v[c] for c in SERIOUS if v.get(c)}
            if ser:
                any_serious = True
                L.append(f"- **{s['impl']}** `{k}`: {ser}")
                for kk, top in s.get("top_divergent_cps", {}).items():
                    cat, ck = kk.split("|", 1)
                    if ck == k and cat in SERIOUS:
                        L.append(f"  - {cat} code points (missing/extra, count): " + ", ".join(f"{cp}×{n}" for cp, n in top[:8]))
    if not any_serious:
        L.append("- none")
    L += ["", f"## Cross-engine splits: {len(splits)} (first 30)", ""]
    for sp in splits[:30]:
        L.append(f"- `{sp['id']}` model={sp['model']} re=`{sp['re']}` flags={sp['flags']}: "
                 + ", ".join(f"{n}:{e['h'][:6]}({e['cat']})" for n, e in sp["engines"].items()))
    L += ["", "Per-impl details: results/<impl>.jsonl (capped), results/<impl>.summary.json; claims: claims/claims.json.",
          "Triage of every serious result (NEW / KNOWN / documented / false positive): findings/CLASSIFICATION.md and "
          "findings/<engine>.md; reproducers in findings/repro/; reclassification rules in driver/overrides.json.", ""]
    notes = os.path.join(ROOT, "findings", "SUMMARY_NOTES.md")  # hand-written triage summary (integration step)
    if os.path.exists(notes):
        L += ["", open(notes, encoding="utf-8").read()]
    open(os.path.join(RES, "SUMMARY.md"), "w").write("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--impl", action="append")
    ap.add_argument("--families")
    ap.add_argument("--limit", type=int, help="max cases per family file")
    ap.add_argument("--cpu", type=int, help="pin harness to this CPU with taskset")
    ap.add_argument("--per-case", type=float, default=0.05, help="seconds of batch budget per case")
    ap.add_argument("--cap", type=int, default=3000, help="max records per category in results/<impl>.jsonl")
    ap.add_argument("--summary-only", action="store_true")
    a = ap.parse_args()
    claims = json.load(open(os.path.join(ROOT, "claims", "claims.json")))
    cases = load_corpus(set(a.families.split(",")) if a.families else None, a.limit)
    os.makedirs(RES, exist_ok=True)

    def log(m):
        print(m, file=sys.stderr, flush=True)
    if not a.summary_only:
        impls = load_impls(set(a.impl) if a.impl else None)
        log(f"{len(cases)} cases, {len(impls)} impls")
        for im in impls:
            run_impl(im, cases, claims, a, log)
    allcases = {c["id"]: c for c in (cases if not a.summary_only else load_corpus())}
    splits = cross_engine(allcases, a.cap)
    write_summary(splits)
    log("wrote results/SUMMARY.md")


if __name__ == "__main__":
    main()
