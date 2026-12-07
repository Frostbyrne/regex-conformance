"""Minimal, dependency-free loader for the Unicode Character Database files in data/ucd/<ver>/.

Everything is derived from the UCD text files; nothing comes from the host Python's unicodedata
(which has its own, older Unicode version)."""
import os
import re
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UCD_DIR = os.path.join(ROOT, "data", "ucd")
MAXCP = 0x110000
BINPROPS = {"White_Space", "Join_Control", "Alphabetic", "Uppercase", "Lowercase", "Cased", "Emoji",
            "Emoji_Presentation", "Extended_Pictographic", "Ideographic", "Math", "Dash", "Hex_Digit",
            "ASCII_Hex_Digit", "Noncharacter_Code_Point", "Diacritic"}


def versions():
    vs = [v for v in os.listdir(UCD_DIR) if re.fullmatch(r"\d+\.\d+\.\d+", v)]
    return sorted(vs, key=lambda v: tuple(map(int, v.split("."))))


def latest():
    return versions()[-1]


def _lines(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if line:
                yield [x.strip() for x in line.split(";")]


def _rng(field):
    if ".." in field:
        a, b = field.split("..")
        return int(a, 16), int(b, 16)
    a = int(field, 16)
    return a, a


class UCD:
    def __init__(self, ver):
        self.ver = ver
        d = os.path.join(UCD_DIR, ver)
        self.dir = d
        # ---- UnicodeData.txt
        self.gc = bytearray(MAXCP)  # index into GC_CODES; default Cn
        self.GC_CODES = ["Cn"]
        gci = {"Cn": 0}
        self.bidi = {}
        self.numeric = set()  # Numeric_Type in (De, Di, Nu) i.e. field 8 non-empty
        self.decimal = set()  # field 6 non-empty
        self.upper, self.lower, self.title = {}, {}, {}
        first = None
        for f in _lines(os.path.join(d, "UnicodeData.txt")):
            cp = int(f[0], 16)
            g = f[2]
            if g not in gci:
                gci[g] = len(self.GC_CODES)
                self.GC_CODES.append(g)
            name = f[1]
            rng = [cp]
            if name.endswith(", First>"):
                first = cp
                continue
            if name.endswith(", Last>"):
                rng = range(first, cp + 1)
            for c in rng:
                self.gc[c] = gci[g]
                if f[4] in ("WS", "B", "S"):
                    self.bidi[c] = f[4]
                if f[6]:
                    self.decimal.add(c)
                if f[8]:
                    self.numeric.add(c)
            if f[12]:
                self.upper[cp] = int(f[12], 16)
            if f[13]:
                self.lower[cp] = int(f[13], 16)
            if f[14]:
                self.title[cp] = int(f[14], 16)
        # ---- aliases
        self.gc_long = {}   # short -> long
        self.gc_groups = {}  # 'L' -> set of 2-letter codes
        self.sc_short2long, self.sc_long2short = {}, {}
        for f in _lines(os.path.join(d, "PropertyValueAliases.txt")):
            if f[0] == "gc":
                self.gc_long[f[1]] = f[2]
            elif f[0] == "sc":
                self.sc_short2long[f[1]] = f[2]
                self.sc_long2short[f[2]] = f[1]
        # gc groups from the comments of PropertyValueAliases (e.g. "gc ; L ; Letter # Ll | Lm | Lo | Lt | Lu")
        with open(os.path.join(d, "PropertyValueAliases.txt"), encoding="utf-8") as fh:
            for line in fh:
                m = re.match(r"gc ; (\w+)\s*; \w+(?:\s*; \w+)?\s*# ([\w |]+)$", line.strip())
                if m:
                    self.gc_groups[m.group(1)] = set(x.strip() for x in m.group(2).split("|"))
        # ---- scripts
        self.script = {}  # cp -> long name; default Unknown
        for f in _lines(os.path.join(d, "Scripts.txt")):
            a, b = _rng(f[0])
            for c in range(a, b + 1):
                self.script[c] = f[1]
        self.scx = {}  # cp -> frozenset(short names) ; default {short(sc)}
        for f in _lines(os.path.join(d, "ScriptExtensions.txt")):
            a, b = _rng(f[0])
            v = frozenset(f[1].split())
            for c in range(a, b + 1):
                self.scx[c] = v
        # ---- binary properties
        self.binprops = {}
        for fn in ("PropList.txt", "DerivedCoreProperties.txt", os.path.join("emoji", "emoji-data.txt")):
            for f in _lines(os.path.join(d, fn)):
                if len(f) != 2:
                    continue  # e.g. InCB ; Linker
                if f[1] not in BINPROPS:
                    continue
                a, b = _rng(f[0])
                s = self.binprops.setdefault(f[1], set())
                s.update(range(a, b + 1))
        # ---- case folding
        self.cf_C, self.cf_S, self.cf_F, self.cf_T = {}, {}, {}, {}
        for f in _lines(os.path.join(d, "CaseFolding.txt")):
            cp = int(f[0], 16)
            tgt = tuple(int(x, 16) for x in f[2].split())
            {"C": self.cf_C, "S": self.cf_S, "F": self.cf_F, "T": self.cf_T}[f[1]][cp] = tgt

    # ---------------- general category / scripts
    def gcat(self, c):
        return self.GC_CODES[self.gc[c]]

    def in_gc(self, c, code):
        g = self.gcat(c)
        if len(code) == 1:
            return g[0] == code
        if code == "LC":
            return g in ("Lu", "Ll", "Lt")
        return g == code

    def sc(self, c):
        return self.script.get(c, "Unknown")

    def sc_short(self, c):
        return self.sc_long2short.get(self.sc(c), "Zzzz")

    def scx_of(self, c):
        return self.scx.get(c) or frozenset([self.sc_short(c)])

    def prop(self, name):
        return self.binprops.get(name, set())

    def assigned(self, c):
        return self.gcat(c) != "Cn"

    # ---------------- case folding
    def scf(self, c):
        t = self.cf_C.get(c) or self.cf_S.get(c)
        return t[0] if t else c

    def scf_turkic(self, c):
        t = self.cf_T.get(c)
        return t[0] if t else self.scf(c)

    def full_fold(self, c, turkic=False):
        if turkic and c in self.cf_T:
            return self.cf_T[c]
        t = self.cf_C.get(c) or self.cf_F.get(c)
        return t if t else (c,)

    def fold_string(self, s, full=True, turkic=False):
        out = []
        for ch in s:
            c = ord(ch)
            if full:
                out.extend(self.full_fold(c, turkic))
            else:
                out.append(self.scf_turkic(c) if turkic else self.scf(c))
        return tuple(out)

    @property
    def orbits(self):
        """Simple-case-folding equivalence classes with >1 member: scf-target -> sorted list."""
        if not hasattr(self, "_orbits"):
            o = {}
            for src in list(self.cf_C) + list(self.cf_S):
                o.setdefault(self.scf(src), set()).add(src)
            for k, v in o.items():
                v.add(k)
            self._orbits = {k: sorted(v) for k, v in o.items()}
        return self._orbits

    def orbit(self, c):
        return self.orbits.get(self.scf(c), [c])


@lru_cache(maxsize=None)
def load(ver=None):
    return UCD(ver or latest())
