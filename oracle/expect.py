#!/usr/bin/env python3
"""Expectation oracle + corpus generator.

Derives exact expected results from the Unicode Character Database (data/ucd/<ver>/) for the feature
families (a)..(i) and writes corpus/<family>.jsonl plus corpus/MANIFEST.json.

Case schema (one JSON object per line):
  id, family, claim_key, syntax (list of syntax-feature tags the pattern needs),
  re, flags, s, mode ("search"|"fullmatch"|"findall"),
  unicode_expected : {"m": [[s,e],...], "groups": [...]} | null   (latest UCD, UTS#18 reading)
  alt_expected     : {model_name: result|null, "ucd:<ver>": result, ...}   (only where it differs)
  tags             : e.g. ["depends_w"]
  note             : optional human note
Offsets are code-point offsets.  'groups' (capture groups 1..n of the first match) is only present
where the case actually checks captures.

Usage: python3 -I oracle/expect.py [--families a,b,...] [--out corpus]
"""
import argparse
import hashlib
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ucd as UCDMOD  # noqa: E402
import models as M  # noqa: E402

ROOT = UCDMOD.ROOT
SURR = range(0xD800, 0xE000)
CHUNK = 2000


def R(m, groups=None):
    r = {"m": [list(x) for x in m]}
    if groups is not None:
        r["groups"] = groups
    return r


NOMATCH = {"m": []}


def findall_pred(s, pred):
    return R([(i, i + 1) for i, ch in enumerate(s) if pred(ord(ch))])


class Case:
    """A case whose expectation is evaluated per UCD version by `ev(u) -> {model: result}`."""
    __slots__ = ("d", "ev", "versioned")

    def __init__(self, ev, versioned=True, **d):
        self.d = d
        self.ev = ev
        self.versioned = versioned


# ============================================================ samples
def build_sample(uc, uv_all, rnd):
    """Stratified code point sample: ASCII/Latin-1, every boundary of every GC run, script run, scx run and
    tested binary property in every fetched UCD version, plus 3 random code points from every 256-block."""
    S = set(range(1, 0x100))
    props = ["Alphabetic", "White_Space", "Emoji", "Uppercase", "Lowercase", "Join_Control", "Extended_Pictographic",
             "Ideographic"]
    for u in uv_all:
        prev = None
        for c in range(0, 0x110000):
            key = (u.gc[c], u.script.get(c), u.scx.get(c), tuple(c in u.prop(p) for p in props))
            if key != prev:
                S.add(c)
                S.add(c - 1)
                prev = key
    for b in range(0, 0x110000, 256):
        for _ in range(3):
            S.add(b + rnd.randrange(256))
    # simple-fold orbit members (useful for /i class tests)
    for orb in uc.orbits.values():
        S.update(orb)
    S = sorted(c for c in S if 0 < c < 0x110000 and c not in SURR)
    return S


def chunks(cps, n=CHUNK):
    for i in range(0, len(cps), n):
        yield "".join(map(chr, cps[i:i + n]))


def prop_sample(uc, S, pred, rnd, size=CHUNK):
    """Reduced sample for alternate spellings: members near the property's own boundaries + random others."""
    inside = [c for c in S if pred(uc, c)]
    outside = [c for c in S if not pred(uc, c)]
    half = size // 2
    pick = sorted(set(rnd.sample(inside, min(half, len(inside))) + rnd.sample(outside, min(size - min(half, len(inside)), len(outside)))))
    return "".join(map(chr, pick))


# ============================================================ (a) properties
GC_PRIMARY = ["L", "Lu", "Ll", "Lt", "Lm", "Lo", "M", "Mn", "Mc", "Me", "N", "Nd", "Nl", "No", "P", "Pc", "Pd",
              "Ps", "Po", "S", "Sm", "Sc", "Sk", "So", "Z", "Zs", "Zl", "Zp", "C", "Cc", "Cf", "Co", "Cn", "LC"]
SCRIPTS = ["Greek", "Latin", "Cyrillic", "Arabic", "Devanagari", "Han", "Hiragana", "Common", "Inherited"]
BINARY = [("Alphabetic", "Alpha"), ("White_Space", "WSpace"), ("Emoji", None), ("Uppercase", "Upper"),
          ("Lowercase", "Lower"), ("Extended_Pictographic", "ExtPict"), ("Ideographic", "Ideo"),
          ("Join_Control", "Join_C")]


def gen_props(uc, S, rnd):
    out = []
    full_chunks = list(chunks(S))

    def add(pid, claim_key, syntax, pat, pred, full, models=None, note=None):
        subjects = full_chunks if full else [prop_sample(uc, S, pred, rnd)]
        for k, subj in enumerate(subjects):
            def ev(u, subj=subj, pred=pred, models=models):
                r = {"unicode": findall_pred(subj, lambda c: pred(u, c))}
                for mn, mp in (models or {}).items():
                    r[mn] = findall_pred(subj, lambda c: mp(u, c))
                return r
            out.append(Case(ev, id=f"a/{pid}/{k:03d}", family="a_props", claim_key=claim_key, syntax=syntax,
                            re=pat, flags=["u"], s=subj, mode="findall", note=note))

    # --- General_Category
    for g in GC_PRIMARY:
        pred = (lambda u, c, g=g: u.in_gc(c, g))
        longname = uc.gc_long.get(g, g)
        vt = ["prop.gc_value_" + g] if g in ("LC", "Cn") else []
        add(f"gc/{g}/short", "props.gc", ["prop.gc_short"] + vt, "\\p{%s}" % g, pred, True)
        add(f"gc/{g}/long", "props.gc", ["prop.gc_long"] + vt, "\\p{%s}" % longname, pred, g in ("L", "Lu", "Nd", "Cn"))
        add(f"gc/{g}/eq_short", "props.gc", ["prop.gc_eq"] + vt, "\\p{gc=%s}" % g, pred, False)
        add(f"gc/{g}/eq_long", "props.gc", ["prop.gc_eq_long"] + vt, "\\p{General_Category=%s}" % longname, pred, False)
        add(f"gc/{g}/java_is", "props.gc", ["prop.java_is_gc"] + vt, "\\p{Is%s}" % g, pred, False)
        npred = (lambda u, c, g=g: not u.in_gc(c, g))
        add(f"gc/{g}/negP", "props.gc", ["prop.gc_short"] + vt, "\\P{%s}" % g, npred, g in ("L", "Nd"))
        add(f"gc/{g}/negclass", "props.gc", ["prop.gc_short"] + vt, "[^\\p{%s}]" % g, npred, False)
        if len(g) == 1:
            add(f"gc/{g}/oneletter", "props.gc", ["prop.gc_oneletter"], "\\p" + g, pred, False)
    # --- Script / Script_Extensions
    for sc in SCRIPTS:
        short = uc.sc_long2short[sc]
        pred = (lambda u, c, sc=sc: u.sc(c) == sc)
        xpred = (lambda u, c, short=short: short in u.scx_of(c))
        # bare name: Script per UTS#18 sample syntax; PCRE2/Perl document scx. Both models recorded.
        add(f"sc/{sc}/bare", "props.script_bare", ["prop.sc_bare"], "\\p{%s}" % sc, pred, True,
            models={"sc": pred, "scx": xpred})
        add(f"sc/{sc}/eq", "props.script", ["prop.sc_eq"], "\\p{sc=%s}" % sc, pred, True)
        add(f"sc/{sc}/eq_long", "props.script", ["prop.sc_eq_long"], "\\p{Script=%s}" % sc, pred, False)
        add(f"sc/{sc}/eq_abbr", "props.script", ["prop.sc_eq"], "\\p{sc=%s}" % short, pred, False)
        add(f"sc/{sc}/java_is", "props.script", ["prop.java_is_script"], "\\p{Is%s}" % sc, pred, False)
        add(f"scx/{sc}/eq", "props.scx", ["prop.scx"], "\\p{scx=%s}" % sc, xpred, True)
        add(f"scx/{sc}/eq_long", "props.scx", ["prop.scx_long"], "\\p{Script_Extensions=%s}" % sc, xpred, False)
        add(f"scx/{sc}/eq_abbr", "props.scx", ["prop.scx"], "\\p{scx=%s}" % short, xpred, False)
    # --- binary properties
    for name, abbr in BINARY:
        pred = (lambda u, c, name=name: c in u.prop(name))
        add(f"bin/{name}/bare", "props.binary", ["prop.binary"], "\\p{%s}" % name, pred, True)
        if abbr:
            add(f"bin/{name}/abbr", "props.binary", ["prop.binary_abbr"], "\\p{%s}" % abbr, pred, False)
        add(f"bin/{name}/java_is", "props.binary", ["prop.java_is_binary"], "\\p{Is%s}" % name, pred, False)
        add(f"bin/{name}/neg", "props.binary", ["prop.binary"], "\\P{%s}" % name,
            (lambda u, c, name=name: c not in u.prop(name)), False)
    # --- single-char fullmatch sample (stratified, includes astral and every chunk boundary char)
    fm = sorted(set(rnd.sample(S, 400)) | {0x41, 0x3A9, 0x1D4B3, 0x10400, 0x20000, 0x1F600, 0xE0001, 0x10FFFD})
    for g, pat, syn, pred in [("L", "\\p{L}", "prop.gc_short", lambda u, c: u.in_gc(c, "L")),
                              ("Nd", "\\p{Nd}", "prop.gc_short", lambda u, c: u.in_gc(c, "Nd")),
                              ("Greek", "\\p{sc=Greek}", "prop.sc_eq", lambda u, c: u.sc(c) == "Greek"),
                              ("Alphabetic", "\\p{Alphabetic}", "prop.binary", lambda u, c: c in u.prop("Alphabetic"))]:
        ck = "props.gc" if g in ("L", "Nd") else ("props.script" if g == "Greek" else "props.binary")
        for c in fm:
            def ev(u, c=c, pred=pred):
                return {"unicode": R([(0, 1)]) if pred(u, c) else NOMATCH}
            out.append(Case(ev, id=f"a/fm/{g}/{c:04X}", family="a_props", claim_key=ck, syntax=[syn], re=pat,
                            flags=["u"], s=chr(c), mode="fullmatch"))
    return out


# ============================================================ (b) case-insensitive matching
def lit_full_findall(u, pat, s, turkic=False):
    """findall of a literal pattern under FULL case folding (leftmost, shortest subject span)."""
    pf = u.fold_string(pat, True, turkic)
    m, i, n = [], 0, len(s)
    while i < n:
        hit = None
        acc = ()
        for j in range(i + 1, n + 1):
            acc = acc + u.full_fold(ord(s[j - 1]), turkic)
            if acc == pf:
                hit = j
                break
            if len(acc) >= len(pf) or pf[:len(acc)] != acc:
                break
        if hit:
            m.append((i, hit))
            i = hit
        else:
            i += 1
    return R(m)


def lit_simple_findall(u, pat, s, fold):
    pf = tuple(fold(ord(ch)) for ch in pat)
    L = len(pat)
    m, i = [], 0
    while i + L <= len(s):
        if tuple(fold(ord(ch)) for ch in s[i:i + L]) == pf:
            m.append((i, i + L))
            i += L
        else:
            i += 1
    return R(m)


def ascii_fold(c):
    return c + 32 if 0x41 <= c <= 0x5A else c


def casefold_models(u, pat, s, literal=True):
    r = {"unicode": lit_simple_findall(u, pat, s, u.scf),
         "ascii": lit_simple_findall(u, pat, s, ascii_fold),
         "turkic": lit_simple_findall(u, pat, s, u.scf_turkic)}
    if literal:
        r["full"] = lit_full_findall(u, pat, s)
        r["icu"] = r["full"]  # ICU: literal strings use full folding
    return r


def _uniq(seq):
    seen, out = set(), []
    for x in seq:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def gen_casefold(uc, rnd):
    out = []
    TURK = [0x49, 0x69, 0x130, 0x131]
    # (b1) every code point that participates in simple, full or Turkic folding: one findall case each
    cps = set()
    for orb in uc.orbits.values():
        cps.update(orb)
    cps.update(uc.cf_F)
    cps.update(uc.cf_T)
    for c in sorted(cps):
        if c in SURR:
            continue
        segs = [chr(x) for x in uc.orbit(c)]
        for mp in (uc.upper, uc.lower, uc.title):
            if c in mp:
                segs.append(chr(mp[c]))
        ff = "".join(map(chr, uc.full_fold(c)))
        if len(ff) > 1:
            segs += [ff, ff.upper()]
        if c in TURK:
            segs += [chr(x) for x in TURK]
        segs += ["x", "0"]
        subj = "".join(_uniq(segs))
        pat = chr(c)

        def ev(u, pat=pat, subj=subj):
            return casefold_models(u, pat, subj)
        out.append(Case(ev, id=f"b/lit/{c:04X}", family="b_casefold", claim_key="casefold.literal", syntax=[],
                        re=pat, flags=["i", "u"], s=subj, mode="findall"))
    # (b2) multi-character folds: pattern = full folding string, subject contains the single code point
    for c in sorted(uc.cf_F):
        ff = "".join(map(chr, uc.cf_F[c]))
        subj = "".join(_uniq([chr(c), ff, ff.upper(), ff.title(), "-"]))

        def ev(u, ff=ff, subj=subj):
            return casefold_models(u, ff, subj)
        out.append(Case(ev, id=f"b/multi/{c:04X}", family="b_casefold", claim_key="casefold.multichar", syntax=[],
                        re=ff, flags=["i", "u"], s=subj, mode="findall"))
    # (b3) crafted literal cases, with flag variants
    crafted = [
        ("sharp_s", "ß", "ßẞssSSsS"), ("sharp_s_cap", "ẞ", "ßẞssSS"), ("ss", "ss", "ßẞSSſſ"),
        ("strasse", "strasse", "straße STRASSE Straße"), ("long_s", "s", "sSſß"), ("kelvin_k", "k", "kKK"),
        ("kelvin_sign", "K", "kKK"), ("angstrom", "å", "åÅÅ"), ("sigma", "σ", "σςΣ"), ("final_sigma", "ς", "σςΣ"),
        ("cap_sigma", "Σ", "σςΣ"), ("turk_i", "i", "iIİı"), ("turk_I", "I", "iIİı"), ("turk_dot_I", "İ", "iIİıi̇"),
        ("turk_dotless", "ı", "iIİı"), ("title_dz", "ǅ", "ǄǅǆDž"), ("title_lj", "ǈ", "ǇǈǉLj"),
        ("cherokee", "Ꭰ", "Ꭰꭰ"), ("cherokee_small", "ꭰ", "Ꭰꭰ"), ("georgian", "ა", "აᲐႠ"),
        ("deseret", "𐐀", "𐐀𐐨"), ("adlam", "𞤀", "𞤀𞤢"), ("micro", "µ", "µΜμ"), ("theta", "θ", "θΘϑϴ"),
        ("iota_ypo", "ι", "ιΙͅι"), ("ohm", "ω", "ωΩΩ"), ("fi_lig", "ﬁ", "ﬁfiFI"), ("fi", "fi", "ﬁFI"),
        ("dialytika", "ΐ", "ΐΐΐ"), ("ypogegrammeni", "ᾳ", "ᾳᾼαι"), ("armenian_ew", "և", "ևեւԵՒ"),
        ("j_caron", "ǰ", "ǰǰJ̌"), ("n_apos", "ŉ", "ŉʼnʼN"), ("st_lig", "ﬅ", "ﬅﬆstST"),
    ]
    for name, pat, subj in crafted:
        for fl in (["i", "u"], ["i"], ["i", "u", "fullcase"], ["i", "u", "turkic"], ["i", "u", "ucc"],
                   ["i", "u", "culture_invariant"], ["i", "u", "caseless_restrict"]):
            def ev(u, pat=pat, subj=subj):
                return casefold_models(u, pat, subj)
            out.append(Case(ev, id=f"b/crafted/{name}/{'+'.join(fl)}", family="b_casefold",
                            claim_key="casefold.multichar" if len(pat) > 1 else "casefold.literal", syntax=[],
                            re=pat, flags=fl, s=subj, mode="findall"))
    # (b4) case-insensitive classes and ranges
    classes = [
        ("a-z", "[a-z]", lambda c: 0x61 <= c <= 0x7A, False), ("A-Z", "[A-Z]", lambda c: 0x41 <= c <= 0x5A, False),
        ("k", "[k]", lambda c: c == 0x6B, False), ("not_k", "[^k]", lambda c: c == 0x6B, True),
        ("not_a-z", "[^a-z]", lambda c: 0x61 <= c <= 0x7A, True), ("latin1", "[à-þ]", lambda c: 0xE0 <= c <= 0xFE, False),
        ("greek_lower", "[α-ω]", lambda c: 0x3B1 <= c <= 0x3C9, False),
        ("greek_upper", "[Α-Ω]", lambda c: 0x391 <= c <= 0x3A9, False),
        ("cyrillic", "[а-я]", lambda c: 0x430 <= c <= 0x44F, False),
        ("georgian_mtavruli", "[Ა-Ჰ]", lambda c: 0x1C90 <= c <= 0x1CB0, False),
        ("cherokee", "[Ꭰ-Ᏽ]", lambda c: 0x13A0 <= c <= 0x13F5, False),
        ("title_dz", "[ǅ]", lambda c: c == 0x1C5, False), ("sharp_s", "[ß]", lambda c: c == 0xDF, False),
        ("long_s", "[ſ]", lambda c: c == 0x17F, False), ("kelvin", "[K]", lambda c: c == 0x212A, False),
        ("dot_I", "[İ]", lambda c: c == 0x130, False), ("dotless_i", "[ı]", lambda c: c == 0x131, False),
        ("deseret", "[𐐀-𐐧]", lambda c: 0x10400 <= c <= 0x10427, False),
        ("fullwidth", "[Ａ-Ｚ]", lambda c: 0xFF21 <= c <= 0xFF3A, False),
    ]
    for name, pat, member, neg in classes:
        mem = [c for c in range(0x110000) if member(c)]
        subjc = set()
        for c in mem:
            subjc.update(uc.orbit(c))
            subjc.update(x for x in (uc.upper.get(c), uc.lower.get(c), uc.title.get(c)) if x)
        subjc.update([0x49, 0x69, 0x130, 0x131, 0x17F, 0x212A, 0x6B, 0x4B, 0x73, 0x53, 0xDF, 0x1E9E, 0x2D, 0x30])
        subjc.update(rnd.sample(range(0x20, 0x3000), 30))
        subj = "".join(chr(c) for c in sorted(subjc) if c not in SURR)

        def ev(u, member=member, neg=neg, subj=subj, name=name):
            def simple(c):
                hit = any(member(x) for x in u.orbit(c))
                return hit != neg

            def turk(c):
                hit = any(member(x) for x in _turk_orbit(u, c))
                return hit != neg
            r = {"unicode": findall_pred(subj, simple),
                 "ascii": findall_pred(subj, lambda c: (member(c) or member(ascii_fold(c)) or
                                                        (0x61 <= c <= 0x7A and member(c - 32))) != neg),
                 "turkic": findall_pred(subj, turk), "full": None}
            r["icu"] = r["unicode"]  # ICU: sets use simple matching
            if name in ("a-z", "A-Z"):  # Python re doc: 52 ASCII letters + U+0130 U+0131 U+017F U+212A
                extra = {0x130, 0x131, 0x17F, 0x212A}
                r["python_re"] = findall_pred(subj, lambda c: (0x41 <= c <= 0x5A or 0x61 <= c <= 0x7A or c in extra))
            return r
        for fl in (["i", "u"], ["i", "u", "turkic"], ["i", "u", "ucc"], ["i", "u", "culture_invariant"]):
            out.append(Case(ev, id=f"b/class/{name}/{'+'.join(fl)}", family="b_casefold", claim_key="casefold.class",
                            syntax=["astral_literal"] if any(ord(ch) > 0xFFFF for ch in pat) else [],
                            re=pat, flags=fl, s=subj, mode="findall"))
    # (b5) property classes under /i (closure semantics differ by documentation)
    for g in ("Lu", "Ll", "Lt"):
        subj = "aAǅǆǄĸßẞʼnªΣσςǈ1_"

        def ev(u, g=g, subj=subj):
            lu = lambda c: u.gcat(c) == g  # noqa: E731
            return {"unicode": None,
                    "no_closure": findall_pred(subj, lu),
                    "lc_closure": findall_pred(subj, lambda c: u.gcat(c) in ("Lu", "Ll", "Lt")),
                    "scf_closure": findall_pred(subj, lambda c: any(lu(x) for x in u.orbit(c)))}
        out.append(Case(ev, id=f"b/prop_i/{g}", family="b_casefold", claim_key="casefold.property",
                        syntax=["prop.gc_short"], re="\\p{%s}" % g, flags=["i", "u"], s=subj, mode="findall",
                        note="UTS#18 RL1.5 leaves property closure to the implementation ('specify which properties are closed')"))
    # (b6) backreferences under /i
    pairs = []
    for orb in uc.orbits.values():
        if len(orb) >= 3:
            pairs += [(a, b) for a in orb for b in orb if a != b]
    small = [o for o in uc.orbits.values() if len(o) == 2]
    for o in rnd.sample(small, 150):
        pairs += [(o[0], o[1]), (o[1], o[0])]
    pairs += [(0x69, 0x130), (0x49, 0x131), (0x130, 0x69), (0xDF, 0x1E9E), (0x6B, 0x212A), (0x73, 0x17F)]
    for a, b in sorted(set(pairs)):
        if a in SURR or b in SURR:
            continue
        subj = chr(a) + chr(b)

        def ev(u, subj=subj):
            x, y = ord(subj[0]), ord(subj[1])
            ok = u.scf(x) == u.scf(y)
            okt = u.scf_turkic(x) == u.scf_turkic(y)
            return {"unicode": R([(0, 2)], [[0, 1]]) if ok else NOMATCH,
                    "turkic": R([(0, 2)], [[0, 1]]) if okt else NOMATCH,
                    "ascii": R([(0, 2)], [[0, 1]]) if ascii_fold(x) == ascii_fold(y) else NOMATCH,
                    "full": None}
        out.append(Case(ev, id=f"b/backref/{a:04X}_{b:04X}", family="b_casefold", claim_key="casefold.backref",
                        syntax=["backref"], re="(.)\\1", flags=["i", "u"], s=subj, mode="fullmatch"))
    for pat, subj, name, res in [("(ß)\\1", "ßss", "sharp_s_full", NOMATCH),
                                 ("(ß)\\1", "ßẞ", "sharp_s_simple", R([(0, 2)], [[0, 1]])),
                                 ("(s+)\\1", "ſS", "long_s", R([(0, 2)], [[0, 1]])),
                                 ("(σ+)\\1", "σςΣ", "sigma_odd", NOMATCH)]:
        def ev(u, res=res):
            return {"unicode": res, "full": None}
        out.append(Case(ev, versioned=False, id=f"b/backref/{name}", family="b_casefold", claim_key="casefold.backref",
                        syntax=["backref"], re=pat, flags=["i", "u"], s=subj, mode="fullmatch"))
    return out


def _turk_orbit(u, c):
    k = u.scf_turkic(c)
    res = {c}
    for o in u.orbits.values():
        for x in o:
            if u.scf_turkic(x) == k:
                res.add(x)
    for x in (0x49, 0x69, 0x130, 0x131):
        if u.scf_turkic(x) == k:
            res.add(x)
    return res


# ============================================================ (c) \w, \b, \B
def word_texts(uc, rnd):
    T = [
        "naïve café", "été", "über_alles", "a‿b", "a_b", "x‍y", "x‌y", "١٢٣ abc ٤٥٦",
        "ⅫⅠ Roman", "x² y³", "ǅemal", "東京タワー", "ภาษาไทย", "Ελληνικά λέξη", "кириллица-слово", "日本語テキスト",
        "😀word😀", "a b", "a b", "𝒳𝒴𝒵 𝟏𝟐", "𐐀𐐨𐐁", "ａｂｃ１２３", "ſKs", "K-k", "xःy", "क्षत्रिय",
        "ab҈c", "a·b", "l·l", "it's", "e.g.", "3.14", "_init_", "a­b", "אָב", "ﬁne",
        "aͅb", "Ⓐb", "xʰy", "aⅠb", "〇〡", "a་b", "ᢅᢆ", "a︳b",
    ]
    # random texts: words of word-ish chars (marks only after word chars) separated by non-word chars
    W = [c for c in range(0x20, 0x30000) if c not in SURR and M.w_unicode(uc, c) and uc.gcat(c)[0] != "M"]
    MK = [c for c in range(0x300, 0x30000) if uc.gcat(c) in ("Mn", "Mc", "Me")]
    NW = [c for c in range(0x20, 0x30000) if c not in SURR and not M.w_unicode(uc, c) and uc.assigned(c)
          and c not in M.LINE_MODELS["unicode"][0] and uc.gcat(c) not in ("Cc", "Co")]
    for _ in range(160):
        parts = []
        for _ in range(rnd.randint(2, 6)):
            w = []
            for _ in range(rnd.randint(1, 6)):
                w.append(chr(rnd.choice(W)))
                if rnd.random() < 0.15:
                    w.append(chr(rnd.choice(MK)))
            parts.append("".join(w))
            parts.append("".join(chr(rnd.choice(NW)) for _ in range(rnd.randint(1, 2))))
        T.append("".join(parts))
    # RL1.4 vs Annex C discriminators: nonspacing mark after a non-word char
    T += [" ́a", "-̈x", "a ̀ b"]
    return T


def boundaries(u, s, wpred, attach_marks=False):
    n = len(s)
    cls = [wpred(u, ord(ch)) for ch in s]
    if attach_marks:  # RL1.4: nonspacing marks never divided from base, otherwise ignored
        mark = [u.gcat(ord(ch)) in ("Mn", "Me") for ch in s]
        eff = []
        for i in range(n):
            if mark[i]:
                eff.append(eff[i - 1] if i else False)
            else:
                eff.append(cls[i])
        b = []
        for i in range(n + 1):
            if 0 < i < n and mark[i]:
                b.append(False)
                continue
            left = eff[i - 1] if i else False
            right = eff[i] if i < n else False
            b.append(left != right)
        return b
    return [(cls[i - 1] if i else False) != (cls[i] if i < n else False) for i in range(n + 1)]


def gen_word(uc, S, rnd):
    out = []
    # \w over the whole stratified sample
    for k, subj in enumerate(chunks(S)):
        def ev(u, subj=subj):
            r = {mn: findall_pred(subj, lambda c, f=f: f(u, c)) for mn, f in M.WORD_MODELS.items()}
            return r
        for fl in (["u"], ["u", "ucp"], ["u", "ucc"]):
            out.append(Case(ev, id=f"c/w/{'+'.join(fl)}/{k:03d}", family="c_word", claim_key="word.w", syntax=[],
                            re="\\w", flags=fl, s=subj, mode="findall", tags=["depends_w"]))
    # \w under /iu (ECMAScript extraWordChars)
    subj = "sSſkKKa_1é"

    def ev(u, subj=subj):
        r = {mn: findall_pred(subj, lambda c, f=f: f(u, c)) for mn, f in M.WORD_MODELS.items()}
        r["js_iu"] = findall_pred(subj, lambda c: M.w_js_iu(u, c))
        return r
    for fl in (["i", "u"], ["i", "u", "ucp"], ["i", "u", "ucc"]):
        out.append(Case(ev, id=f"c/w_i/{'+'.join(fl)}", family="c_word", claim_key="word.w", syntax=[],
                        re="\\w", flags=fl, s=subj, mode="findall", tags=["depends_w"]))
    # \b / \B
    texts = word_texts(uc, rnd)
    for ti, t in enumerate(texts):
        for pname, pat in (("b_before", "\\b."), ("b_after", ".\\b"), ("B_before", "\\B.")):
            def ev(u, t=t, pname=pname):
                def res(bnd):
                    if pname == "b_before":
                        return R([(i, i + 1) for i in range(len(t)) if bnd[i]])
                    if pname == "b_after":
                        return R([(i, i + 1) for i in range(len(t)) if bnd[i + 1]])
                    return R([(i, i + 1) for i in range(len(t)) if not bnd[i]])
                r = {mn: res(boundaries(u, t, f)) for mn, f in M.WORD_MODELS.items()}
                r["rl14"] = res(boundaries(u, t, M.w_rl14, attach_marks=True))
                r["icu"] = res(boundaries(u, t, M.w_unicode, attach_marks=True))
                return r
            for fl in (["u"], ["u", "ucp"], ["u", "ucc"]):
                out.append(Case(ev, id=f"c/{pname}/{'+'.join(fl)}/{ti:03d}", family="c_word", claim_key="word.b",
                                syntax=[], re=pat, flags=fl, s=t, mode="findall", tags=["depends_w"]))
    return out


# ============================================================ (d) newline semantics
NL_SUBJECTS = [
    "a\nb\rc\u0085d e f\x0bg\x0ch\r\ni",
    "a\r\nb", "a\n\rb", "a\r\r\nb", "\r\na\r\n", " a ", "a\x0b\x0cb", "a\u0085\u0085b",
    "ab\n", "ab\r\n", "ab\r", "ab ", "ab\u0085", "ab\x0c", "ab\n\n", "ab", "\nab",
]


def line_eval(s, model, pname, flags):
    T, crlf, dot_crlf = M.LINE_MODELS[model]
    n = len(s)
    dotall = "s" in flags
    isT = [ord(ch) in T for ch in s]

    def line_start(i):
        if i == 0:
            return True
        if not isT[i - 1]:
            return False
        return not (crlf and s[i - 1] == "\r" and i < n and s[i] == "\n")

    def line_end(i):
        if i == n:
            return True
        if not isT[i]:
            return False
        return not (crlf and s[i] == "\n" and i > 0 and s[i - 1] == "\r")

    lower = lambda ch: "a" <= ch <= "z"  # noqa: E731
    if pname == "dot":
        m, i = [], 0
        while i < n:
            if dotall:
                if dot_crlf and s[i:i + 2] == "\r\n":
                    m.append((i, i + 2))
                    i += 2
                    continue
                m.append((i, i + 1))
            elif not isT[i]:
                m.append((i, i + 1))
            i += 1
        return R(m)
    if pname == "dotplus":
        m, i = [], 0
        while i < n:
            if isT[i] and not dotall:
                i += 1
                continue
            j = i
            while j < n and (dotall or not isT[j]):
                j += 1
            m.append((i, j))
            i = j
        return R(m)
    if pname == "caret_letter":   # (?m)^[a-z]
        return R([(i, i + 1) for i in range(n) if lower(s[i]) and line_start(i)])
    if pname == "letter_dollar":  # (?m)[a-z]$
        return R([(i, i + 1) for i in range(n) if lower(s[i]) and line_end(i + 1)])
    if pname == "caret_lf":       # (?m)^\n
        return R([(i, i + 1) for i in range(n) if s[i] == "\n" and line_start(i)])
    if pname == "cr_dollar":      # (?m)\r$
        return R([(i, i + 1) for i in range(n) if s[i] == "\r" and line_end(i + 1)])
    if pname == "line_word":      # (?m)^[a-z]+$
        m, i = [], 0
        while i < n:
            if lower(s[i]) and line_start(i):
                j = i
                while j < n and lower(s[j]):
                    j += 1
                if line_end(j):
                    m.append((i, j))
                    i = j
                    continue
            i += 1
        return R(m)
    raise ValueError(pname)


def dollar_nonm(s, model):
    """search '[a-z]$' without multiline. Models for '$' at end-of-subject."""
    n = len(s)
    ends = {n}
    if model == "final_lf" and s.endswith("\n"):
        ends.add(n - 1)
    elif model.startswith("final_") and model != "final_lf":
        T, crlf, _ = M.LINE_MODELS[model[6:]]
        if crlf and s.endswith("\r\n"):
            ends.add(n - 2)
        elif s and ord(s[-1]) in T:
            ends.add(n - 1)
    for i in range(n):
        if "a" <= s[i] <= "z" and (i + 1) in ends:
            return R([(i, i + 1)])
    return NOMATCH


def gen_newline():
    out = []
    pats = [("dot", ".", []), ("dotplus", ".+", []), ("caret_letter", "^[a-z]", ["m"]),
            ("letter_dollar", "[a-z]$", ["m"]), ("caret_lf", "^\\n", ["m"]), ("cr_dollar", "\\r$", ["m"]),
            ("line_word", "^[a-z]+$", ["m"])]
    extra_flagsets = [[], ["nl_any"], ["crlf"], ["unixlines"], ["anynewline"], ["uword"]]
    for si, s in enumerate(NL_SUBJECTS):
        for pname, pat, need in pats:
            variants = [need + ["u"]]
            if pname in ("dot", "dotplus"):
                variants.append(["u", "s"])
            for base in variants:
                for extra in extra_flagsets:
                    fl = base + extra
                    ck = "newline.dot" if pname in ("dot", "dotplus") else "newline.anchors_m"

                    def ev(u, s=s, pname=pname, fl=fl):
                        return {mn: line_eval(s, mn, pname, fl) for mn in M.LINE_MODELS}
                    out.append(Case(ev, versioned=False, id=f"d/{pname}/{'+'.join(fl)}/{si:02d}", family="d_newline",
                                    claim_key=ck, syntax=[], re=pat, flags=fl, s=s, mode="findall"))
        for extra in extra_flagsets:
            fl = ["u"] + extra

            def ev(u, s=s):
                r = {"unicode": None}
                for mn in ("end_only", "final_lf", "final_unicode", "final_java", "final_crlf", "final_dotnet_anynl",
                           "final_icu", "final_js"):
                    r[mn] = dollar_nonm(s, mn)
                return r
            out.append(Case(ev, versioned=False, id=f"d/dollar_nonm/{'+'.join(fl)}/{si:02d}", family="d_newline",
                            claim_key="newline.dollar_end", syntax=[], re="[a-z]$", flags=fl, s=s, mode="search",
                            note="UTS#18 does not define non-multiline $; judged only against documented models"))
    return out


# ============================================================ (e) \s and (f) \d
def gen_space_digit(uc, S):
    out = []
    special = [0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x1C, 0x1D, 0x1E, 0x1F, 0x20, 0x85, 0xA0, 0x1680, 0x180E, 0x200B,
               0x200C, 0x200D, 0x2060, 0xFEFF, 0x202F, 0x205F, 0x3000, 0x2028, 0x2029, 0x00AD, 0x2000, 0x200A]
    ws = sorted(set(special) | set(uc.prop("White_Space")) | {c for c in range(0x110000) if uc.gcat(c)[0] == "Z"})
    subj_ws = "".join(chr(c) for c in ws) + "a1_"
    nd = sorted(c for c in range(0x110000) if uc.gcat(c) in ("Nd", "No", "Nl"))
    subj_nd = nd
    for fam, ck, pat, MODELS, subjects in (
            ("e_space", "space.s", "\\s", M.SPACE_MODELS, [subj_ws] + list(chunks(S))),
            ("f_digit", "digit.d", "\\d", M.DIGIT_MODELS, list(chunks(subj_nd)) + list(chunks(S)))):
        for k, subj in enumerate(subjects):
            def ev(u, subj=subj, MODELS=MODELS):
                return {mn: findall_pred(subj, lambda c, f=f: f(u, c)) for mn, f in MODELS.items()}

            def evn(u, subj=subj, MODELS=MODELS):
                return {mn: findall_pred(subj, lambda c, f=f: not f(u, c)) for mn, f in MODELS.items()}
            for fl in (["u"], ["u", "ucp"], ["u", "ucc"]):
                out.append(Case(ev, id=f"{fam[0]}/{pat[1]}/{'+'.join(fl)}/{k:03d}", family=fam, claim_key=ck, syntax=[],
                                re=pat, flags=fl, s=subj, mode="findall"))
                if k == 0:
                    out.append(Case(evn, id=f"{fam[0]}/{pat[1].upper()}/{'+'.join(fl)}/{k:03d}", family=fam,
                                    claim_key=ck, syntax=[], re=pat.upper(), flags=fl, s=subj, mode="findall"))
                    out.append(Case(ev, id=f"{fam[0]}/class_{pat[1]}/{'+'.join(fl)}/{k:03d}", family=fam,
                                    claim_key=ck, syntax=[], re="[" + pat + "]", flags=fl, s=subj, mode="findall"))
    return out


# ============================================================ (g) possessive / atomic
G_CASES = [
    # (name, pattern, subject, mode, expected m, groups, syntax)
    ("star_poss_fail", "a*+a", "aaaa", "search", [], None, "possessive"),
    ("plus_poss", "a++b", "aaab", "search", [(0, 4)], None, "possessive"),
    ("q_poss_fail", "a?+a", "a", "search", [], None, "possessive"),
    ("q_poss_ok", "a?+a", "aa", "search", [(0, 2)], None, "possessive"),
    ("range_poss", "a{1,3}+a", "aaaa", "search", [(0, 4)], None, "possessive"),
    ("range_poss_fail", "a{1,3}+a", "aaa", "search", [], None, "possessive"),
    ("quote_poss_fail", '".*+"', '"abc"', "search", [], None, "possessive"),
    ("quote_negclass_poss", '"[^"]*+"', 'x"abc"y', "search", [(1, 6)], None, "possessive"),
    ("digits_poss", "\\d++\\.", "123.", "fullmatch", [(0, 4)], None, "possessive"),
    ("group_poss", "(ab)++ab", "ababab", "search", [], None, "possessive"),
    ("group_poss_ok", "(ab)++c", "ababc", "search", [(0, 5)], [[2, 4]], "possessive"),
    ("unicode_poss", "\\p{L}++\\p{L}", "abc", "search", [], None, ["possessive", "prop.gc_short"]),
    ("astral_poss", "😀*+😀", "😀😀", "search", [], None, "possessive"),
    ("astral_poss_ok", "😀++x", "😀😀x", "search", [(0, 3)], None, "possessive"),
    ("findall_poss", "a++", "aa-aaa-a", "findall", [(0, 2), (3, 6), (7, 8)], None, "possessive"),
    ("atomic_plus", "(?>a+)b", "aaab", "search", [(0, 4)], None, "atomic"),
    ("atomic_fail", "(?>a+)a", "aaa", "search", [], None, "atomic"),
    ("atomic_alt", "(?>a|ab)c", "abc", "search", [], None, "atomic"),
    ("nonatomic_alt", "(?:a|ab)c", "abc", "search", [(0, 3)], None, None),
    ("atomic_alt_order", "(?>ab|a)c", "abc", "search", [(0, 3)], None, "atomic"),
    ("atomic_capture", "(?>(a+))(b)", "aab", "search", [(0, 3)], [[0, 2], [2, 3]], "atomic"),
    ("atomic_x", "(?>x*)x", "xxx", "search", [], None, "atomic"),
    ("atomic_lazy", "(?>a+?)b", "aab", "search", [(1, 3)], None, "atomic"),
    ("atomic_nested", "(?>a(?>b+)b)", "abbb", "search", [], None, "atomic"),
    ("atomic_rep", "(?>a|b)+c", "ababc", "search", [(0, 5)], None, "atomic"),
    ("atomic_unicode", "(?>\\p{L}+)\\p{L}", "αβγ", "search", [], None, ["atomic", "prop.gc_short"]),
    ("atomic_astral", "(?>😀+)😀", "😀😀😀", "search", [], None, "atomic"),
    ("atomic_casefold", "(?>k+)K", "kKK", "search", [], None, "atomic"),
    ("atomic_findall", "(?>a+)", "aa-aaa-a", "findall", [(0, 2), (3, 6), (7, 8)], None, "atomic"),
    ("atomic_vs_greedy", "(a+)b", "aaab", "search", [(0, 4)], [[0, 3]], None),
    ("poss_vs_atomic_eq", "(?>a*)b", "aaab", "fullmatch", [(0, 4)], None, "atomic"),
    ("atomic_empty", "(?>)a", "a", "search", [(0, 1)], None, "atomic"),
    ("atomic_lookahead_bt", "(?>.*?)x", "abx", "search", [(2, 3)], None, "atomic"),
]


def gen_backtrack():
    out = []
    for name, pat, subj, mode, m, groups, syn in G_CASES:
        flags = ["u", "i"] if name == "atomic_casefold" else ["u"]
        res = R(m, groups) if (m and groups) else R(m)
        syn = syn if isinstance(syn, list) else ([syn] if syn else [])
        ck = "backtrack.possessive" if "possessive" in syn else "backtrack.atomic"

        def ev(u, res=res):
            return {"unicode": res}
        out.append(Case(ev, versioned=False, id=f"g/{name}", family="g_backtrack", claim_key=ck,
                        syntax=syn, re=pat, flags=flags, s=subj, mode=mode))
    return out


# ============================================================ (h) supplementary code points
H_CASES = [
    ("dot_full", ".", "😀", "fullmatch", [(0, 1)], None, [], "astral.dot"),
    ("dot_anchored", "^.$", "😀", "search", [(0, 1)], None, [], "astral.dot"),
    ("dotdot_fail", "..", "😀", "fullmatch", [], None, [], "astral.dot"),
    ("dot_findall", ".", "a😀b𝒳c", "findall", [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5)], None, [], "astral.dot"),
    ("offset_literal", "b", "😀b😀b", "findall", [(1, 2), (3, 4)], None, [], "astral.offsets"),
    ("offset_group", "(b)(😀)", "😀b😀", "search", [(1, 3)], [[1, 2], [2, 3]], [], "astral.offsets"),
    ("offset_tail", "c$", "𝒳𝒴𝒵c", "search", [(3, 4)], None, [], "astral.offsets"),
    ("quant_astral", "😀{2}", "😀😀", "fullmatch", [(0, 2)], None, [], "astral.quant"),
    ("quant_astral_plus", "😀+", "x😀😀😀y", "search", [(1, 4)], None, [], "astral.quant"),
    ("class_range_astral", "[😀-🙏]", "a😀🙏🙐", "findall", [(1, 2), (2, 3)], None, ["astral_literal"], "astral.class"),
    ("class_astral_single", "[😀x]", "x😀y", "findall", [(0, 1), (1, 2)], None, ["astral_literal"], "astral.class"),
    ("negclass_astral", "[^a]", "😀", "fullmatch", [(0, 1)], None, [], "astral.class"),
    ("negclass_astral2", "[^😀]", "😁", "fullmatch", [(0, 1)], None, ["astral_literal"], "astral.class"),
    ("class_bmp_to_astral", "[一-\U00020000]", "一𠀀𠀁", "findall", [(0, 1), (1, 2)], None, ["astral_literal"], "astral.class"),
    ("prop_astral", "\\p{L}", "𝒳", "fullmatch", [(0, 1)], None, ["prop.gc_short"], "astral.class"),
    ("prop_astral_findall", "\\p{Lu}", "𐐀𐐨𝐀", "findall", [(0, 1), (2, 3)], None, ["prop.gc_short"], "astral.class"),
    ("esc_x_brace", "\\x{1F600}", "a😀", "search", [(1, 2)], None, ["esc.x_brace"], "astral.escape"),
    ("esc_u_brace", "\\u{1F600}", "a😀", "search", [(1, 2)], None, ["esc.u_brace"], "astral.escape"),
    ("esc_U8", "\\U0001F600", "a😀", "search", [(1, 2)], None, ["esc.U8"], "astral.escape"),
    ("esc_surrogate_pair", "\\uD83D\\uDE00", "a😀", "search", [(1, 2)], None, ["esc.u_surrogate_pair"], "astral.escape"),
    ("esc_class_x_brace", "[\\x{1F600}-\\x{1F64F}]+", "a😀🙏b", "search", [(1, 3)], None, ["esc.x_brace"], "astral.escape"),
    ("casefold_astral", "𐐀", "𐐨", "fullmatch", [(0, 1)], None, [], "astral.casefold"),
    ("casefold_astral_class", "[𐐀-𐐧]", "𐐨𐑏", "findall", [(0, 1), (1, 2)], None, ["astral_literal"], "astral.casefold"),
    ("emoji_zwj_dot", ".", "👩‍💻", "findall", [(0, 1), (1, 2), (2, 3)], None, [], "astral.dot"),
    ("last_plane", ".", "\U0010FFFD", "fullmatch", [(0, 1)], None, [], "astral.dot"),
    ("max_cp_class", "[\U00100000-\U0010FFFF]", "\U0010FFFD", "fullmatch", [(0, 1)], None, ["astral_literal"], "astral.class"),
]


def gen_astral():
    out = []
    for name, pat, subj, mode, m, groups, syn, ck in H_CASES:
        flags = ["u", "i"] if "casefold" in name else ["u"]
        res = R(m, groups) if groups else R(m)

        def ev(u, res=res):
            return {"unicode": res}
        out.append(Case(ev, versioned=False, id=f"h/{name}", family="h_astral", claim_key=ck, syntax=syn,
                        re=pat, flags=flags, s=subj, mode=mode))
    return out


# ============================================================ (i) set operations
def gen_setops(uc, S, rnd):
    out = []
    L = lambda u, c: u.gcat(c)[0] == "L"  # noqa: E731
    Lu = lambda u, c: u.gcat(c) == "Lu"  # noqa: E731
    N = lambda u, c: u.gcat(c)[0] == "N"  # noqa: E731
    Gk = lambda u, c: u.sc(c) == "Greek"  # noqa: E731
    specs = [
        ("L_minus_Lu", "[\\p{L}--\\p{Lu}]", ["setops.dashdash"], lambda u, c: L(u, c) and not Lu(u, c)),
        ("L_and_Greek", "[\\p{L}&&\\p{sc=Greek}]", ["setops.ampamp", "prop.sc_eq"], lambda u, c: L(u, c) and Gk(u, c)),
        ("N_minus_ascii", "[\\p{N}--[0-9]]", ["setops.dashdash", "setops.nested"], lambda u, c: N(u, c) and not 0x30 <= c <= 0x39),
        ("Greek_minus_L", "[\\p{sc=Greek}--\\p{L}]", ["setops.dashdash", "prop.sc_eq"], lambda u, c: Gk(u, c) and not L(u, c)),
        ("nested_minus", "[[\\p{L}]--[\\p{Lu}]]", ["setops.dashdash", "setops.nested"], lambda u, c: L(u, c) and not Lu(u, c)),
        ("java_and_neg", "[\\p{L}&&[^\\p{Lu}]]", ["setops.ampamp", "setops.nested"], lambda u, c: L(u, c) and not Lu(u, c)),
        ("dotnet_sub", "[\\p{L}-[\\p{Lu}]]", ["setops.dotnet_sub"], lambda u, c: L(u, c) and not Lu(u, c)),
        ("symdiff", "[\\p{Lu}~~\\p{sc=Greek}]", ["setops.tilde", "prop.sc_eq"], lambda u, c: Lu(u, c) != Gk(u, c)),
        ("ascii_and_letter", "[a-z&&[^aeiou]]", ["setops.ampamp", "setops.nested"], lambda u, c: 0x61 <= c <= 0x7A and chr(c) not in "aeiou"),
        ("ascii_minus", "[a-z--[aeiou]]", ["setops.dashdash", "setops.nested"], lambda u, c: 0x61 <= c <= 0x7A and chr(c) not in "aeiou"),
    ]
    probe = "-&~[]^aeiouxyzAEIOUXYZ0123٣ΑαΩω"
    subj_list = [probe + "".join(map(chr, sorted(rnd.sample(S, 1500))))] + list(chunks(S))[:3]
    for name, pat, syn, pred in specs:
        for k, subj in enumerate(subj_list):
            def ev(u, subj=subj, pred=pred):
                return {"unicode": findall_pred(subj, lambda c: pred(u, c))}
            for fl in (["u"], ["v"], ["u", "v1"], ["u", "ext_class"]):
                out.append(Case(ev, id=f"i/{name}/{'+'.join(fl)}/{k:02d}", family="i_setops", claim_key="setops",
                                syntax=syn, re=pat, flags=fl, s=subj, mode="findall"))
    return out


# ============================================================ driver
FAMILIES = {"a": "a_props", "b": "b_casefold", "c": "c_word", "d": "d_newline", "e": "e_space", "f": "f_digit",
            "g": "g_backtrack", "h": "h_astral", "i": "i_setops"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", default="a,b,c,d,e,f,g,h,i")
    ap.add_argument("--out", default=os.path.join(ROOT, "corpus"))
    ap.add_argument("--seed", type=int, default=18)
    a = ap.parse_args()
    fams = a.families.split(",")
    vers = UCDMOD.versions()
    latest = vers[-1]
    uv = {v: UCDMOD.load(v) for v in vers}
    uc = uv[latest]
    rnd = random.Random(a.seed)
    S = build_sample(uc, list(uv.values()), rnd)
    print(f"UCD versions {vers}; sample {len(S)} code points", file=sys.stderr)
    cases = []
    if "a" in fams:
        cases += gen_props(uc, S, random.Random(a.seed + 1))
    if "b" in fams:
        cases += gen_casefold(uc, random.Random(a.seed + 2))
    if "c" in fams:
        cases += gen_word(uc, S, random.Random(a.seed + 3))
    if "d" in fams:
        cases += gen_newline()
    if "e" in fams or "f" in fams:
        cases += [c for c in gen_space_digit(uc, S) if c.d["family"][0] in fams]
    if "g" in fams:
        cases += gen_backtrack()
    if "h" in fams:
        cases += gen_astral()
    if "i" in fams:
        cases += gen_setops(uc, S, random.Random(a.seed + 4))
    os.makedirs(a.out, exist_ok=True)
    files = {}
    ids = set()
    for c in cases:
        d = dict(c.d)
        assert d["id"] not in ids, d["id"]
        ids.add(d["id"])
        res = c.ev(uc)
        d["models"] = sorted(res)
        full_latest = dict(res)
        d["unicode_expected"] = res.pop("unicode")
        alt = {k: v for k, v in res.items() if v != d["unicode_expected"]}
        if c.versioned:
            for v in vers[:-1]:
                rall = c.ev(uv[v])
                rv = rall["unicode"]
                if rv != d["unicode_expected"]:
                    alt["ucd:" + v] = rv
                # every other model is version-dependent too (sc/scx/ascii-under-i/engine \w sets ...):
                # "<model>@ucd:<ver>" holds that model's result under the older UCD where it differs from latest
                for m, mv in rall.items():
                    if m != "unicode" and mv != full_latest.get(m):
                        alt[m + "@ucd:" + v] = mv
        if alt:
            d["alt_expected"] = alt
        d.setdefault("tags", [])
        if d.get("note") is None:
            d.pop("note", None)
        files.setdefault(d["family"], []).append(d)
    manifest = {"ucd_latest": latest, "ucd_versions": vers, "seed": a.seed, "sample_size": len(S), "families": {}}
    for fam, lst in sorted(files.items()):
        p = os.path.join(a.out, fam + ".jsonl")
        with open(p, "w", encoding="utf-8") as f:
            for d in lst:
                f.write(json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n")
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        manifest["families"][fam] = {"cases": len(lst), "bytes": os.path.getsize(p), "sha256": h,
                                     "with_version_alts": sum(1 for d in lst if any(k.startswith("ucd:") for k in d.get("alt_expected", {})))}
        print(f"{fam}: {len(lst)} cases", file=sys.stderr)
    if os.path.exists(os.path.join(a.out, "MANIFEST.json")):
        old = json.load(open(os.path.join(a.out, "MANIFEST.json")))
        for k, v in old.get("families", {}).items():
            manifest["families"].setdefault(k, v)
    json.dump(manifest, open(os.path.join(a.out, "MANIFEST.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
