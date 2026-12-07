# pcre2: PCRE2 10.47 (8-bit, JIT off), Unicode 16.0.0

| impl | Unicode judged | ran | PASS | CLAIM_VIOLATION | COMPILE_REJECT | DIALECT_DIFF | KNOWN-ELSEWHERE | UNJUDGED | SKIP | crash/timeout/error |
|---|---|---|---|---|---|---|---|---|---|---|
| pcre2-10.47-utf | 16.0.0 | 8381 | 7086 | 0 | 0 | 397 | 898 | 0 | 1562 | 0 |
| pcre2-10.47-ucp | 16.0.0 | 8381 | 7374 | 0 | 0 | 385 | 622 | 0 | 1562 | 0 |

**No claim violations, no new bugs.**

* KNOWN-ELSEWHERE: the `\w`/`\b`/`\B` divergences (898 utf-only, 622 with UCP) are recorded in the matrix
  and not reported here; another project already reported them.
* DIALECT (documented): `\p{Common}`, `\p{scx=Common}`, `\p{Inherited}` and `\p{scx=Inherited}` also match code points whose
  Script is Common/Inherited but whose Script_Extensions list other scripts (U+00B7, U+0374, U+3001 …). pcre2pattern
  defines `scx:X` as basic script X "in addition" to X in the extensions list, so this is its documented definition.
  It still differs from UCD scx (UTS#18 RL1.2a); all 20 extras per impl were checked to have sc=Common/Inherited.
* DIALECT (the docs are ambiguous): with NEWLINE_ANY and multiline, `\r$` matches between CR and LF. The docs say "dollar matches before
  any newlines", but the CRLF-preference sentence is only illustrated for `^`.
* Integration fixes: the casing claims now apply only with UTF/UCP, `turkic`/`caseless_restrict` are modelled for
  multi-char/class/backref, and the `-ucp` impl is judged with UCP on.
* Nothing filed. AI policy: not needed (nothing to report).
