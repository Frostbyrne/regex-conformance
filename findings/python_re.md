# python_re: CPython 3.14.6 re, Unicode 16.0.0 (two identical impls from two harnesses)

| impl | Unicode judged | ran | PASS | CLAIM_VIOLATION | COMPILE_REJECT | DIALECT_DIFF | KNOWN-ELSEWHERE | UNJUDGED | SKIP | crash/timeout/error |
|---|---|---|---|---|---|---|---|---|---|---|
| cpython-re-3.14.6 | 16.0.0 | 7422 | 3979 | 0 | 0 | 2951 | 492 | 0 | 2521 | 0 |
| python-re | 16.0.0 | 7422 | 3979 | 0 | 0 | 2951 | 492 | 0 | 2521 | 0 |

**No claim violations.** The 492 `\w`/`\b`/`\B` results are KNOWN-ELSEWHERE (recorded, not reported). The other DIALECT results
are documented: no `\p{..}` (2,726), LF-only newlines, and unclaimed `/i` behaviour (for example ſ/s backrefs compare lowercase).
