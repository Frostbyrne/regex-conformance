# oniguruma: Oniguruma 6.9.10 (ONIG_SYNTAX_RUBY, UTF-8), Unicode 16.0.0

| impl | Unicode judged | ran | PASS | CLAIM_VIOLATION | COMPILE_REJECT | DIALECT_DIFF | KNOWN-ELSEWHERE | UNJUDGED | SKIP | crash/timeout/error |
|---|---|---|---|---|---|---|---|---|---|---|
| oniguruma-6.9.10 | 16.0.0 | 7422 | 6038 | 5 | 0 | 1359 | 0 | 20 | 2521 | 0 |

## NEW-DOC (not fileable): `\w` is not "Letter|Mark|Number|Connector_Punctuation"

doc/RE (6.9.10 and the final master) says: `\w  word character ... Unicode: General_Category -- (Letter|Mark|Number|Connector_Punctuation)`.
A scan of all code points against Oniguruma's own `[\p{L}\p{M}\p{N}\p{Pc}]` gives:
* 909 code points are missing, all gc=No (U+09F4–U+09F9, U+0B72–U+0B77, U+2070, U+2460…);
* 130 are extra, all Other_Alphabetic symbols (U+24B6–U+24E9 circled letters, U+1F130–U+1F189 …).

The implementation is close to UTS#18 Annex C `\w` (it lacks U+200C/U+200D and adds 6 superscript/fraction digits).
That is arguably better behaviour, but the docs are wrong. The 5 CLAIM_VIOLATIONs and 198 informational `\b` diffs all come
from this.

Repro: `findings/repro/c/onig_word.c`, which prints `\w lacks 909 code points of L|M|N|Pc and adds 130 others`.

Tracker: kkos/oniguruma was **archived on 2025-04-24** (last release 6.9.10), so issues cannot be filed there. A read-only search
of the closed issues found no duplicate. If this is ever reported, it would go to a fork (for example Onigmo for Ruby, whose docs
differ). **Not reported.**

## Other
* `a{1,3}+a` is not possessive. doc/RE says `{n,m}+` is possessive only in ONIG_SYNTAX_JAVA/PERL, and the harness uses Ruby syntax.
  This is documented, so it is DIALECT.
* 760 property DIALECT_DIFFs are syntax forms that are rejected but not claimed (`gc=`, `sc=`, `Is…`).
