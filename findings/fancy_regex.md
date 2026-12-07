# fancy_regex: fancy-regex 0.21.0 (latest, 2026-12-03), delegates to regex-automata 0.4.19, Unicode 16.0.0

| impl | Unicode judged | ran | PASS | CLAIM_VIOLATION | COMPILE_REJECT | DIALECT_DIFF | KNOWN-ELSEWHERE | UNJUDGED | SKIP | crash/timeout/error |
|---|---|---|---|---|---|---|---|---|---|---|
| fancy-regex-0.21.0 | 16.0.0 | 7592 | 7432 | 58 | 0 | 99 | 0 | 3 | 2351 | 0 |

## NEW-BUG: a case-insensitive backreference fails when the case variants differ in UTF-8 length

`(?i)(.)\1` does not match `"K\u{212A}"`, `"\u{212A}K"`, `"s\u{17F}"`, `"\u{DF}\u{1E9E}"`, `"\u{3A9}\u{2126}"`,
`"\u{432}\u{1C80}"` … (58 corpus pairs, every one with a byte-length mismatch). Pairs of equal length (`Kk`, `Δδ`)
match, and so does the literal `(?i)K` against U+212A.

The rustdoc of `RegexBuilder::backref_fold` (0.21.0) says: "Default is `None`, which compares using Unicode simple
case folding". CaseFolding.txt: `212A; C; 006B`, `017F; C; 0073`, `1E9E; S; 00DF`, `2126; C; 03C9`. A second
engine with the same claim agrees with the UCD: mrab-regex, PCRE2 (UTF) and V8 (/iu) all match these pairs.

Cause (src/vm.rs, the same on main @958f15b8, 2026-12-05): `Insn::Backref` computes
`let mut ix_end = ix + ref_text.len();` (the captured text's **byte** length) before calling `matches_literal_casei`.
That function returns false when `end` is not a char boundary, or compares the wrong slice. Only the opt-in `backref_fold` path
(`matches_literal_folded`) handles a different length.

Repro: `findings/repro/rust/fancy_backref_casei` (fancy-regex =0.21.0, public `Regex` API):
```
K + KELVIN SIGN (1 vs 3 bytes)             is_match = false
s + LONG S (1 vs 2 bytes)                  is_match = false
control: K + k (1 vs 1 byte)               is_match = true
control: (?i)K vs KELVIN SIGN (literal)    is_match = true
```
Tracker: GitHub search for "backreference case", "casei" and "case insensitive backreference" found only PR #338 (which added
`backref_fold` and states the simple-folding default). **No duplicate.**
Policy: CONTRIBUTING.md has no CLA and no AI rule, and the repo ships an AGENTS.md. Disclose AI assistance per the user's rule.

## Other
* Integration: fancy-regex had no claims.json key. It now inherits Rust's family claims (it delegates Unicode classes
  and folding to regex-syntax), plus the explicit backref claim quoted above.
