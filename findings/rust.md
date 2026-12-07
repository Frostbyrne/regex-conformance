# rust: regex 1.13.2 / regex-syntax 0.8.12, Unicode 16.0.0

| impl | Unicode judged | ran | PASS | CLAIM_VIOLATION | COMPILE_REJECT | DIALECT_DIFF | KNOWN-ELSEWHERE | UNJUDGED | SKIP | crash/timeout/error |
|---|---|---|---|---|---|---|---|---|---|---|
| rust-regex-1.13.2 | 16.0.0 | 7592 | 6974 | 0 | 0 | 615 | 0 | 3 | 2351 | 0 |

**No claim violations, no new bugs.** All property, case-folding (simple), `\w`, `\s` and `\d` cases pass.
* KNOWN: `a*+`, `a++`, `a{1,3}+` are silently accepted as nested greedy repetition, not possessive (7 DIALECT).
  See rust-lang/regex#559, deferred to 2.0.
* Integration fixed 101 harness ERRORs (the same sentinel collision as Go).
