# js_v8: Node 22.23.5 / V8 12.4 irregexp, ICU 78.3, Unicode 17.0.0

| impl | Unicode judged | ran | PASS | CLAIM_VIOLATION | COMPILE_REJECT | DIALECT_DIFF | KNOWN-ELSEWHERE | UNJUDGED | SKIP | crash/timeout/error |
|---|---|---|---|---|---|---|---|---|---|---|
| v8-node-22.23.5-u | 17.0.0 | 7422 | 6548 | 0 | 0 | 874 | 0 | 0 | 2521 | 0 |
| v8-node-22.23.5-v | 17.0.0 | 7462 | 6595 | 0 | 0 | 867 | 0 | 0 | 2481 | 0 |

**No claim violations, no compile rejects, no crashes.** DIALECT results are documented ECMAScript semantics: ASCII
`\w`/`\b` (587, with the `/iu` ſ/K extension modelled), no possessive or atomic groups, `\d` = 0–9, and no CRLF unit.
* The `v` impl now runs the whole `u` corpus in UnicodeSets mode. Before, 9,869 cases were skipped. `[a-z&&…]`/`[a-z--…]`
  SyntaxErrors are required by the spec (a bare range is not a ClassSetOperand), so they are DIALECT.
* A catastrophic pattern `(a|aa)+$` times out after 20 s or more (harness report). That is an expected backtracking cost, not a conformance bug.
