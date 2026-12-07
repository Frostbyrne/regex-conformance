# re2: RE2 2025-11-05 (system libre2.so.11), Unicode 15.1 (probed)

| impl | Unicode judged | ran | PASS | CLAIM_VIOLATION | COMPILE_REJECT | DIALECT_DIFF | KNOWN-ELSEWHERE | UNJUDGED | SKIP | crash/timeout/error |
|---|---|---|---|---|---|---|---|---|---|---|
| re2-2025-11-05 | 15.1.0 | 7422 | 4808 | 0 | 0 | 2611 | 0 | 3 | 2521 | 0 |

**No claim violations, no new bugs.**
* `\pC`/`\p{C}` excludes Cn. This is documented ("Cn unassigned code points (NOT SUPPORTED)"), so it is DIALECT.
* `(?i)\w` matches U+017F and U+212A. This is consistent with `\w == [0-9A-Za-z_]` plus the documented simple folding, so it is DIALECT.
* Possessive, atomic and backrefs are rejected as documented. 586 `\b` DIALECT results come from the documented ASCII `\b`.
