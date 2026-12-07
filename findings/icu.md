# icu: ICU4C 78.3 (uregex), Unicode 17.0

| impl | Unicode judged | ran | PASS | CLAIM_VIOLATION | COMPILE_REJECT | DIALECT_DIFF | KNOWN-ELSEWHERE | UNJUDGED | SKIP | crash/timeout/error |
|---|---|---|---|---|---|---|---|---|---|---|
| icu4c-78.3 | 17.0.0 | 7762 | 7386 | 25 | 0 | 348 | 0 | 3 | 2181 | 0 |

## NEW-DOC: `\s` is documented as `[\t\n\f\r\p{Z}]` but is `\p{White_Space}`

The user guide (regexp.md, unchanged on ICU main as of 2026-12-07) says: "\s Match a white space character. White
space is defined as [\t\n\f\r\p{Z}]." The code on main (`icu4c/source/i18n/regexst.cpp`) builds the set as
`gIsSpacePattern = u"[\\p{WhiteSpace}]"`. The only differences over all code points are **U+000B** and **U+0085**,
which `\s` matches and the documented set does not. Repro: `findings/repro/c/icu_space.c`, which prints exactly these 2 lines.
The behaviour is UTS#18-correct, so the fix belongs in the docs.

ICU Jira (read-only API search: "regex white space", "vertical tab regex", "regex NEL", "regex documentation") found
ICU-7114 and ICU-7491, which are about `\v` in sets and are a different issue. No duplicate.

## DESIGN with a doc gap: `\b` ignores Format characters as well as combining marks
The doc says boundaries are found "with combining marks ignored". The code (`RegexMatcher::isWordBoundary`) also skips
`U_FORMAT_CHAR` (U+00AD, U+2067, U+13437 …), which explains the 21 CLAIM_VIOLATIONs. This is intentional since ICU-5617 (ZWJ). It could go
into the same doc report as `\s`.

## Other
* UNIX_LINES (the `unixlines` flag) was judged with ICU's full terminator set. Integration fixed this so it is judged with the `lf` model.
* Full case folding for literals passes. U+1DF95 failures came from version skew (it is new in Unicode 18) and are fixed in the oracle.

Venue: ICU Jira (unicode-org.atlassian.net, ICU project) or a docs PR (requires the Unicode CLA). There is no AI-specific
policy in CONTRIBUTING.md. Per the project's upstream-AI-policy rule, any AI involvement must be disclosed.
