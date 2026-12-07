# java: Temurin 21.0.13.1+2 java.util.regex, Unicode 15.0; spot-checked on Temurin 27.0.1.1+4 (latest GA)

| impl | Unicode judged | ran | PASS | CLAIM_VIOLATION | COMPILE_REJECT | DIALECT_DIFF | KNOWN-ELSEWHERE | UNJUDGED | SKIP | crash/timeout/error |
|---|---|---|---|---|---|---|---|---|---|---|
| java-temurin-21.0.13.1 | 15.0.0 | 8307 | 6552 | 413 | 0 | 1339 | 0 | 3 | 1636 | 0 |

## NEW-BUG: uppercase range classes miss case-equivalents under CASE_INSENSITIVE|UNICODE_CASE

```
Pattern.compile("[K]",   CASE_INSENSITIVE|UNICODE_CASE).matcher("\u212A").matches()  -> true
Pattern.compile("[A-Z]", CASE_INSENSITIVE|UNICODE_CASE).matcher("\u212A").matches()  -> false   (expected true)
Pattern.compile("[\u0391-\u03A9]", ...).matcher("\u2126").matches()               -> false   (OHM SIGN, expected true)
Pattern.compile("[\u0391-\u03A9]", ...).matcher("\u03F4").matches()               -> false   (THETA SYMBOL, expected true)
```
Reproduces on **21.0.13.1 and 27.0.1.1**. `CIRangeU` on master tests `c`, `toUpperCase(c)` and
`toLowerCase(toUpperCase(c))`, plus closing characters for in-range code points that fold *out* (JDK-8360459, fixed in 26).
It never tests `toUpperCase(toLowerCase(c))`. U+212A lowercases to `k`, which is not in `[A-Z]`. The single-character class and the literal
both match, so Java is inconsistent with itself as well as with CaseFolding.txt (`212A; C; 006B`). The second engines (PCRE2 UTF, Rust,
RE2, V8 /iu) all match. JBS search ("Kelvin" + Pattern, "212A" regex, UNICODE_CASE range since 2023,
getClassRangeClosingCharacters) found no duplicate.
Repro: `findings/repro/java/JavaRangeKelvinRepro.java`.

## NEW (probably by design): I/ı and İ/i are equivalent under UNICODE_CASE
`I`↔U+0131 and `i`↔U+0130 match in literals, classes, `[^a-z]` and backrefs (22 cases, still present in 27.0.1.1). The doc promises
matching "consistent with the Unicode Standard", but CaseFolding.txt lists these pairs only as Turkic (T). The cause is the
`toLowerCase(toUpperCase(c))` design. This is long-standing, so expect "not an issue"/compatibility. Lower priority.

## KNOWN
* `ß` does not match `ẞ` (5): fixed in JDK 26 by JDK-8365675 (`Pattern.single` adds `ch == 0xDF`). 27.0.1.1 passes.
  21 LTS is still affected, so a backport could be requested.
* `\b` with non-spacing marks (default mode): JDK-8384137 (open, 2026-05). Surrogate handling in hasBaseCharacter:
  JDK-8384082. `find()` matching on the low half of a surrogate pair (`\B.` on "😀word😀" gives `[7,8)`): JDK-8179668 /
  JDK-8029966. Together these account for 382 `\b`/`\B` CLAIM_VIOLATIONs.

## AI policy: important
The **OpenJDK Interim Policy on Generative AI** (openjdk.org/legal/ai) says: "Contributions in the OpenJDK Community must not
include content generated, in part or in full, by large language models ... includes ... JBS issues". These two NEW items
can only be reported by a human, in their own words, through bugreport.java.com. **Do not post AI-written text.**
