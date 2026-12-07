# dotnet: .NET 10.0.9 System.Text.RegularExpressions (interpreter, Compiled, NonBacktracking), Unicode 16.0 (BMP only)

| impl | Unicode judged | ran | PASS | CLAIM_VIOLATION | COMPILE_REJECT | DIALECT_DIFF | KNOWN-ELSEWHERE | UNJUDGED | SKIP | crash/timeout/error |
|---|---|---|---|---|---|---|---|---|---|---|
| dotnet-10.0.9-interp | 16.0.0 | 7475 | 4326 | 690 | 0 | 2456 | 0 | 3 | 2468 | 0 |
| dotnet-10.0.9-compiled | 16.0.0 | 7475 | 4326 | 690 | 0 | 2456 | 0 | 3 | 2468 | 0 |
| dotnet-10.0.9-nonbacktracking | 16.0.0 | 7475 | 3967 | 689 | 0 | 2816 | 0 | 3 | 2468 | 0 |

**No new bugs.** All 690 CLAIM_VIOLATIONs (689 NonBacktracking) are KNOWN:
* Astral code points (684): the regex engine works on UTF-16 code units, so `\p{L}`, `\w`, `\d` and class subtraction never match
  a supplementary character, and quantifiers bind to the low surrogate (`(?>😀+)😀` matches 😀😀). See **dotnet/runtime#16922**
  (open).
* `\b` treats U+200C/U+200D as word characters while `\w` does not (6). See **dotnet/runtime#62619** (closed; deliberate
  RL1.4 choice). The doc sentence "boundary between \w and \W" is incomplete.
* The three modes agree on every case, except that NonBacktracking rejects backrefs and atomic groups. That is documented, so it was
  reclassified as DIALECT (509).
* Culture-based /i has no UCD claim (839 DIALECT, unclaimed).
