# python_regex: mrab-regex dist 2026.12.6 (`__version__` 2026.12.2), Unicode 18.0.0

| impl | Unicode judged | ran | PASS | CLAIM_VIOLATION | COMPILE_REJECT | DIALECT_DIFF | KNOWN-ELSEWHERE | UNJUDGED | SKIP | crash/timeout/error |
|---|---|---|---|---|---|---|---|---|---|---|
| mrab-regex-2026.12.6 | 18.0.0 | 7666 | 7457 | 23 | 0 | 149 | 0 | 37 | 2277 | 0 |
| python-regex | 18.0.0 | 7666 | 7457 | 23 | 0 | 149 | 0 | 37 | 2277 | 0 |
| mrab-regex-2026.12.6-fullcase | 18.0.0 | 7666 | 7225 | 25 | 0 | 379 | 0 | 37 | 2277 | 0 |

## KNOWN (by design): dotted and dotless I

With default IGNORECASE (documented as simple case folding), `i` matches U+0130 and `I` matches U+0131: in literals,
`[a-z]`, `[^a-z]`, `[İ]`, `[ı]` and backrefs (23 cases). With FULLCASE, U+0130 is still treated as Turkic `i` rather than
`i̇` (2 more). The maintainer explained this as deliberate in **mrabarnett/mrab-regex#178** (2015): "the regex module says that
'I' == 'i' ... and also that 'I' == 'ı' and 'İ' == 'i' (the Turkic case)". The case is closed. **Not new.**
Repro: `findings/repro/python/mrab_regex_dotted_i.py`.

Everything else passes against Unicode 18.0, including 2,692 property cases and full case folding apart from the dotted I.
Integration: the `-fullcase` impl is now judged with the FULLCASE claim. This removed 229 false positives.
