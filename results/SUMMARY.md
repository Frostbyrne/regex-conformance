# Regex Unicode conformance — SUMMARY

Generated 2026-12-07 10:43. Corpus UCD 18.0.0 (alt expectations for 15.0.0, 15.1.0, 16.0.0, 17.0.0); 9943 cases.

Categories: CLAIM_VIOLATION = engine contradicts its OWN documentation (serious); COMPILE_REJECT = documented syntax rejected; DIALECT_DIFF = differs from UTS#18/UCD but no documented claim is broken (informational); KNOWN-ELSEWHERE = \w-dependent divergence in PCRE2/CPython re, already reported by another project; CROSS_ENGINE_SPLIT = engines claiming the same model disagree.

## Totals per implementation

| impl | engine | Unicode | ran | PASS | CLAIM_VIOLATION | COMPILE_REJECT | CRASH | TIMEOUT | ERROR | DIALECT_DIFF | KNOWN-ELSEWHERE | UNJUDGED | SKIP | splits |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cpython-re-3.14.6 | python_re | 16.0.0 | 7422 | 3979 | 0 | 0 | 0 | 0 | 0 | 2951 | 492 | 0 | 2521 | 11 |
| dotnet-10.0.9-compiled | dotnet | 16.0.0 | 7475 | 4326 | 690 | 0 | 0 | 0 | 0 | 2456 | 0 | 3 | 2468 | 206 |
| dotnet-10.0.9-interp | dotnet | 16.0.0 | 7475 | 4326 | 690 | 0 | 0 | 0 | 0 | 2456 | 0 | 3 | 2468 | 206 |
| dotnet-10.0.9-nonbacktracking | dotnet | 16.0.0 | 7475 | 3967 | 689 | 0 | 0 | 0 | 0 | 2816 | 0 | 3 | 2468 | 205 |
| fancy-regex-0.21.0 | fancy_regex | 16.0.0 | 7592 | 7432 | 58 | 0 | 0 | 0 | 0 | 99 | 0 | 3 | 2351 | 302 |
| go-regexp-1.26.5 | go | 15.0.0 | 7422 | 4922 | 0 | 0 | 0 | 0 | 0 | 2497 | 0 | 3 | 2521 | 330 |
| icu4c-78.3 | icu | 17.0.0 | 7762 | 7386 | 25 | 0 | 0 | 0 | 0 | 348 | 0 | 3 | 2181 | 130 |
| java-temurin-21.0.13.1 | java | 15.0.0 | 8307 | 6552 | 413 | 0 | 0 | 0 | 0 | 1339 | 0 | 3 | 1636 | 410 |
| mrab-regex-2026.12.6-fullcase | python_regex | 18.0.0 | 7666 | 7225 | 25 | 0 | 0 | 0 | 0 | 379 | 0 | 37 | 2277 | 71 |
| mrab-regex-2026.12.6 | python_regex | 18.0.0 | 7666 | 7457 | 23 | 0 | 0 | 0 | 0 | 149 | 0 | 37 | 2277 | 83 |
| oniguruma-6.9.10 | oniguruma | 16.0.0 | 7422 | 6038 | 5 | 0 | 0 | 0 | 0 | 1359 | 0 | 20 | 2521 | 24 |
| pcre2-10.47-ucp | pcre2 | 16.0.0 | 8381 | 7374 | 0 | 0 | 0 | 0 | 0 | 385 | 622 | 0 | 1562 | 284 |
| pcre2-10.47-utf | pcre2 | 16.0.0 | 8381 | 7086 | 0 | 0 | 0 | 0 | 0 | 397 | 898 | 0 | 1562 | 278 |
| python-re | python_re | 16.0.0 | 7422 | 3979 | 0 | 0 | 0 | 0 | 0 | 2951 | 492 | 0 | 2521 | 11 |
| python-regex | python_regex | 18.0.0 | 7666 | 7457 | 23 | 0 | 0 | 0 | 0 | 149 | 0 | 37 | 2277 | 83 |
| re2-2025-11-05 | re2 | 15.1.0 | 7422 | 4808 | 0 | 0 | 0 | 0 | 0 | 2611 | 0 | 3 | 2521 | 348 |
| rust-regex-1.13.2 | rust | 16.0.0 | 7592 | 6974 | 0 | 0 | 0 | 0 | 0 | 615 | 0 | 3 | 2351 | 240 |
| v8-node-22.23.5-u | js_v8 | 17.0.0 | 7422 | 6548 | 0 | 0 | 0 | 0 | 0 | 874 | 0 | 0 | 2521 | 413 |
| v8-node-22.23.5-v | js_v8 | 17.0.0 | 7462 | 6595 | 0 | 0 | 0 | 0 | 0 | 867 | 0 | 0 | 2481 | 417 |

## Engine x family matrix (CLAIM_VIOLATION / COMPILE_REJECT / DIALECT_DIFF / KNOWN-ELSEWHERE / PASS)

| impl | a_props | b_casefold | c_word | d_newline | e_space | f_digit | g_backtrack | h_astral | i_setops |
|---|---|---|---|---|---|---|---|---|---|
| cpython-re-3.14.6 | 0/0/2726/0/0 | 0/0/116/0/3649 | 0/0/0/492/141 | 0/0/61/0/109 | 0/0/4/0/10 | 0/0/0/0/15 | 0/0/2/0/31 | 0/0/6/0/20 | 0/0/36/0/4 |
| dotnet-10.0.9-compiled | 184/0/1463/0/1079 | 0/0/841/0/2974 | 497/0/24/0/112 | 0/0/61/0/109 | 0/0/0/0/14 | 7/0/0/0/8 | 1/0/15/0/17 | 0/0/22/0/4 | 1/0/30/0/9 |
| dotnet-10.0.9-interp | 184/0/1463/0/1079 | 0/0/841/0/2974 | 497/0/24/0/112 | 0/0/61/0/109 | 0/0/0/0/14 | 7/0/0/0/8 | 1/0/15/0/17 | 0/0/22/0/4 | 1/0/30/0/9 |
| dotnet-10.0.9-nonbacktracking | 184/0/1463/0/1079 | 0/0/1185/0/2630 | 497/0/24/0/112 | 0/0/61/0/109 | 0/0/0/0/14 | 7/0/0/0/8 | 0/0/31/0/2 | 0/0/22/0/4 | 1/0/30/0/9 |
| fancy-regex-0.21.0 | 0/0/1/0/2725 | 58/0/0/0/3704 | 0/0/0/0/633 | 0/0/93/0/247 | 0/0/0/0/14 | 0/0/0/0/15 | 0/0/0/0/33 | 0/0/1/0/25 | 0/0/4/0/36 |
| go-regexp-1.26.5 | 0/0/1270/0/1456 | 0/0/493/0/3269 | 0/0/587/0/46 | 0/0/61/0/109 | 0/0/6/0/8 | 0/0/10/0/5 | 0/0/31/0/2 | 0/0/3/0/23 | 0/0/36/0/4 |
| icu4c-78.3 | 0/0/7/0/2719 | 0/0/233/0/3529 | 21/0/21/0/591 | 0/0/83/0/427 | 4/0/0/0/10 | 0/0/0/0/15 | 0/0/0/0/33 | 0/0/1/0/25 | 0/0/3/0/37 |
| java-temurin-21.0.13.1 | 0/0/834/0/1892 | 31/0/20/0/3764 | 382/0/369/0/515 | 0/0/75/0/265 | 0/0/6/0/22 | 0/0/10/0/20 | 0/0/0/0/33 | 0/0/2/0/24 | 0/0/23/0/17 |
| mrab-regex-2026.12.6-fullcase | 0/0/34/0/2692 | 25/0/241/0/3530 | 0/0/0/0/633 | 0/0/61/0/245 | 0/0/0/0/14 | 0/0/0/0/15 | 0/0/0/0/33 | 0/0/4/0/22 | 0/0/39/0/41 |
| mrab-regex-2026.12.6 | 0/0/34/0/2692 | 23/0/11/0/3762 | 0/0/0/0/633 | 0/0/61/0/245 | 0/0/0/0/14 | 0/0/0/0/15 | 0/0/0/0/33 | 0/0/4/0/22 | 0/0/39/0/41 |
| oniguruma-6.9.10 | 0/0/767/0/1959 | 0/0/290/0/3472 | 5/0/207/0/421 | 0/0/61/0/92 | 0/0/0/0/14 | 0/0/0/0/15 | 0/0/1/0/32 | 0/0/3/0/23 | 0/0/30/0/10 |
| pcre2-10.47-ucp | 0/0/236/0/2490 | 0/0/33/0/3819 | 0/0/0/622/644 | 0/0/66/0/274 | 0/0/8/0/20 | 0/0/0/0/30 | 0/0/0/0/33 | 0/0/3/0/23 | 0/0/39/0/41 |
| pcre2-10.47-utf | 0/0/236/0/2490 | 0/0/33/0/3819 | 0/0/0/898/368 | 0/0/66/0/274 | 0/0/10/0/18 | 0/0/10/0/20 | 0/0/0/0/33 | 0/0/3/0/23 | 0/0/39/0/41 |
| python-re | 0/0/2726/0/0 | 0/0/116/0/3649 | 0/0/0/492/141 | 0/0/61/0/109 | 0/0/4/0/10 | 0/0/0/0/15 | 0/0/2/0/31 | 0/0/6/0/20 | 0/0/36/0/4 |
| python-regex | 0/0/34/0/2692 | 23/0/11/0/3762 | 0/0/0/0/633 | 0/0/61/0/245 | 0/0/0/0/14 | 0/0/0/0/15 | 0/0/0/0/33 | 0/0/4/0/22 | 0/0/39/0/41 |
| re2-2025-11-05 | 0/0/1384/0/1342 | 0/0/493/0/3269 | 0/0/587/0/46 | 0/0/61/0/109 | 0/0/6/0/8 | 0/0/10/0/5 | 0/0/31/0/2 | 0/0/3/0/23 | 0/0/36/0/4 |
| rust-regex-1.13.2 | 0/0/1/0/2725 | 0/0/493/0/3269 | 0/0/0/0/633 | 0/0/93/0/247 | 0/0/0/0/14 | 0/0/0/0/15 | 0/0/23/0/10 | 0/0/1/0/25 | 0/0/4/0/36 |
| v8-node-22.23.5-u | 0/0/157/0/2569 | 0/0/9/0/3756 | 0/0/587/0/46 | 0/0/33/0/137 | 0/0/5/0/9 | 0/0/10/0/5 | 0/0/31/0/2 | 0/0/3/0/23 | 0/0/39/0/1 |
| v8-node-22.23.5-v | 0/0/157/0/2569 | 0/0/9/0/3756 | 0/0/587/0/46 | 0/0/33/0/137 | 0/0/5/0/9 | 0/0/10/0/5 | 0/0/31/0/2 | 0/0/3/0/23 | 0/0/32/0/48 |

## Serious findings (CLAIM_VIOLATION, COMPILE_REJECT, CRASH, TIMEOUT, ERROR) by claim key

- **dotnet-10.0.9-compiled** `backtrack.atomic`: {'CLAIM_VIOLATION': 1}
- **dotnet-10.0.9-compiled** `digit.d`: {'CLAIM_VIOLATION': 7}
  - CLAIM_VIOLATION code points (missing/extra, count): U+104A0×3, U+104A9×3, U+10D30×3, U+104A1×2, U+104A2×2, U+104A3×2, U+104A4×2, U+104A5×2
- **dotnet-10.0.9-compiled** `props.gc`: {'CLAIM_VIOLATION': 184}
  - CLAIM_VIOLATION code points (missing/extra, count): U+10129×7, U+102E0×6, U+10107×6, U+10133×6, U+10140×6, U+10167×6, U+10100×6, U+10101×6
- **dotnet-10.0.9-compiled** `setops`: {'CLAIM_VIOLATION': 1}
  - CLAIM_VIOLATION code points (missing/extra, count): U+1003A×1, U+1003C×1, U+1003F×1, U+102D0×1, U+103CF×1, U+104F4×1, U+1059C×1, U+1059D×1
- **dotnet-10.0.9-compiled** `word.b`: {'CLAIM_VIOLATION': 493}
  - CLAIM_VIOLATION code points (missing/extra, count): U+1FA82×6, U+0BC1×6, U+0DD2×5, U+11C2F×5, U+1B71×5, U+1182D×5, U+1F60D×5, U+18B5C×5
- **dotnet-10.0.9-compiled** `word.w`: {'CLAIM_VIOLATION': 4}
  - CLAIM_VIOLATION code points (missing/extra, count): U+10000×1, U+1000B×1, U+1000D×1, U+10021×1, U+10026×1, U+10028×1, U+1003A×1, U+1003C×1
- **dotnet-10.0.9-interp** `backtrack.atomic`: {'CLAIM_VIOLATION': 1}
- **dotnet-10.0.9-interp** `digit.d`: {'CLAIM_VIOLATION': 7}
  - CLAIM_VIOLATION code points (missing/extra, count): U+104A0×3, U+104A9×3, U+10D30×3, U+104A1×2, U+104A2×2, U+104A3×2, U+104A4×2, U+104A5×2
- **dotnet-10.0.9-interp** `props.gc`: {'CLAIM_VIOLATION': 184}
  - CLAIM_VIOLATION code points (missing/extra, count): U+10129×7, U+102E0×6, U+10107×6, U+10133×6, U+10140×6, U+10167×6, U+10100×6, U+10101×6
- **dotnet-10.0.9-interp** `setops`: {'CLAIM_VIOLATION': 1}
  - CLAIM_VIOLATION code points (missing/extra, count): U+1003A×1, U+1003C×1, U+1003F×1, U+102D0×1, U+103CF×1, U+104F4×1, U+1059C×1, U+1059D×1
- **dotnet-10.0.9-interp** `word.b`: {'CLAIM_VIOLATION': 493}
  - CLAIM_VIOLATION code points (missing/extra, count): U+1FA82×6, U+0BC1×6, U+0DD2×5, U+11C2F×5, U+1B71×5, U+1182D×5, U+1F60D×5, U+18B5C×5
- **dotnet-10.0.9-interp** `word.w`: {'CLAIM_VIOLATION': 4}
  - CLAIM_VIOLATION code points (missing/extra, count): U+10000×1, U+1000B×1, U+1000D×1, U+10021×1, U+10026×1, U+10028×1, U+1003A×1, U+1003C×1
- **dotnet-10.0.9-nonbacktracking** `digit.d`: {'CLAIM_VIOLATION': 7}
  - CLAIM_VIOLATION code points (missing/extra, count): U+104A0×3, U+104A9×3, U+10D30×3, U+104A1×2, U+104A2×2, U+104A3×2, U+104A4×2, U+104A5×2
- **dotnet-10.0.9-nonbacktracking** `props.gc`: {'CLAIM_VIOLATION': 184}
  - CLAIM_VIOLATION code points (missing/extra, count): U+10129×7, U+102E0×6, U+10107×6, U+10133×6, U+10140×6, U+10167×6, U+10100×6, U+10101×6
- **dotnet-10.0.9-nonbacktracking** `setops`: {'CLAIM_VIOLATION': 1}
  - CLAIM_VIOLATION code points (missing/extra, count): U+1003A×1, U+1003C×1, U+1003F×1, U+102D0×1, U+103CF×1, U+104F4×1, U+1059C×1, U+1059D×1
- **dotnet-10.0.9-nonbacktracking** `word.b`: {'CLAIM_VIOLATION': 493}
  - CLAIM_VIOLATION code points (missing/extra, count): U+1FA82×6, U+0BC1×6, U+0DD2×5, U+11C2F×5, U+1B71×5, U+1182D×5, U+1F60D×5, U+18B5C×5
- **dotnet-10.0.9-nonbacktracking** `word.w`: {'CLAIM_VIOLATION': 4}
  - CLAIM_VIOLATION code points (missing/extra, count): U+10000×1, U+1000B×1, U+1000D×1, U+10021×1, U+10026×1, U+10028×1, U+1003A×1, U+1003C×1
- **fancy-regex-0.21.0** `casefold.backref`: {'CLAIM_VIOLATION': 58}
- **icu4c-78.3** `space.s`: {'CLAIM_VIOLATION': 4}
  - CLAIM_VIOLATION code points (missing/extra, count): U+000B×4, U+0085×4
- **icu4c-78.3** `word.b`: {'CLAIM_VIOLATION': 21}
  - CLAIM_VIOLATION code points (missing/extra, count): U+00AD×3, U+13437×3, U+206D×3, U+0605×3, U+1343F×3, U+202B×3, U+2067×3, U+0062×2
- **java-temurin-21.0.13.1** `casefold.backref`: {'CLAIM_VIOLATION': 3}
- **java-temurin-21.0.13.1** `casefold.class`: {'CLAIM_VIOLATION': 14}
  - CLAIM_VIOLATION code points (missing/extra, count): U+0131×8, U+0130×6, U+0049×4, U+0069×4, U+212A×2, U+03F4×2, U+2126×2, U+1E9E×2
- **java-temurin-21.0.13.1** `casefold.literal`: {'CLAIM_VIOLATION': 14}
  - CLAIM_VIOLATION code points (missing/extra, count): U+0131×9, U+0130×8, U+0069×8, U+0049×6, U+1E9E×3
- **java-temurin-21.0.13.1** `word.b`: {'CLAIM_VIOLATION': 382}
  - CLAIM_VIOLATION code points (missing/extra, count): U+0301×6, U+094D×6, U+033D×6, U+0744×6, U+1713×6, U+036D×6, U+05B8×3, U+0345×3
- **mrab-regex-2026.12.6-fullcase** `casefold.backref`: {'CLAIM_VIOLATION': 4}
- **mrab-regex-2026.12.6-fullcase** `casefold.class`: {'CLAIM_VIOLATION': 5}
  - CLAIM_VIOLATION code points (missing/extra, count): U+0130×2, U+0131×1, U+0069×1, U+0049×1
- **mrab-regex-2026.12.6-fullcase** `casefold.literal`: {'CLAIM_VIOLATION': 15}
  - CLAIM_VIOLATION code points (missing/extra, count): U+0069×8, U+0131×4, U+0130×4, U+0049×3
- **mrab-regex-2026.12.6-fullcase** `casefold.multichar`: {'CLAIM_VIOLATION': 1}
  - CLAIM_VIOLATION code points (missing/extra, count): U+0130×1
- **mrab-regex-2026.12.6** `casefold.backref`: {'CLAIM_VIOLATION': 3}
- **mrab-regex-2026.12.6** `casefold.class`: {'CLAIM_VIOLATION': 5}
  - CLAIM_VIOLATION code points (missing/extra, count): U+0130×2, U+0131×1, U+0069×1, U+0049×1
- **mrab-regex-2026.12.6** `casefold.literal`: {'CLAIM_VIOLATION': 15}
  - CLAIM_VIOLATION code points (missing/extra, count): U+0069×8, U+0131×4, U+0130×4, U+0049×3
- **oniguruma-6.9.10** `word.w`: {'CLAIM_VIOLATION': 5}
  - CLAIM_VIOLATION code points (missing/extra, count): U+09F4×1, U+09F9×1, U+0B72×1, U+0B77×1, U+0BF0×1, U+0BF2×1, U+0C78×1, U+0C7E×1
- **python-regex** `casefold.backref`: {'CLAIM_VIOLATION': 3}
- **python-regex** `casefold.class`: {'CLAIM_VIOLATION': 5}
  - CLAIM_VIOLATION code points (missing/extra, count): U+0130×2, U+0131×1, U+0069×1, U+0049×1
- **python-regex** `casefold.literal`: {'CLAIM_VIOLATION': 15}
  - CLAIM_VIOLATION code points (missing/extra, count): U+0069×8, U+0131×4, U+0130×4, U+0049×3

## Cross-engine splits: 531 (first 30)

- `a/fm/L/10400` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/10405` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/1041A` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/1041F` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/105A1` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/105C0` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/10787` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/108F2` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/10B35` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/10C8E` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/10C90` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/10CDA` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/10CE7` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/1130F` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/11330` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/118A1` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/118C6` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/11FB0` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/13A3E` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/16E75` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/180A5` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/1D4B3` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/1EE21` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/1EE62` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/20000` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/2112A` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/2145F` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/21ADE` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/22564` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)
- `a/fm/L/24559` model=unicode re=`\p{L}` flags=['u']: pcre2-10.47-utf:67dbf8(PASS), go-regexp-1.26.5:67dbf8(PASS), fancy-regex-0.21.0:67dbf8(PASS), icu4c-78.3:67dbf8(PASS), re2-2025-11-05:67dbf8(PASS), dotnet-10.0.9-interp:6c756a(CLAIM_VIOLATION), v8-node-22.23.5-v:67dbf8(PASS), v8-node-22.23.5-u:67dbf8(PASS), dotnet-10.0.9-compiled:6c756a(CLAIM_VIOLATION), java-temurin-21.0.13.1:67dbf8(PASS), rust-regex-1.13.2:67dbf8(PASS), dotnet-10.0.9-nonbacktracking:6c756a(CLAIM_VIOLATION), pcre2-10.47-ucp:67dbf8(PASS)

Per-impl details: results/<impl>.jsonl (capped), results/<impl>.summary.json; claims: claims/claims.json.
Triage of every serious result (NEW / KNOWN / documented / false positive): findings/CLASSIFICATION.md and findings/<engine>.md; reproducers in findings/repro/; reclassification rules in driver/overrides.json.
