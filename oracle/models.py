"""Semantic models: each function maps (ucd, code point) -> bool for a class, or describes a line model.

'unicode' is the UTS#18 / UCD-derived expectation.  The other models are the documented behaviours of
particular engines (cited in claims/claims.json); they let the driver judge an engine against ITS OWN claim."""

# ---------------------------------------------------------------- word characters
H_SPACE = {0x09, 0x20, 0xA0, 0x1680, 0x180E, *range(0x2000, 0x200B), 0x202F, 0x205F, 0x3000}  # PCRE2 \h
V_SPACE = {0x0A, 0x0B, 0x0C, 0x0D, 0x85, 0x2028, 0x2029}  # PCRE2 \v


def _ascii_word(c):
    return c == 0x5F or 0x30 <= c <= 0x39 or 0x41 <= c <= 0x5A or 0x61 <= c <= 0x7A


def w_unicode(u, c):  # UTS#18 Annex C: \p{alpha}\p{gc=Mark}\p{digit}\p{gc=Connector_Punctuation}\p{Join_Control}
    g = u.gcat(c)
    return c in u.prop("Alphabetic") or g[0] == "M" or g == "Nd" or g == "Pc" or c in u.prop("Join_Control")


def w_rl14(u, c):  # UTS#18 RL1.4 literal text: Alphabetic + Nd + Join_Control (no Pc, no marks: marks attach)
    return c in u.prop("Alphabetic") or u.gcat(c) == "Nd" or c in u.prop("Join_Control")


def w_pcre2_ucp(u, c):  # pcre2pattern: \w = \p{L} \p{N} \p{Mn} \p{Pc}
    g = u.gcat(c)
    return g[0] in "LN" or g in ("Mn", "Pc")


def w_dotnet(u, c):  # .NET docs table: Ll Lu Lt Lo Lm Mn Nd Pc
    return u.gcat(c) in ("Ll", "Lu", "Lt", "Lo", "Lm", "Mn", "Nd", "Pc")


def w_onig(u, c):  # Oniguruma doc/RE: Letter|Mark|Number|Connector_Punctuation
    g = u.gcat(c)
    return g[0] in "LMN" or g == "Pc"


def w_python(u, c):  # str.isalnum() or '_' ; isalnum = isalpha (gc L*) or numeric-type present
    return c == 0x5F or u.gcat(c)[0] == "L" or c in u.numeric


def w_ascii(u, c):
    return _ascii_word(c)


def w_js_iu(u, c):  # ECMA-262 WordCharacters with /iu: ASCII word chars + chars whose Canonicalize is one
    return _ascii_word(c) or _ascii_word(u.scf(c))


WORD_MODELS = {"unicode": w_unicode, "ascii": w_ascii, "pcre2_ucp": w_pcre2_ucp, "dotnet": w_dotnet,
               "onig": w_onig, "python": w_python}

# ---------------------------------------------------------------- whitespace


def s_unicode(u, c):
    return c in u.prop("White_Space")


def s_ascii(u, c):
    return c in (0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x20)


def s_ascii_novt(u, c):  # RE2/Go: [\t\n\f\r ]
    return c in (0x09, 0x0A, 0x0C, 0x0D, 0x20)


def s_js(u, c):  # WhiteSpace: TAB VT FF ZWNBSP USP(Zs) ; LineTerminator: LF CR LS PS
    return c in (0x09, 0x0B, 0x0C, 0xFEFF, 0x0A, 0x0D, 0x2028, 0x2029) or u.gcat(c) == "Zs"


def s_pcre2_ucp(u, c):  # \p{Z} or \h or \v
    return u.gcat(c)[0] == "Z" or c in H_SPACE or c in V_SPACE


def s_dotnet(u, c):  # [\f\n\r\t\v\x85\p{Z}]  (Oniguruma documents the same set)
    return c in (0x0C, 0x0A, 0x0D, 0x09, 0x0B, 0x85) or u.gcat(c)[0] == "Z"


def s_icu(u, c):  # [\t\n\f\r\p{Z}]
    return c in (0x09, 0x0A, 0x0C, 0x0D) or u.gcat(c)[0] == "Z"


def s_python(u, c):  # str.isspace(): bidi WS/B/S or gc Zs
    return u.bidi.get(c) in ("WS", "B", "S") or u.gcat(c) == "Zs"


SPACE_MODELS = {"unicode": s_unicode, "ascii": s_ascii, "ascii_novt": s_ascii_novt, "js": s_js,
                "pcre2_ucp": s_pcre2_ucp, "dotnet": s_dotnet, "onig": s_dotnet, "icu": s_icu,
                "python": s_python}

# ---------------------------------------------------------------- digits


def d_unicode(u, c):
    return u.gcat(c) == "Nd"


def d_ascii(u, c):
    return 0x30 <= c <= 0x39


DIGIT_MODELS = {"unicode": d_unicode, "ascii": d_ascii}

# ---------------------------------------------------------------- line terminators
# name -> (terminator set, CRLF is one unit, '.' under DOTALL consumes CRLF as one char)
LF, VT, FF, CR, NEL, LS, PS = 0x0A, 0x0B, 0x0C, 0x0D, 0x85, 0x2028, 0x2029
LINE_MODELS = {
    "unicode": ({LF, VT, FF, CR, NEL, LS, PS}, True, False),   # UTS#18 RL1.6 (v25 newline sequence list)
    "lf": ({LF}, False, False),
    "crlf": ({LF, CR}, True, False),                             # Rust CRLF mode (R flag)
    "js": ({LF, CR, LS, PS}, False, False),                      # ECMA-262 LineTerminator
    "java": ({LF, CR, NEL, LS, PS}, True, False),                # java.util.regex.Pattern "Line terminators"
    "dotnet_anynl": ({LF, CR, NEL, LS, PS}, True, False),        # .NET 11 RegexOptions.AnyNewLine table
    "icu": ({LF, VT, FF, CR, NEL, LS, PS}, True, True),          # ICU user guide (DOTALL: CRLF matches one '.')
}
