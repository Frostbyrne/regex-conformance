#!/usr/bin/env python3
"""Builds claims/claims.json from the per-engine claim table below.

Every quote is verified to occur (whitespace/markup-normalised) in the cached copy of the engine's OWN
documentation under claims/docs/ — the build fails if a quote cannot be found.

Claim entry: {"when": [flags that must all be present in the case], "model": <model name or null>,
              "explicit": bool, "doc": <doc key>, "quote": "..."}
  model null      -> the docs make no testable claim (divergence = DIALECT_DIFF)
  explicit false  -> behaviour inferred/inherited, not stated (divergence = DIALECT_DIFF, flagged)
Syntax entry: {"when": [...], "supported": true|false|null, "doc":..., "quote":...}
The driver picks, per case, the applicable entry with the most 'when' flags."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = {
    "pcre2pattern": ("https://www.pcre.org/current/doc/html/pcre2pattern.html", "pcre2pattern.txt"),
    "pcre2unicode": ("https://www.pcre.org/current/doc/html/pcre2unicode.html", "pcre2unicode.txt"),
    "pcre2api": ("https://www.pcre.org/current/doc/html/pcre2api.html", "pcre2api.txt"),
    "re2syntax": ("https://github.com/google/re2/wiki/Syntax", "re2_syntax.md"),
    "re2h": ("https://github.com/google/re2/blob/main/re2/re2.h", "re2_h.txt"),
    "gosyntax": ("https://pkg.go.dev/regexp/syntax@go1.26.5", "go_regexp_syntax.txt"),
    "goregexp": ("https://pkg.go.dev/regexp@go1.26.5", "go_regexp.txt"),
    "rustlib": ("https://docs.rs/regex/1.13.2/regex/", "rust_regex_1.13.2_lib.rs"),
    "rustunicode": ("https://github.com/rust-lang/regex/blob/1.13.2/UNICODE.md", "rust_regex_UNICODE.md"),
    "pyre": ("https://docs.python.org/3.14/library/re.html", "python_re_3.14.txt"),
    "pyregex": ("https://github.com/mrabarnett/mrab-regex/blob/hg/README.rst", "python_regex_README.rst"),
    "ecma262": ("https://tc39.es/ecma262/ (draft fetched 2026-12-07; sections 22.2.2.7.3 Canonicalize, "
                "22.2.2.9.3 WordCharacters, 22.2.2.9 CharacterClassEscape, 22.2.2.6 Assertion, 22.2.2.7 Atom, 22.2.2.9.? "
                "UnicodeMatchProperty tables, 12.3 Line Terminators)", "ecma262.txt"),
    "java": ("https://docs.oracle.com/en/java/javase/26/docs/api/java.base/java/util/regex/Pattern.html", "java_pattern.txt"),
    "dnclasses": ("https://learn.microsoft.com/en-us/dotnet/standard/base-types/character-classes-in-regular-expressions", "dotnet_classes.md"),
    "dnoptions": ("https://learn.microsoft.com/en-us/dotnet/standard/base-types/regular-expression-options", "dotnet_options.md"),
    "dnanchors": ("https://learn.microsoft.com/en-us/dotnet/standard/base-types/anchors-in-regular-expressions", "dotnet_anchors.md"),
    "dngrouping": ("https://learn.microsoft.com/en-us/dotnet/standard/base-types/grouping-constructs-in-regular-expressions", "dotnet_grouping.md"),
    "icu": ("https://unicode-org.github.io/icu/userguide/strings/regexp.html", "icu_regexp.md"),
    "onigre": ("https://github.com/kkos/oniguruma/blob/master/doc/RE", "onig_RE.txt"),
    "onigapi": ("https://github.com/kkos/oniguruma/blob/master/doc/API", "onig_API.txt"),
    "onigprops": ("https://github.com/kkos/oniguruma/blob/master/doc/UNICODE_PROPERTIES", "onig_UNICODE_PROPERTIES.txt"),
    "uts18": ("https://www.unicode.org/reports/tr18/tr18-25.html", "uts18.txt"),
}


def norm(t):
    t = re.sub(r"</?[a-zA-Z][^<>]*>", " ", t)
    t = t.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    t = re.sub(r"(?m)^\s*//\s?", "", t)
    t = re.sub(r"[`*\\|]", "", t)
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"\(\s+", "(", t)
    t = re.sub(r"\s+([),.;:])", r"\1", t)
    return t.strip()


_cache = {}
MISSING = []


def verify(doc, quote):
    if doc not in _cache:
        _cache[doc] = norm(open(os.path.join(HERE, "docs", DOCS[doc][1]), encoding="utf-8", errors="replace").read())
    if norm(quote) not in _cache[doc]:
        MISSING.append(f"QUOTE NOT FOUND in {doc}: {quote!r}")


def C(model, doc=None, quote=None, when=(), explicit=True, note=None):
    e = {"when": list(when), "model": model, "explicit": bool(explicit and model is not None)}
    if doc:
        e["doc"], e["url"], e["quote"] = doc, DOCS[doc][0], quote
    if note:
        e["note"] = note
    return e


def S(supported, doc=None, quote=None, when=(), note=None):
    e = {"when": list(when), "supported": supported}
    if doc:
        e["doc"], e["url"], e["quote"] = doc, DOCS[doc][0], quote
    if note:
        e["note"] = note
    return e


ALLPROP = ["prop.gc_short", "prop.gc_long", "prop.gc_eq", "prop.gc_eq_long", "prop.java_is_gc", "prop.gc_oneletter",
           "prop.gc_value_LC", "prop.gc_value_Cn", "prop.sc_bare", "prop.sc_eq", "prop.sc_eq_long", "prop.java_is_script",
           "prop.scx", "prop.scx_long", "prop.binary", "prop.binary_abbr", "prop.java_is_binary"]
OTHER = ["backref", "possessive", "atomic", "esc.x_brace", "esc.u_brace", "esc.U8", "esc.u_surrogate_pair",
         "astral_literal", "setops.dashdash", "setops.ampamp", "setops.nested", "setops.tilde", "setops.dotnet_sub"]

E = {}

# ------------------------------------------------------------------ PCRE2
uni = ("pcre2unicode", "If either PCRE2_UTF or PCRE2_UCP is set, upper/lower case processing makes use of Unicode "
       "properties except for characters whose code points are less than 128 and that have at most two case-equivalent values.")
E["pcre2"] = {
    "name": "PCRE2", "flags_map": {"u": "PCRE2_UTF", "ucp": "PCRE2_UCP", "i": "PCRE2_CASELESS", "m": "PCRE2_MULTILINE",
                                    "s": "PCRE2_DOTALL", "x": "PCRE2_EXTENDED", "nl_any": "PCRE2_NEWLINE_ANY (compile context)",
                                    "turkic": "PCRE2_EXTRA_TURKISH_CASING", "caseless_restrict": "PCRE2_EXTRA_CASELESS_RESTRICT",
                                    "ext_class": "PCRE2_ALT_EXTENDED_CLASS"},
    "uts18_claim": None,
    "syntax": {
        "prop.gc_short": [S(True, "pcre2pattern", "The following general category property codes are supported:")],
        "prop.gc_oneletter": [S(True, "pcre2pattern", "If only one letter is specified with \\p or \\P, it includes all the general category properties that start with that letter.")],
        "prop.gc_value_LC": [S(True, "pcre2pattern", "Lc Cased letter")],
        "prop.gc_value_Cn": [S(True, "pcre2pattern", "Cn Unassigned")],
        "prop.gc_long": [S(False, "pcre2pattern", "The long synonyms for property names that Perl supports (such as \\p{Letter}) are not supported by PCRE2, nor is it permitted to prefix any of these properties with \"Is\".")],
        "prop.java_is_gc": [S(False, "pcre2pattern", "nor is it permitted to prefix any of these properties with \"Is\".")],
        "prop.java_is_script": [S(False, "pcre2pattern", "nor is it permitted to prefix any of these properties with \"Is\".")],
        "prop.java_is_binary": [S(False, "pcre2pattern", "nor is it permitted to prefix any of these properties with \"Is\".")],
        "prop.sc_bare": [S(True, "pcre2pattern", "If a script name is given without a property type, for example, \\p{Adlam}, it is treated as \\p{scx:Adlam}.")],
        "prop.sc_eq": [S(True, "pcre2pattern", "The full names \"script\" and \"script extensions\" for the property types are recognized and, as for all property specifications, an equals sign is an alternative to the colon.")],
        "prop.sc_eq_long": [S(True, "pcre2pattern", "The full names \"script\" and \"script extensions\" for the property types are recognized")],
        "prop.scx": [S(True, "pcre2pattern", "\\p{scx:Adlam} matches, in addition, characters that have Adlam in their extensions list.")],
        "prop.scx_long": [S(None, note="'script extensions' (with space) is documented; 'Script_Extensions' relies on loose matching")],
        "prop.binary": [S(True, "pcre2pattern", "a number of binary (yes/no) properties")],
        "backref": [S(True)], "possessive": [S(True, "pcre2pattern", "called a \"possessive quantifier\" can be used.")],
        "atomic": [S(True, "pcre2pattern", "Atomic groups are not capture groups.")],
        "esc.x_brace": [S(True)], "esc.u_brace": [S(False)], "esc.U8": [S(False)], "astral_literal": [S(True, when=["u"])],
        "setops.dashdash": [S(False), S(True, "pcre2pattern", "within the UTS#18 extended syntax, there are operators \"||\", \"&&\", \"--\" and \"~~\" which denote character class union, intersection, subtraction,", when=["ext_class"])],
        "setops.ampamp": [S(False), S(True, "pcre2pattern", "there are operators \"||\", \"&&\", \"--\" and \"~~\"", when=["ext_class"])],
        "setops.tilde": [S(False), S(True, "pcre2pattern", "there are operators \"||\", \"&&\", \"--\" and \"~~\"", when=["ext_class"])],
        "setops.nested": [S(False), S(True, "pcre2pattern", "[\\p{L}&&[\\p{Thai}||\\p{Greek}]] matches any letter that is in", when=["ext_class"])],
        "setops.dotnet_sub": [S(False)],
    },
    "families": {
        "props.gc": [C("unicode", "pcre2pattern", "Each character has exactly one Unicode general category property, specified by a two-letter abbreviation.")],
        "props.script": [C("unicode", "pcre2pattern", "\\p{sc:Adlam} matches characters whose basic script is Adlam")],
        "props.script_bare": [C("scx", "pcre2pattern", "If a script name is given without a property type, for example, \\p{Adlam}, it is treated as \\p{scx:Adlam}.")],
        "props.scx": [C("unicode", "pcre2pattern", "\\p{scx:Adlam} matches, in addition, characters that have Adlam in their extensions list.")],
        "props.binary": [C("unicode", "pcre2pattern", "a number of binary (yes/no) properties")],
        "casefold.literal": [C(None, note="integration glue: without PCRE2_UTF/UCP the quoted Unicode casing does not apply (8-bit locale tables)"), C("unicode", *uni, when=["u"]), C("unicode", *uni, when=["ucp"]), C("turkic", "pcre2unicode", "With PCRE2_EXTRA_TURKISH_CASING: 'i' = U+0130 (capital I with dot above) U+0131 (small dotless i) = 'I'", when=["turkic"]),
                             C(None, when=["caseless_restrict"])],
        "casefold.multichar": [C(None, note="integration glue: without PCRE2_UTF/UCP the quoted Unicode casing does not apply (8-bit locale tables)"), C("unicode", *uni, when=["u"], note="per-character case equivalence only (no multi-character folding is documented)"),
                               C("unicode", *uni, when=["ucp"], note="per-character case equivalence only"), C("turkic", "pcre2unicode", "With PCRE2_EXTRA_TURKISH_CASING: 'i' = U+0130 (capital I with dot above) U+0131 (small dotless i) = 'I'", when=["turkic"]), C(None, when=["caseless_restrict"])],
        "casefold.class": [C(None, note="integration glue: without PCRE2_UTF/UCP the quoted Unicode casing does not apply (8-bit locale tables)"), C("unicode", "pcre2pattern", "When caseless matching is set, any letters in a class represent both their upper case and lower case versions", when=["u"]),
                           C("unicode", "pcre2pattern", "When caseless matching is set, any letters in a class represent both their upper case and lower case versions", when=["ucp"]), C(None, when=["caseless_restrict"]),
                           C("turkic", "pcre2unicode", "With PCRE2_EXTRA_TURKISH_CASING: 'i' = U+0130 (capital I with dot above) U+0131 (small dotless i) = 'I'", when=["turkic"])],
        "casefold.backref": [C(None, note="integration glue: without PCRE2_UTF/UCP the quoted Unicode casing does not apply (8-bit locale tables)"), C("unicode", *uni, when=["u"]), C("unicode", *uni, when=["ucp"]), C("turkic", "pcre2unicode", "With PCRE2_EXTRA_TURKISH_CASING: 'i' = U+0130 (capital I with dot above) U+0131 (small dotless i) = 'I'", when=["turkic"]), C(None, when=["caseless_restrict"])],
        "casefold.property": [C("lc_closure", "pcre2unicode", "From release 10.45 the Unicode letter properties Lu (upper case), Ll (lower case), and Lt (title case) are all treated as Lc (cased letter) when caseless matching is set by the PCRE2_CASELESS option or (?i) within the pattern.")],
        "word.w": [C("ascii", "pcre2pattern", "By default, characters whose code points are greater than 127 never match \\d, \\s, or \\w, and always match \\D, \\S, and \\W"),
                   C("pcre2_ucp", "pcre2pattern", "\\w any character that matches \\p{L}, \\p{N}, \\p{Mn}, or \\p{Pc}", when=["ucp"])],
        "word.b": [C("ascii", "pcre2unicode", "Note that this also applies to \\b and \\B, because they are defined in terms of \\w and \\W."),
                   C("pcre2_ucp", "pcre2pattern", "Note also that PCRE2_UCP affects \\b, and \\B because they are defined in terms of \\w and \\W.", when=["ucp"])],
        "space.s": [C("ascii", "pcre2pattern", "By default, characters whose code points are greater than 127 never match \\d, \\s, or \\w"),
                    C("pcre2_ucp", "pcre2pattern", "\\s any character that matches \\p{Z} or \\h or \\v", when=["ucp"])],
        "digit.d": [C("ascii", "pcre2pattern", "By default, characters whose code points are greater than 127 never match \\d, \\s, or \\w"),
                    C("unicode", "pcre2pattern", "\\d any character that matches \\p{Nd} (decimal digit)", when=["ucp"])],
        "newline.dot": [C("lf", "pcre2pattern", ". match any character except newline (by default)", note="build default newline convention is LF"),
                        C("unicode", "pcre2pattern", "(*ANY) all Unicode newline sequences", when=["nl_any"])],
        "newline.anchors_m": [C("lf", "pcre2pattern", "The newline convention affects where the circumflex and dollar assertions are"),
                              C("unicode", "pcre2pattern", "(*ANY) all Unicode newline sequences", when=["nl_any"])],
        "newline.dollar_end": [C("final_lf", "pcre2pattern", "The dollar character is an assertion that is true only if the current matching point is at the end of the subject string, or immediately before a newline at the end of the string (by default)"),
                               C("final_unicode", "pcre2pattern", "(*ANY) all Unicode newline sequences", when=["nl_any"])],
        "backtrack.possessive": [C("unicode", "pcre2pattern", "there is no difference in the meaning of a possessive quantifier and the equivalent atomic group")],
        "backtrack.atomic": [C("unicode", "pcre2pattern", "(?>\\d+) can only match an entire sequence of digits.")],
        "astral": [C("unicode", "pcre2unicode", "The character escapes \\b, \\B, \\d, \\D, \\s, \\S, \\w, and \\W correctly test characters of any code value", when=["u"])],
        "setops": [C("unicode", "pcre2pattern", "The PCRE2_ALT_EXTENDED_CLASS option enables an alternative to Perl's (?[...]) syntax, allowing instead extended class behaviour inside ordinary [...] character classes.", when=["ext_class"])],
    },
}

# ------------------------------------------------------------------ RE2 / Go
re2_simple = ("re2h", "When using UTF-8 encoding, case-insensitive matching will perform simple case folding, not full case folding.")
re2_common_syntax = {
    "prop.gc_short": [S(True, "re2syntax", "Unicode character class names--general category")],
    "prop.gc_oneletter": [S(True, "re2syntax", "Unicode character class (one-letter name)")],
    "prop.gc_value_LC": [S(False, "re2syntax", "LC cased letter (NOT SUPPORTED)")],
    "prop.gc_value_Cn": [S(False, "re2syntax", "Cn unassigned code points (NOT SUPPORTED)")],
    "prop.gc_long": [S(False)], "prop.gc_eq": [S(False)], "prop.gc_eq_long": [S(False)], "prop.java_is_gc": [S(False)],
    "prop.sc_bare": [S(True, "re2syntax", "Unicode character class names--scripts")],
    "prop.sc_eq": [S(False)], "prop.sc_eq_long": [S(False)], "prop.java_is_script": [S(False)], "prop.scx": [S(False)],
    "prop.scx_long": [S(False)], "prop.binary": [S(False)], "prop.binary_abbr": [S(False)], "prop.java_is_binary": [S(False)],
    "backref": [S(False, "re2syntax", "backreference (NOT SUPPORTED)")],
    "possessive": [S(False, "re2syntax", "one or more x, possessive (NOT SUPPORTED)")],
    "atomic": [S(False, "re2syntax", "possessive match of re (NOT SUPPORTED)")],
    "esc.x_brace": [S(True)], "esc.u_brace": [S(False)], "esc.U8": [S(False)], "esc.u_surrogate_pair": [S(False)],
    "astral_literal": [S(True)],
    "setops.dashdash": [S(False)], "setops.ampamp": [S(False)], "setops.tilde": [S(False)], "setops.nested": [S(False)],
    "setops.dotnet_sub": [S(False)],
}
re2_fam = {
    "props.gc": [C("unicode", "re2syntax", "Unicode character class names--general category")],
    "props.script_bare": [C("sc", "re2syntax", "Unicode character class names--scripts")],
    "casefold.literal": [C("unicode", *re2_simple)], "casefold.multichar": [C("unicode", *re2_simple)],
    "casefold.class": [C("unicode", *re2_simple)],
    "word.w": [C("ascii", "re2syntax", "word characters (≡ [0-9A-Za-z_])")],
    "word.b": [C("ascii", "re2syntax", "at ASCII word boundary")],
    "space.s": [C("ascii_novt", "re2syntax", "whitespace (≡ [\\t\\n\\f\\r ])")],
    "digit.d": [C("ascii", "re2syntax", "digits (≡ [0-9])")],
    "newline.dot": [C("lf", "re2syntax", "let . match \\n (default false)")],
    "newline.anchors_m": [C("lf", "re2syntax", "multi-line mode: ^ and $ match begin/end line in addition to begin/end text (default false)", explicit=False, note="line = \\n-terminated; not spelled out")],
    "newline.dollar_end": [C("end_only", "re2syntax", "at end of text (like \\z not \\Z)")],
    "astral": [C("unicode", "re2h", "When using UTF-8 encoding, case-insensitive matching will perform simple case folding", explicit=False)],
}
E["re2"] = {"name": "RE2 (C++)", "flags_map": {"u": "UTF-8 (default)", "i": "case_sensitive=false", "m": "(?m)", "s": "dot_nl"},
            "uts18_claim": None, "syntax": re2_common_syntax, "families": re2_fam}
go_syntax = dict(re2_common_syntax)
go_syntax["prop.gc_long"] = [S(True, "gosyntax", "Unicode character classes are those in unicode.Categories, unicode.CategoryAliases, and unicode.Scripts.")]
go_syntax["prop.gc_value_LC"] = [S(None, note="RE2 wiki says NOT SUPPORTED; Go's unicode.Categories/CategoryAliases decide")]
go_syntax["prop.gc_value_Cn"] = [S(None, note="RE2 wiki says NOT SUPPORTED; Go's unicode tables decide")]
go_fam = dict(re2_fam)
go_inherit = ("goregexp", "The syntax of the regular expressions accepted is the same general syntax used by Perl, Python, and other languages.")
for k in ("casefold.literal", "casefold.multichar", "casefold.class"):
    go_fam[k] = [C("unicode", *re2_simple, explicit=False, note="inherited from RE2 documentation; Go docs do not state the folding")]
go_fam["word.w"] = [C("ascii", "gosyntax", "\\w word characters (== [0-9A-Za-z_])")]
go_fam["word.b"] = [C("ascii", "gosyntax", "\\b at ASCII word boundary (\\w on one side and \\W, \\A, or \\z on the other)")]
go_fam["space.s"] = [C("ascii_novt", "gosyntax", "\\s whitespace (== [\\t\\n\\f\\r ])")]
go_fam["digit.d"] = [C("ascii", "gosyntax", "\\d digits (== [0-9])")]
go_fam["newline.dot"] = [C("lf", "gosyntax", "s let . match \\n (default false)")]
go_fam["newline.dollar_end"] = [C("end_only", "gosyntax", "$ at end of text (like \\z not \\Z) or line (flag m=true)")]
go_fam["props.gc"] = [C("unicode", "gosyntax", "Unicode character classes are those in unicode.Categories, unicode.CategoryAliases, and unicode.Scripts.")]
go_fam["props.script_bare"] = [C("sc", "gosyntax", "Unicode character classes are those in unicode.Categories, unicode.CategoryAliases, and unicode.Scripts.")]
go_fam["astral"] = [C("unicode", "goregexp", "All characters are UTF-8-encoded code points.")]
E["go"] = {"name": "Go regexp", "flags_map": {"u": "(always UTF-8)", "i": "(?i)", "m": "(?m)", "s": "(?s)"},
           "uts18_claim": None, "syntax": go_syntax, "families": go_fam}

# ------------------------------------------------------------------ Rust regex
rs = "rustlib"
E["rust"] = {
    "name": "Rust regex", "flags_map": {"u": "(default Unicode mode)", "i": "(?i)", "m": "(?m)", "s": "(?s)", "x": "(?x)", "crlf": "(?R)"},
    "uts18_claim": {"doc": rs, "url": DOCS[rs][0], "quote": "This crate almost fully implements \"Basic Unicode Support\" (Level 1) as specified by the [Unicode Technical Standard #18][UTS18]."},
    "syntax": {**{k: [S(True, "rustunicode", "In all cases, property name and value abbreviations are supported, and all names/values are matched loosely without regard for case, whitespace or underscores.")] for k in
                  ["prop.gc_short", "prop.gc_long", "prop.gc_eq", "prop.gc_eq_long", "prop.gc_value_LC", "prop.gc_value_Cn", "prop.sc_bare", "prop.sc_eq",
                   "prop.sc_eq_long", "prop.scx", "prop.scx_long", "prop.binary", "prop.binary_abbr"]},
               "prop.gc_oneletter": [S(True, "rustunicode", "For example, `\\p{Letter}` can be equivalently written as `\\pL`.")],
               "prop.java_is_gc": [S(False)], "prop.java_is_script": [S(False)], "prop.java_is_binary": [S(False)],
               "backref": [S(False, rs, "look-around and")], "possessive": [S(False)], "atomic": [S(False)],
               "esc.x_brace": [S(True)], "esc.u_brace": [S(True, rs, "\\u{7F}          any hex character code corresponding to a Unicode code point")],
               "esc.U8": [S(True, rs, "\\U0000007F      hex character code (exactly eight digits)")], "esc.u_surrogate_pair": [S(False)],
               "astral_literal": [S(True)],
               "setops.dashdash": [S(True, rs, "[0-9--4]      Direct subtraction (matching 0-9 except 4)")],
               "setops.ampamp": [S(True, rs, "[a-y&&xyz]    Intersection (matching x or y)")],
               "setops.tilde": [S(True, "rustunicode", "union, intersection (`&&`), difference (`--`) and symmetric difference (`~~`)")],
               "setops.nested": [S(True, "rustunicode", "The regex crate provides full support for nested character classes")],
               "setops.dotnet_sub": [S(False)]},
    "families": {
        "props.gc": [C("unicode", "rustunicode", "General_Category` \\* (including `Any`, `ASCII` and `Assigned`)")],
        "props.script": [C("unicode", "rustunicode", "`\\p{Greek}` selects the `Greek` script. Equivalent expressions follow:")],
        "props.script_bare": [C("sc", "rustunicode", "`\\p{Greek}` selects the `Greek` script.")],
        "props.scx": [C("unicode", "rustunicode", "Similarly for `General_Category` (or `gc` for short) and `Script_Extensions` (or `scx` for short).")],
        "props.binary": [C("unicode", "rustunicode", "A smattering of boolean properties, including all of those specified by")],
        "casefold.literal": [C("unicode", rs, "Case insensitive searching is Unicode-aware and uses simple case folding.")],
        "casefold.multichar": [C("unicode", rs, "Case insensitive searching is Unicode-aware and uses simple case folding.")],
        "casefold.class": [C("unicode", rs, "Case insensitive searching is Unicode-aware and uses simple case folding.")],
        "word.w": [C("unicode", rs, "\\w     word character (\\p{Alphabetic} + \\p{M} + \\d + \\p{Pc} + \\p{Join_Control})")],
        "word.b": [C("unicode", rs, "\\b              a Unicode word boundary (\\w on one side and \\W, \\A, or \\z on other)")],
        "space.s": [C("unicode", rs, "\\s     whitespace (\\p{White_Space})")],
        "digit.d": [C("unicode", rs, "\\d     digit (\\p{Nd})")],
        "newline.dot": [C("lf", "rustunicode", "only the `\\n` (`END OF LINE`) character is recognized as a line boundary by default."),
                        C("crlf", "rustunicode", "One can opt into `\\r\\n|\\r|\\n` being a line boundary via CRLF mode.", when=["crlf"])],
        "newline.anchors_m": [C("lf", rs, "`^` and `$` are **not** Unicode-aware in multi-line mode. Namely, they only recognize `\\n` (assuming CRLF mode is not enabled)"),
                              C("crlf", "rustunicode", "One can opt into `\\r\\n|\\r|\\n` being a line boundary via CRLF mode.", when=["crlf"])],
        "newline.dollar_end": [C("end_only", rs, "$               the end of a haystack (or end-of-line with multi-line mode)")],
        "astral": [C("unicode", rs, "When Unicode mode is enabled (the default), `.` will match an entire Unicode scalar value, even when it is encoded using multiple bytes.")],
        "setops": [C("unicode", "rustunicode", "The regex crate provides full support for nested character classes, along with union, intersection (`&&`), difference (`--`) and symmetric difference (`~~`) operations on arbitrary character classes.")],
    },
}

# ------------------------------------------------------------------ Python re
E["python_re"] = {
    "name": "CPython re", "flags_map": {"u": "(str patterns, default)", "i": "re.IGNORECASE", "m": "re.MULTILINE", "s": "re.DOTALL", "x": "re.VERBOSE", "ascii": "re.ASCII"},
    "uts18_claim": None,
    "syntax": {**{k: [S(False, note="re has no \\p{...} support")] for k in ALLPROP},
               "backref": [S(True)], "possessive": [S(True, "pyre", "These are known as possessive quantifiers.")],
               "atomic": [S(True, "pyre", "known as an atomic group")], "esc.x_brace": [S(False)], "esc.u_brace": [S(False)],
               "esc.U8": [S(True)], "esc.u_surrogate_pair": [S(False)], "astral_literal": [S(True)],
               **{k: [S(False)] for k in ["setops.dashdash", "setops.ampamp", "setops.tilde", "setops.nested", "setops.dotnet_sub"]}},
    "families": {
        "casefold.literal": [C(None, "pyre", "Full Unicode matching (such as Ü matching ü) also works unless the ASCII flag is used to disable non-ASCII matches.")],
        "casefold.class": [C("python_re", "pyre", "Note that when the Unicode patterns [a-z] or [A-Z] are used in combination with the IGNORECASE flag, they will match the 52 ASCII letters and 4 additional non-ASCII letters")],
        "word.w": [C("python", "pyre", "this includes all Unicode alphanumeric characters (as defined by str.isalnum()), as well as the underscore (_).")],
        "word.b": [C("python", "pyre", "Note that formally, \\b is defined as the boundary between a \\w and a \\W character (or vice versa), or between \\w and the beginning or end of the string.")],
        "space.s": [C("python", "pyre", "Matches Unicode whitespace characters (as defined by str.isspace()).")],
        "digit.d": [C("unicode", "pyre", "Matches any Unicode decimal digit (that is, any character in Unicode character category [Nd]).")],
        "newline.dot": [C("lf", "pyre", "In the default mode, this matches any character except a newline.")],
        "newline.anchors_m": [C("lf", "pyre", "Matches the start of the string, and in MULTILINE mode also matches immediately after each newline.")],
        "newline.dollar_end": [C("final_lf", "pyre", "Matches the end of the string or just before the newline at the end of the string")],
        "backtrack.possessive": [C("unicode", "pyre", "These are known as possessive quantifiers.")],
        "backtrack.atomic": [C("unicode", "pyre", "known as an atomic group")],
        "astral": [C("unicode", "pyre", "Both patterns and strings to be searched can be Unicode strings (str) as well as 8-bit strings (bytes).", explicit=False)],
    },
}

# ------------------------------------------------------------------ Python regex
pg = "pyregex"
E["python_regex"] = {
    "name": "Python regex (mrab)", "flags_map": {"u": "regex.UNICODE", "i": "IGNORECASE", "m": "MULTILINE", "s": "DOTALL", "x": "VERBOSE",
                                                  "fullcase": "FULLCASE", "v1": "VERSION1", "uword": "WORD", "ascii": "ASCII"},
    "uts18_claim": None,
    "unicode_version_claim": {"doc": pg, "url": DOCS[pg][0], "quote": "This module supports Unicode 18.0.0."},
    "syntax": {**{k: [S(None)] for k in ALLPROP},
               "prop.gc_short": [S(True)], "prop.sc_bare": [S(True)], "prop.binary": [S(True)],
               "backref": [S(True)], "possessive": [S(True, pg, "Possessive quantifiers")], "atomic": [S(True, pg, "Atomic grouping ``(?>...)``")],
               "esc.x_brace": [S(None)], "esc.u_brace": [S(False)], "esc.U8": [S(True)], "esc.u_surrogate_pair": [S(False)], "astral_literal": [S(True)],
               "setops.dashdash": [S(False), S(True, pg, "``--`` (double dash) for difference (\"x--y\" means \"x but not y\")", when=["v1"])],
               "setops.ampamp": [S(False), S(True, pg, "``&&`` for intersection (\"x&&y\" means \"x and y\")", when=["v1"])],
               "setops.tilde": [S(False), S(True, pg, "``~~`` (double tilde) for symmetric difference (\"x~~y\" means \"x or y, but not both\")", when=["v1"])],
               "setops.nested": [S(False), S(True, pg, "Version 1 behaviour: nested sets and set operations are supported.", when=["v1"])],
               "setops.dotnet_sub": [S(False)]},
    "families": {
        "props.gc": [C("unicode", pg, "This module supports Unicode 18.0.0.", explicit=False)],
        "casefold.literal": [C("unicode", pg, "Case-insensitive matches in Unicode use simple case-folding by default."),
                             C("full", pg, "Use of full case-folding can be turned on using the ``FULLCASE`` flag.", when=["fullcase"]),
                             C("full", pg, "In version 1 behaviour, the regex module uses full case-folding when performing case-insensitive matches in Unicode.", when=["v1"])],
        "casefold.multichar": [C("unicode", pg, "Case-insensitive matches in Unicode use simple case-folding by default."),
                               C("full", pg, "Use of full case-folding can be turned on using the ``FULLCASE`` flag.", when=["fullcase"])],
        "casefold.class": [C("unicode", pg, "Case-insensitive matches in Unicode use simple case-folding by default.")],
        "casefold.backref": [C("unicode", pg, "Case-insensitive matches in Unicode use simple case-folding by default.")],
        "newline.dot": [C("lf", pg, "Normally the only line separator is ``\\n`` (``\\x0A``)"),
                        C("unicode", pg, "but if the ``WORD`` flag is turned on then the line separators are ``\\x0D\\x0A``, ``\\x0A``, ``\\x0B``, ``\\x0C`` and ``\\x0D``, plus ``\\x85``, ``\\u2028`` and ``\\u2029`` when working with Unicode.", when=["uword"])],
        "newline.anchors_m": [C("lf", pg, "Normally the only line separator is ``\\n`` (``\\x0A``)"),
                              C("unicode", pg, "It also affects the line anchors ``^`` and ``$`` (in multiline mode).", when=["uword"])],
        "backtrack.possessive": [C("unicode", pg, "Possessive quantifiers")],
        "backtrack.atomic": [C("unicode", pg, "Atomic grouping ``(?>...)``")],
        "setops": [C("unicode", pg, "Version 1 behaviour: nested sets and set operations are supported.", when=["v1"])],
    },
}

# ------------------------------------------------------------------ JavaScript (V8 irregexp)
js = "ecma262"
canon = (js, "If HasEitherUnicodeFlag(regexpRecord) is true and regexpRecord.[[IgnoreCase]] is true, thenIf the file CaseFolding.txt of the Unicode Character Database provides a simple or common case folding mapping for char, return the result of applying that mapping to char.")
jsprop = (js, "Implementations must support the Unicode property names and aliases listed in Table 65, Table 66, and Table 67. To ensure interoperability, implementations must not support any other property names or aliases.")
E["js_v8"] = {
    "name": "JavaScript (V8 irregexp)", "flags_map": {"u": "u", "v": "v (UnicodeSets; used instead of u)", "i": "i", "m": "m", "s": "s"},
    "uts18_claim": None,
    "syntax": {"prop.gc_short": [S(True, *jsprop)], "prop.gc_long": [S(True, *jsprop)], "prop.gc_eq": [S(True, *jsprop)],
               "prop.gc_eq_long": [S(True, *jsprop)], "prop.gc_value_LC": [S(True, *jsprop)], "prop.gc_value_Cn": [S(True, *jsprop)],
               "prop.gc_oneletter": [S(False, *jsprop)], "prop.sc_bare": [S(False, *jsprop)], "prop.sc_eq": [S(True, *jsprop)],
               "prop.sc_eq_long": [S(True, *jsprop)], "prop.scx": [S(True, js, "For example, Script_Extensions (property name) and scx (property alias) are valid, but script_extensions or Scx aren't.")],
               "prop.scx_long": [S(True, js, "Script_Extensions (property name) and scx (property alias) are valid")],
               "prop.binary": [S(True, *jsprop)], "prop.binary_abbr": [S(True, *jsprop)],
               "prop.java_is_gc": [S(False, *jsprop)], "prop.java_is_script": [S(False, *jsprop)], "prop.java_is_binary": [S(False, *jsprop)],
               "backref": [S(True)], "possessive": [S(False)], "atomic": [S(False)], "esc.x_brace": [S(False)],
               "esc.u_brace": [S(True)], "esc.U8": [S(False)], "esc.u_surrogate_pair": [S(True)], "astral_literal": [S(True)],
               "setops.dashdash": [S(False), S(True, js, "ClassSubtraction ::  ClassSetOperand -- ClassSetOperand", when=["v"])],
               "setops.ampamp": [S(False), S(True, js, "ClassIntersection ::  ClassSetOperand && [lookahead ≠ &] ClassSetOperand", when=["v"])],
               "setops.nested": [S(False), S(True, js, "NestedClass ::  [ [lookahead ≠ ^] ClassContents[+UnicodeMode, +UnicodeSetsMode] ]", when=["v"])],
               "setops.tilde": [S(False)], "setops.dotnet_sub": [S(False)]},
    "families": {
        "props.gc": [C("unicode", *jsprop)], "props.script": [C("unicode", *jsprop)], "props.scx": [C("unicode", *jsprop)],
        "props.binary": [C("unicode", *jsprop)],
        "casefold.literal": [C(None, note="non-u /i uses toUppercase-based Canonicalize"), C("unicode", *canon, when=["u"]), C("unicode", *canon, when=["v"])],
        "casefold.multichar": [C("unicode", *canon, when=["u"])], "casefold.class": [C("unicode", *canon, when=["u"])],
        "casefold.backref": [C("unicode", *canon, when=["u"])],
        "casefold.property": [C("scf_closure", js, "Let extraWordChars be the CharSet containing all characters c such that c is not in basicWordChars but Canonicalize(regexpRecord, c) is in basicWordChars.", explicit=False,
                                note="CharacterSetMatcher compares Canonicalize(ch) with Canonicalize of set members -> closure under scf")],
        "word.w": [C("ascii", js, "Let basicWordChars be the CharSet containing every character in the ASCII word characters."),
                   C("js_iu", js, "Let extraWordChars be the CharSet containing all characters c such that c is not in basicWordChars but Canonicalize(regexpRecord, c) is in basicWordChars.", when=["i", "u"])],
        "word.b": [C("ascii", js, "Returns a CharSet containing the characters considered “word characters” for the purposes of \\b, \\B, \\w, and \\W.")],
        "space.s": [C("js", js, "Return the CharSet containing all characters corresponding to a code point on the right-hand side of the WhiteSpace or LineTerminator productions.")],
        "digit.d": [C("ascii", js, "Return the ten-element CharSet containing the characters 0, 1, 2, 3, 4, 5, 6, 7, 8, and 9.")],
        "newline.dot": [C("js", js, "If regexpRecord.[[DotAll]] is not true, thenRemove from charSet all characters corresponding to a code point on the right-hand side of the LineTerminator production.")],
        "newline.anchors_m": [C("js", js, "If e = inputLength, or if regexpRecord.[[Multiline]] is true and the character input[e] is matched by LineTerminator, thenReturn continue(matchState).")],
        "newline.dollar_end": [C("end_only", js, "If e = inputLength, or if regexpRecord.[[Multiline]] is true and the character input[e] is matched by LineTerminator, thenReturn continue(matchState).")],
        "astral": [C(None, note="non-u mode is UTF-16 code units"), C("unicode", canon[0], "If HasEitherUnicodeFlag(regexpRecord) is true", when=["u"], explicit=False)],
        "setops": [C("unicode", js, "ClassSubtraction ::  ClassSetOperand -- ClassSetOperand", when=["v"])],
    },
}

# ------------------------------------------------------------------ Java
jv = "java"
lvl1 = (jv, "This class is in conformance with Level 1 of Unicode Technical Standard #18: Unicode Regular Expressions, plus RL2.1 Canonical Equivalents and RL2.2 Extended Grapheme Clusters.")
E["java"] = {
    "name": "java.util.regex", "flags_map": {"u": "UNICODE_CASE", "ucc": "UNICODE_CHARACTER_CLASS", "i": "CASE_INSENSITIVE", "m": "MULTILINE",
                                              "s": "DOTALL", "x": "COMMENTS", "unixlines": "UNIX_LINES"},
    "uts18_claim": {"doc": jv, "url": DOCS[jv][0], "quote": lvl1[1]},
    "syntax": {"prop.gc_short": [S(True, jv, "Both \\p{L} and \\p{IsL} denote the category of Unicode letters.")],
               "prop.java_is_gc": [S(True, jv, "Both \\p{L} and \\p{IsL} denote the category of Unicode letters.")],
               "prop.gc_eq": [S(True, jv, "categories can also be specified by using the keyword general_category (or its short form gc) as in general_category=Lu or gc=Lu.")],
               "prop.gc_eq_long": [S(None, note="only general_category=<short value> is documented")], "prop.gc_long": [S(None)],
               "prop.gc_oneletter": [S(None)], "prop.gc_value_LC": [S(None)], "prop.gc_value_Cn": [S(True, jv, "The category names are those defined in the Standard, both normative and informative.")],
               "prop.sc_bare": [S(False, jv, "Scripts are specified either with the prefix Is, as in IsHiragana, or by using the script keyword (or its short form sc) as in script=Hiragana or sc=Hiragana.")],
               "prop.sc_eq": [S(True, jv, "or by using the script keyword (or its short form sc) as in script=Hiragana or sc=Hiragana.")],
               "prop.sc_eq_long": [S(None)], "prop.java_is_script": [S(True, jv, "Scripts are specified either with the prefix Is, as in IsHiragana")],
               "prop.scx": [S(False)], "prop.scx_long": [S(False)],
               "prop.binary": [S(False, jv, "Binary properties are specified with the prefix Is, as in IsAlphabetic.")],
               "prop.binary_abbr": [S(False)], "prop.java_is_binary": [S(True, jv, "Binary properties are specified with the prefix Is, as in IsAlphabetic.")],
               "backref": [S(True)], "possessive": [S(True)], "atomic": [S(True)],
               "esc.x_brace": [S(True, jv, "can be specified as \\x{2011F}, instead of two consecutive Unicode escape sequences of the surrogate pair \\uD840\\uDD1F.")],
               "esc.u_surrogate_pair": [S(True, jv, "two consecutive Unicode escape sequences of the surrogate pair")],
               "esc.u_brace": [S(False)], "esc.U8": [S(False)], "astral_literal": [S(True)],
               "setops.ampamp": [S(True, jv, "[a-z&&[def]]")], "setops.nested": [S(True, jv, "[a-z&&[def]]")],
               "setops.dashdash": [S(False)], "setops.tilde": [S(False)], "setops.dotnet_sub": [S(False)]},
    "families": {
        "props.gc": [C("unicode", jv, "The supported categories are those of The Unicode Standard in the version specified by the Character class.")],
        "props.script": [C("unicode", jv, "The script names supported by Pattern are the valid script names accepted and defined by UnicodeScript.forName.")],
        "props.binary": [C("unicode", jv, "Binary properties are specified with the prefix Is, as in IsAlphabetic.")],
        "casefold.literal": [C("ascii", jv, "By default, case-insensitive matching assumes that only characters in the US-ASCII charset are being matched."),
                             C("unicode", jv, "When this flag is specified then case-insensitive matching, when enabled by the CASE_INSENSITIVE flag, is done in a manner consistent with the Unicode Standard.", when=["u"]),
                             C("unicode", jv, "The flag implies UNICODE_CASE, that is, it enables Unicode-aware case folding.", when=["ucc"])],
        "casefold.multichar": [C("ascii", jv, "By default, case-insensitive matching assumes that only characters in the US-ASCII charset are being matched."),
                               C("unicode", *lvl1, when=["u"])],
        "casefold.class": [C("ascii", jv, "By default, case-insensitive matching assumes that only characters in the US-ASCII charset are being matched."),
                           C("unicode", *lvl1, when=["u"])],
        "casefold.backref": [C("unicode", *lvl1, when=["u"])],
        "word.w": [C("ascii", jv, "A word character: [a-zA-Z_0-9] if UNICODE_CHARACTER_CLASS is not set."),
                   C("unicode", jv, "are in conformance with the recommendation of Annex C: Compatibility Properties of Unicode Technical Standard #18: Unicode Regular Expressions, when UNICODE_CHARACTER_CLASS flag is specified.", when=["ucc"])],
        "word.b": [C("ascii", jv, "or between a word (\\w) and a non-word character (\\W), in either order."),
                   C("unicode", jv, "or between a word (\\w) and a non-word character (\\W), in either order.", when=["ucc"])],
        "space.s": [C("ascii", jv, "A whitespace character: [ \\t\\n\\x0B\\f\\r] if UNICODE_CHARACTER_CLASS is not set."),
                    C("unicode", jv, "A whitespace character: \\p{IsWhite_Space}", when=["ucc"])],
        "digit.d": [C("ascii", jv, "A digit: [0-9] if UNICODE_CHARACTER_CLASS is not set."),
                    C("unicode", jv, "A digit: \\p{IsDigit}", when=["ucc"])],
        "newline.dot": [C("java", jv, "The regular expression . matches any character except a line terminator unless the DOTALL flag is specified."),
                        C("lf", jv, "If UNIX_LINES mode is activated, then the only line terminators recognized are newline characters.", when=["unixlines"])],
        "newline.anchors_m": [C("java", jv, "If MULTILINE mode is activated then ^ matches at the beginning of input and after any line terminator except at the end of input. When in MULTILINE mode $ matches just before a line terminator or the end of the input sequence."),
                              C("lf", jv, "If UNIX_LINES mode is activated, then the only line terminators recognized are newline characters.", when=["unixlines"])],
        "newline.dollar_end": [C("final_java", jv, "The regular expression $ matches at the end of the entire input sequence, but also matches just before the last line terminator if this is not followed by any other input character."),
                               C("final_lf", jv, "If UNIX_LINES mode is activated, then the only line terminators recognized are newline characters.", when=["unixlines"])],
        "backtrack.possessive": [C("unicode")], "backtrack.atomic": [C("unicode")],
        "astral": [C("unicode", *lvl1)],
        "setops": [C("unicode", jv, "[a-z&&[def]]", explicit=False)],
    },
    "notes": ["Java claims UTS#18 Level 1 (which includes RL1.6) but its documented line-terminator list omits VT and FF; "
              "the driver judges '.'/^/$ against the documented list (model 'java') and reports the Level-1 gap as DIALECT_DIFF with doc_conflict."],
}

# ------------------------------------------------------------------ .NET
E["dotnet"] = {
    "name": ".NET System.Text.RegularExpressions", "flags_map": {"u": "(no-op; UTF-16)", "i": "IgnoreCase", "m": "Multiline", "s": "Singleline",
                                                                "x": "IgnorePatternWhitespace", "culture_invariant": "CultureInvariant",
                                                                "ecma": "ECMAScript", "anynewline": "AnyNewLine (.NET 11+)", "nonbacktracking": "NonBacktracking"},
    "uts18_claim": None,
    "syntax": {**{k: [S(False)] for k in ALLPROP},
               "prop.gc_short": [S(True, "dnclasses", "A general Unicode category or named block.")],
               "prop.gc_value_Cn": [S(True, "dnclasses", "|`Cs`|Other, Surrogate|")],
               "prop.java_is_script": [S(False, "dnclasses", "|`\\p{IsGreek}+`|Match one or more Greek characters.|", note="IsGreek is a BLOCK in .NET, not the script")],
               "backref": [S(True)], "possessive": [S(False)], "atomic": [S(True, "dngrouping", "The following grouping construct represents an atomic group")],
               "esc.x_brace": [S(False)], "esc.u_brace": [S(False)], "esc.U8": [S(False)], "esc.u_surrogate_pair": [S(True)],
               "astral_literal": [S(False, note="patterns are UTF-16; an astral literal is two chars and a class range over it is a range of surrogates")],
               "setops.dotnet_sub": [S(True, "dnclasses", ".NET supports character class subtraction expressions")],
               "setops.dashdash": [S(False)], "setops.ampamp": [S(False)], "setops.tilde": [S(False)], "setops.nested": [S(False)]},
    "families": {
        "props.gc": [C("unicode", "dnclasses", "A character in the input string must be a member of a particular Unicode category")],
        "casefold.literal": [C(None, "dnoptions", "By default, the casing conventions of the current culture are used.")],
        "casefold.class": [C(None, "dnoptions", "By default, the casing conventions of the current culture are used.")],
        "word.w": [C("dotnet", "dnclasses", "`\\w` matches any word character. A word character is a member of any of the Unicode categories listed in the following table.")],
        "word.b": [C("dotnet", "dnanchors", "The `\\b` anchor specifies that the match must occur on a boundary between a word character (the `\\w` language element) and a non-word character (the `\\W` language element).")],
        "space.s": [C("dotnet", "dnclasses", "It's equivalent to the `[^\\f\\n\\r\\t\\v\\x85\\p{Z}]` regular expression pattern, or the opposite of the regular expression pattern that is equivalent to `\\s`")],
        "digit.d": [C("unicode", "dnclasses", "`\\d` matches any decimal digit. It's equivalent to the `\\p{Nd}` regular expression pattern")],
        "newline.dot": [C("lf", "dnoptions", "Matches any character except `\\n`"),
                        C("dotnet_anynl", "dnoptions", "Matches any character except `\\r`, `\\n`, `\\u0085`, `\\u2028`, `\\u2029`", when=["anynewline"])],
        "newline.anchors_m": [C("lf", "dnoptions", "In neither case does `$` recognize the carriage return/line feed character combination (`\\r\\n`)."),
                              C("dotnet_anynl", "dnoptions", "Matches before `\\r\\n`, `\\r`, `\\n`, `\\u0085`, `\\u2028`, `\\u2029`", when=["anynewline"])],
        "newline.dollar_end": [C("final_lf", "dnoptions", "Matches before `\\n` at end of string"),
                               C("final_dotnet_anynl", "dnoptions", "Matches before any newline sequence at end of string", when=["anynewline"])],
        "backtrack.atomic": [C("unicode", "dngrouping", "The regular expression engine will match as many characters in the input string as it can. When no further match is possible, it will not backtrack to attempt alternate pattern matches.")],
        "astral": [C(None, note="UTF-16 code-unit engine; no Unicode mode")],
        "setops": [C("unicode", "dnclasses", ".NET supports character class subtraction expressions")],
    },
}

# ------------------------------------------------------------------ ICU
ic = "icu"
icul1 = (ic, "ICU Regular Expressions conform to version 19 of the [Unicode Technical Standard \\#18](http://www.unicode.org/reports/tr18/), Unicode Regular Expressions, level 1")
E["icu"] = {
    "name": "ICU regex", "flags_map": {"u": "(UTF-16 / UChar32, always Unicode)", "i": "UREGEX_CASE_INSENSITIVE", "m": "UREGEX_MULTILINE",
                                       "s": "UREGEX_DOTALL", "x": "UREGEX_COMMENTS", "uword": "UREGEX_UWORD", "unixlines": "UREGEX_UNIX_LINES"},
    "uts18_claim": {"doc": ic, "url": DOCS[ic][0], "quote": icul1[1]},
    "syntax": {**{k: [S(None)] for k in ALLPROP},
               "prop.gc_short": [S(True)], "prop.gc_long": [S(True, ic, "[\\p{Letter}&&\\p{script=cyrillic}]")],
               "prop.sc_eq_long": [S(True, ic, "[\\p{Letter}&&\\p{script=cyrillic}]")], "prop.binary": [S(True, ic, "\\p{Alphabetic}")],
               "prop.java_is_gc": [S(None)], "backref": [S(True)], "possessive": [S(True, ic, "Possessive Match")],
               "atomic": [S(True, ic, "Atomic-match parentheses.")], "esc.x_brace": [S(True)], "esc.U8": [S(None)], "esc.u_brace": [S(False)],
               "esc.u_surrogate_pair": [S(None)], "astral_literal": [S(True)],
               "setops.ampamp": [S(True, ic, "Logical AND or intersection. Match the set of all Cyrillic letters.")],
               "setops.dashdash": [S(True, ic, "Subtraction. Match all non-Latin letters.")],
               "setops.nested": [S(True, ic, "Implicit Logical OR or Union of Sets.")], "setops.tilde": [S(None)], "setops.dotnet_sub": [S(False)]},
    "families": {
        "props.gc": [C("unicode", *icul1)], "props.script": [C("unicode", *icul1)], "props.binary": [C("unicode", *icul1)],
        "props.scx": [C("unicode", *icul1)],
        "casefold.literal": [C("icu", ic, "Anything from a regular expression pattern that looks like a literal string (even of one character) will be matched against the text using full case folding.")],
        "casefold.multichar": [C("icu", ic, "pattern \"fussball\" will match \"fußball\" or \"fussball\".")],
        "casefold.class": [C("icu", ic, "Matching of \\[set expressions\\] uses simple matching. A \\[set\\] will match exactly one code point from the text.")],
        "word.w": [C("unicode", ic, "Word characters are \\[\\p{Alphabetic}\\p{Mark}\\p{Decimal_Number}\\p{Connector_Punctuation}\\u200c\\u200d\\].")],
        "word.b": [C("icu", ic, "Boundaries occur at the transitions between word (\\w) and non-word (\\W) characters, with combining marks ignored."),
                   C(None, ic, "If set, word boundaries are found according to the definitions of word found in Unicode UAX 29, Text Boundaries.", when=["uword"])],
        "space.s": [C("icu", ic, "White space is defined as \\[\\t\\n\\f\\r\\p{Z}\\].")],
        "digit.d": [C("unicode", ic, "Match any character with the Unicode General Category of Nd (Number, Decimal Digit.)")],
        "newline.dot": [C("icu", ic, "Note that a carriage-return / line-feed pair in text behave as a single line terminator, and will match a single \".\" in a RE pattern. Line terminators are \\u000a, \\u000b, \\u000c, \\u000d, \\u0085, \\u2028, \\u2029 and the sequence \\u000d \\u000a."),
                        C("lf", explicit=False, when=["unixlines"], note="integration glue: UREGEX_UNIX_LINES (uregex.h, not in cached doc) makes only \\n a line terminator")],
        "newline.anchors_m": [C("icu", ic, "Line terminating characters are \\u000a, \\u000b, \\u000c, \\u000d, \\u0085, \\u2028, \\u2029 and the sequence \\u000d \\u000a."),
                              C("lf", explicit=False, when=["unixlines"], note="integration glue: UREGEX_UNIX_LINES (uregex.h, not in cached doc) makes only \\n a line terminator")],
        "newline.dollar_end": [C("final_icu", ic, "Match if the current position is at the end of input, but before the final line terminator, if one exists.", explicit=False, note="quote is for \\Z; $ without MULTILINE assumed equivalent")],
        "backtrack.possessive": [C("unicode", ic, "Possessive Match")], "backtrack.atomic": [C("unicode", ic, "Atomic-match parentheses.")],
        "astral": [C("unicode", *icul1)],
        "setops": [C("unicode", ic, "Subtraction. Match all non-Latin letters.")],
    },
}

# ------------------------------------------------------------------ Oniguruma
og = "onigre"
E["oniguruma"] = {
    "name": "Oniguruma", "flags_map": {"u": "ONIG_ENCODING_UTF8", "i": "ONIG_OPTION_IGNORECASE", "s": "ONIG_OPTION_MULTILINE ('.' matches newline)",
                                       "m": "(Ruby syntax: ^/$ are always line anchors)", "x": "ONIG_OPTION_EXTEND"},
    "uts18_claim": None,
    "unicode_version_claim": {"doc": "onigprops", "url": DOCS["onigprops"][0], "quote": "Unicode Properties (Unicode Version: 16.0.0, Emoji: 16.0)"},
    "syntax": {**{k: [S(None)] for k in ALLPROP},
               "prop.gc_short": [S(True, "onigprops", "Uppercase_Letter")], "prop.gc_long": [S(True, "onigprops", "Uppercase_Letter")],
               "prop.gc_oneletter": [S(True, og, "\\pX (X = C, L, M, N, P, S, Z)")], "prop.sc_bare": [S(True, "onigprops", "Anatolian_Hieroglyphs")],
               "prop.binary": [S(True, "onigprops", "Alphabetic")], "backref": [S(True)], "possessive": [S(True, og, "possessive (greedy and does not backtrack once match)")],
               "atomic": [S(True, og, "(?>subexp) atomic group")], "esc.x_brace": [S(True, og, "\\x{7HHHHHHH} (1-8 digits) hexadecimal char (code point value)")],
               "esc.u_brace": [S(False)], "esc.U8": [S(False)], "esc.u_surrogate_pair": [S(False)], "astral_literal": [S(True)],
               "setops.ampamp": [S(True, og, "..&&..  intersection (low precedence, only higher than ^)")],
               "setops.nested": [S(True, og, "ex. [a-w&&[^c-g]z] ==> ([a-w] AND ([^c-g] OR z)) ==> [abh-w]")],
               "setops.dashdash": [S(False)], "setops.tilde": [S(False)], "setops.dotnet_sub": [S(False)]},
    "families": {
        "props.gc": [C("unicode", "onigprops", "Unicode Properties (Unicode Version: 16.0.0, Emoji: 16.0)", explicit=False)],
        "casefold.literal": [C(None, "onigapi", "ONIG_OPTION_IGNORECASE ambiguity match on")],
        "word.w": [C("onig", og, "General_Category -- (Letter|Mark|Number|Connector_Punctuation)")],
        "word.b": [C("onig", og, "General_Category -- (Letter|Mark|Number|Connector_Punctuation)", explicit=False)],
        "space.s": [C("onig", og, "U+0009, U+000A, U+000B, U+000C, U+000D, U+0085(NEL), General_Category -- Line_Separator -- Paragraph_Separator -- Space_Separator")],
        "digit.d": [C("unicode", og, "Unicode: General_Category -- Decimal_Number")],
        "newline.dot": [C("lf", og, ". any character (except newline)")],
        "newline.anchors_m": [C("lf", og, "^ beginning of the line", explicit=False)],
        "backtrack.possessive": [C("unicode", og, "ex. /a*+/ === /(?>a*)/")], "backtrack.atomic": [C("unicode", og, "(?>subexp) atomic group")],
        "astral": [C("unicode", explicit=False)],
        "setops": [C("unicode", og, "..&&..  intersection (low precedence, only higher than ^)")],
    },
}


def main():
    n = 0
    for eng, d in E.items():
        for coll in ("syntax", "families"):
            for k, entries in d[coll].items():
                for e in entries:
                    if e.get("quote"):
                        verify(e["doc"], e["quote"])
                        n += 1
        for k in ("uts18_claim", "unicode_version_claim"):
            if d.get(k):
                verify(d[k]["doc"], d[k]["quote"])
                n += 1
    if MISSING:
        raise SystemExit("\n".join(MISSING))
    out = {"_doc": __doc__, "docs": {k: {"url": v[0], "cached": "claims/docs/" + v[1]} for k, v in DOCS.items()},
           "family_key_aliases": {"astral.dot": "astral", "astral.class": "astral", "astral.offsets": "astral",
                                  "astral.quant": "astral", "astral.escape": "astral", "astral.casefold": "casefold.literal"},
           "engines": E}
    json.dump(out, open(os.path.join(HERE, "claims.json"), "w"), indent=1, ensure_ascii=False)
    print(f"claims.json: {len(E)} engines, {n} quotes verified against cached docs")


if __name__ == "__main__":
    main()
