# Classification of every serious result (integration run, 2026-12-07)

19 implementations of 12 engines over 9,943 cases. Final counts: `results/SUMMARY.md`. Every engine was judged
against the expectations for the Unicode version it reports (Go/Java 15.0, RE2 15.1, PCRE2/Oniguruma/Rust/
fancy-regex/CPython/.NET 16.0, V8/ICU 17.0, mrab-regex 18.0). **No result below is due to version skew.**

Labels: **NEW-BUG** (behaviour contradicts the engine's own docs, or is internally inconsistent; no tracker
duplicate found) · **NEW-DOC** (code is intentional, the documentation is wrong) · **KNOWN** (duplicate found;
link) · **DESIGN** (known and deliberate) · **FALSE-POSITIVE** (corrected by glue: claims table, oracle or driver) ·
**KNOWN-ELSEWHERE** (`\w`/`\b`/`\B` in PCRE2 and CPython re: recorded, not reported).

## Remaining CLAIM_VIOLATIONs (2,641 across 19 impls) — all accounted for

| engine / impl | n | root cause | label | reference |
|---|---|---|---|---|
| fancy-regex 0.21.0 | 58 | case-insensitive backreference fails when the two case variants differ in UTF-8 length (K/U+212A, s/U+017F, ß/U+1E9E, Ω/U+2126, в/U+1C80 …); VM sets `ix_end = ix + captured_bytes` before folding | **NEW-BUG** | repro `rust/fancy_backref_casei`; docs claim simple case folding (rustdoc of `RegexBuilder::backref_fold`) |
| Java (Temurin 21.0.13.1; also 27.0.1.1) | 4 | `[A-Z]`/`[Α-Ω]` under CASE_INSENSITIVE\|UNICODE_CASE miss U+212A, U+2126, U+03F4 although `[K]`, `[Ω]` and the literals match them (`CIRangeU` only tests `toUpperCase(c)` and `toLowerCase(toUpperCase(c))`) | **NEW-BUG** | repro `java/JavaRangeKelvinRepro.java`; not covered by JDK-8360459 (opposite direction) |
| Java | 22 | `I`↔`ı`, `i`↔`İ` (literals, `[a-z]`, `[^a-z]`, `[İ]`, `[ı]`, backrefs) match under UNICODE_CASE; CaseFolding.txt has them only as T entries. Doc: "consistent with the Unicode Standard" | **NEW-BUG (likely DESIGN)** | repro `java/JavaCaseRepro.java` A1–A4; still in 27.0.1.1 and master (`toLowerCase(toUpperCase(c))`). No JBS duplicate found |
| Java | 5 | `ß` (and `[ß]`) does not match `ẞ`, `ẞ` matches `ß` | KNOWN, fixed in JDK 26 | JDK-8365675 (`ch == 0xDF` in `Pattern.single`); 27.0.1.1 passes |
| Java | 219+163 | `\b`/`\B`: non-spacing marks after a base letter count as word chars (contradicts "between \w and \W"); find() starts a match on the low half of a surrogate pair (`\B.` returns `[7,8)` inside U+1F600) | KNOWN | JDK-8384137, JDK-8384082, JDK-8179668, JDK-8029966 |
| .NET 10.0.9 (each of 3 modes) | 684 (683 NonBacktracking) | UTF-16 code units: astral code points never match `\p{..}`, `\w`, `\d`; quantifiers apply to the low surrogate (`(?>😀+)😀`) | KNOWN | dotnet/runtime#16922 |
| .NET | 6 per mode | `\b` treats U+200C/U+200D as word chars though `\w` does not (doc: boundary between `\w` and `\W`) | KNOWN/DESIGN | dotnet/runtime#62619 |
| ICU4C 78.3 | 4 | `\s` also matches U+000B and U+0085; doc says `[\t\n\f\r\p{Z}]`; code uses `[\p{WhiteSpace}]` (regexst.cpp) | **NEW-DOC** | repro `c/icu_space.c`; no Jira duplicate found (searched ICU Jira API) |
| ICU4C | 21 | `\b` also ignores Format (Cf) characters (U+00AD, U+2067, U+13437 …), doc says "combining marks ignored" | DESIGN (doc gap) | ICU-5617 (ZWJ fix, ICU 4.0); could be folded into the `\s` doc report |
| Oniguruma 6.9.10 | 5 (+198 `\b` informational) | `\w` = Alphabetic+M+Nd+Pc-like set (lacks 909 gc=No code points, adds 130 Other_Alphabetic symbols such as U+24B6) vs doc "Letter\|Mark\|Number\|Connector_Punctuation" | **NEW-DOC**, not fileable | repro `c/onig_word.c`; kkos/oniguruma archived 2025-04-24 |
| mrab-regex 2026.12.x | 23 / 25 (FULLCASE) | default IGNORECASE pairs I/ı and İ/i (Turkic T entries); with FULLCASE İ is not folded to `i̇` | KNOWN/DESIGN | mrabarnett/mrab-regex#178 (maintainer: deliberate) |

## Reclassified during integration (FALSE-POSITIVE or DOCUMENTED dialect)

| what | before | fix | file |
|---|---|---|---|
| Version skew in non-`unicode` models (scx/sc/engine `\w` sets judged at 18.0) | 24 PCRE2 `\p{Greek}`, 18 RE2, 6 Oniguruma, 43 ICU (U+1DF95…) CLAIM_VIOLATIONs | oracle now stores `<model>@ucd:<ver>`; driver uses them; cross-engine splits only compare engines with the same expectation | `oracle/expect.py`, `driver/run.py` |
| PCRE2 casing claims applied without UTF/UCP | 22 (`ß`, `ss` with only `i`) | claims gated on `u`/`ucp`; `turkic` and `caseless_restrict` modelled for multichar/class/backref | `claims/build_claims.py` |
| pcre2-ucp impl judged without UCP | 16 (`\d`, `\s` ascii model) | implicit flag `ucp` when `u` | `driver/run.py` IMPLICIT_FLAGS |
| mrab FULLCASE impl judged as simple folding | 229 | implicit flag `fullcase` | same |
| V8 `v` impl ran only 74 cases | 9,869 SKIP | `u` cases sent with `v` (judged with flags+`v`) | `driver/run.py` prepare_cases |
| ICU UNIX_LINES judged with ICU terminator set | 61 | `lf` model (non-explicit) when `unixlines` | `claims/build_claims.py` |
| fancy-regex had no claims key | all unjudged/unclaimed | inherits Rust family claims; backref syntax supported; explicit backref-casefold claim (rustdoc quote) | `driver/run.py` ENGINE_CLAIM_FALLBACK |
| Rust/Go harness sentinel U+10FFFE collided with the real noncharacter in the sample | 101 ERROR × 3 impls | sentinel only honoured when the request line had a lone-surrogate escape | `harness/rust-go-py/{rust/src/main.rs,go/main.go}` |
| PCRE2 `\p{Common}`/`\p{scx=Common}`/Inherited extras | 20 per impl | DOCUMENTED: PCRE2 defines scx:X as sc=X plus X-in-extensions; all extras have sc=Common/Inherited (verified) | `driver/overrides.json` pcre2-scx-common |
| PCRE2 `\r$` matches between CR and LF under NEWLINE_ANY | 5 | doc-ambiguous ("dollar matches before any newlines"); DIALECT vs UTS#18 RL1.6 | overrides pcre2-nlany-dollar-crlf |
| Oniguruma `a{1,3}+a` | 1 | DOCUMENTED: `{n,m}+` is possessive only in Java/Perl syntax; harness uses Ruby syntax | overrides onig-ruby-interval-possessive |
| RE2/Go `(?i)\w` matches ſ, K-sign | 1 each | consistent with `\w == [0-9A-Za-z_]` plus documented simple folding | overrides re2go-w-under-i |
| RE2 `\pC` lacks Cn | 15 | DOCUMENTED: "Cn unassigned code points (NOT SUPPORTED)" | overrides re2-C-without-Cn |
| V8 `v`: `[a-z&&[^aeiou]]`, `[a-z--[aeiou]]` rejected | 16 COMPILE_REJECT | spec-mandated SyntaxError (ClassSetOperand excludes bare ranges) | overrides js-v-range-operand |
| .NET NonBacktracking rejects backrefs/atomic | 509 COMPILE_REJECT | documented NotSupported in that mode | overrides dotnet-nonbacktracking-unsupported |

## Informational, not reported

* **KNOWN-ELSEWHERE**: PCRE2 (898 utf / 622 ucp) and CPython re (492) `\w`/`\b`/`\B` divergences: recorded in the
  matrix only.
* **Rust regex** accepts `a*+`, `a++`, `a{1,3}+` silently as nested greedy repetition (7 DIALECT_DIFF):
  KNOWN, rust-lang/regex#559 (deferred to a 2.0).
* **Crashes/timeouts/errors**: none in the final run (0 CRASH, 0 TIMEOUT, 0 ERROR across 19 impls).
* **Possessive/atomic semantics**: every engine that compiles the constructs passes all 33 g_backtrack cases except
  Oniguruma's documented Ruby-syntax interval and .NET's astral quantifier (KNOWN #16922).
* **Wrong offsets**: none attributable to an engine; the only span anomalies are .NET/Java UTF-16 positions inside
  surrogate pairs (KNOWN, above).
* Cross-engine splits (531, `results/cross_engine.jsonl`) are all explained by the rows above (Java/.NET/mrab
  clusters, PCRE2 scx definition, RE2 Cn) or by DIALECT engines that share a model label.
