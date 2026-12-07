# go: Go regexp go1.26.5, Unicode 15.0.0

| impl | Unicode judged | ran | PASS | CLAIM_VIOLATION | COMPILE_REJECT | DIALECT_DIFF | KNOWN-ELSEWHERE | UNJUDGED | SKIP | crash/timeout/error |
|---|---|---|---|---|---|---|---|---|---|---|
| go-regexp-1.26.5 | 15.0.0 | 7422 | 4922 | 0 | 0 | 2497 | 0 | 3 | 2521 | 0 |

**No claim violations, no new bugs.** Same profile as RE2: ASCII `\w`/`\b` is documented, and `(?i)\w` matches ſ/K (DIALECT).
Integration fixed 101 harness ERRORs: the U+10FFFE lone-surrogate sentinel collided with the real noncharacter in the sample.
