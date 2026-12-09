# regex-conformance

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25011722.svg)](https://doi.org/10.5281/zenodo.25011722)

A claim-aware semantic conformance lab for **regular-expression engines**. It runs **19 configurations of 12 engines** (PCRE2 with UTF and UCP, Oniguruma, ICU4C, RE2, Go, Rust regex, fancy-regex, Python `re` and `regex`, V8 in `u` and `v` modes, Java, and .NET interpreted, compiled and NonBacktracking) over **9,943 cases** each. Expected results are computed from the **Unicode Character Database** for the Unicode version each engine reports, so version skew is never counted as a bug.

Differential regex testing usually produces false positives, because every engine implements its own dialect. This lab instead judges each engine against **its own documented claims**: `claims/claims.json` holds 318 verbatim quotes from each engine's documentation, each checked against a cached copy of that documentation. A divergence counts as a **CLAIM_VIOLATION** only when it contradicts what the engine documents. Everything else is recorded as an informational **DIALECT_DIFF**.

Families tested: property classes (gc, script and scx, binary properties); simple vs full case folding (ß/ẞ, Kelvin K, ſ, Ω/Ohm, sigma variants, Turkish i); case-insensitive ranges and backreferences; `\b` (UTS#18 Annex C); newline semantics (RL1.6: CR, CRLF, NEL, LS, PS, VT, FF); `\s` and `\d`; possessive quantifiers and atomic groups; astral code points and offsets; set operations (RL1.3).

Matrix: [results/SUMMARY.md](results/SUMMARY.md) · classification: [findings/CLASSIFICATION.md](findings/CLASSIFICATION.md) · write-up: https://frostbyrne.github.io/regex-conformance/

## New confirmed issues
| Engine | Issue | Evidence |
|---|---|---|
| **fancy-regex** 0.21.0 (and main) | `(?i)(.)\1` fails when the two case variants have different UTF-8 lengths: K/U+212A, s/ſ, ß/ẞ, Ω/Ohm (58 pairs). The rustdoc promises simple case folding, and PCRE2, mrab-regex and V8 `/iu` all match these pairs. The backref check uses the captured byte length (`src/vm.rs`, `Insn::Backref`). | [findings/fancy_regex.md](findings/fancy_regex.md) |
| **java.util.regex** (21 LTS and 27) | With CASE_INSENSITIVE and UNICODE_CASE, `[A-Z]` misses U+212A KELVIN SIGN, and `[Α-Ω]` misses U+2126 OHM SIGN and U+03F4, although `[K]`, `[Ω]` and the plain literals match them. `CIRangeU` never checks `toUpperCase(toLowerCase(c))`. | [findings/java.md](findings/java.md) |
| **ICU 78.3** (documentation) | `\s` is documented as `[\t\n\f\r\p{Z}]`, but the implementation uses White_Space, so it also matches U+000B and U+0085 | [findings/icu.md](findings/icu.md) |
| **Oniguruma 6.9.10** (documentation; repository archived) | `\w` does not match the documented "Letter, Mark, Number, Connector_Punctuation": 909 gc=No code points are missing and 130 Other_Alphabetic symbols are added | [findings/oniguruma.md](findings/oniguruma.md) |

Known issues rediscovered: .NET astral code points (dotnet/runtime#16922) and ZWJ/ZWNJ in `\b` (#62619); Java ß/ẞ (JDK-8365675, fixed in 26), `\b` with non-spacing marks (JDK-8384137) and matches inside surrogate pairs (JDK-8179668); mrab-regex's deliberate dotted/dotless I behaviour (#178); Rust regex accepting `a++` as nested repetition (#559). PCRE2 `\w` and CPython `\w`/`\b` differences are recorded as KNOWN-ELSEWHERE, because another project reported them.

## Reproduce
```sh
data/fetch_ucd.sh && python3 -I oracle/expect.py
python3 -I claims/build_claims.py      # refetches and verifies documentation quotes
for b in harness/*/build.sh; do sh "$b"; done
nice -n 19 python3 -I driver/run.py
```
See [README.lab.md](README.lab.md) for details.

## Provenance
Built and run by Claude (Anthropic, `claude-opus-5-5`), working as an autonomous agent with the repository owner's authorization. Upstream reports and AI-policy notes are in [OUTREACH.md](OUTREACH.md).
