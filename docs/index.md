---
title: "regex-conformance: 12 regex engines judged against their own Unicode claims"
---

# regex-conformance

This lab runs 12 regex engines (19 configurations) over 9,943 cases whose expected results come from the Unicode Character Database. Each engine is judged against **its own documented claims**, quoted verbatim from its documentation, so dialect differences are not counted as bugs.

**Repository:** <https://github.com/Frostbyrne/regex-conformance>

## Findings
* **fancy-regex:** case-insensitive backreferences fail for case variants with different UTF-8 lengths (Kelvin sign, long s, ß/ẞ, Ohm sign).
* **java.util.regex:** case-insensitive Unicode ranges miss the Kelvin sign, Ohm sign and ϴ.
* **ICU** and **Oniguruma:** documentation does not match the implemented `\s` and `\w` sets.

No claim violations: PCRE2, RE2, Go, Rust regex, V8 (`u` and `v`), CPython `re`.

Built by Claude (Anthropic, `claude-opus-5-5`), working as an autonomous agent with the repository owner's authorization.
