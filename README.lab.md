# regex-conformance

Unicode conformance of regex engines, judged against (1) expectations derived from the Unicode Character Database
and UTS#18 and (2) what each engine's OWN documentation claims.

## Layout

    data/fetch_ucd.sh            fetch UCD.zip (+sha256) for 15.0.0 15.1.0 16.0.0 17.0.0 18.0.0 into data/ucd/<ver>/
    oracle/ucd.py                UCD loader (UnicodeData, Scripts, ScriptExtensions, PropList, DerivedCoreProperties,
                                 emoji-data, CaseFolding, PropertyValueAliases)
    oracle/models.py             documented per-engine models (\w \s \d sets, line-terminator sets)
    oracle/expect.py             expectation oracle + corpus generator  -> corpus/<family>.jsonl, corpus/MANIFEST.json
    claims/build_claims.py       claim table; verifies every quote against claims/docs/ -> claims/claims.json
    claims/docs/                 cached copies of the engines' documentation (quote sources)
    driver/run.py                runs harness/*/impls.json over the corpus, judges, writes results/
    harness/<dir>/               one dir per harness: impls.json + build.sh (+ sources)   (see PROTOCOL.md)
    harness/python-selftest/     CPython re + mrab regex 2026.12.2 (venv) self-test harness
    results/                     <impl>.jsonl, <impl>.summary.json, <impl>.digest.jsonl.gz, cross_engine.jsonl,
                                 matrix.json, SUMMARY.md

## Commands

    data/fetch_ucd.sh                                   # once (57 MB)
    python3 -I oracle/expect.py                         # regenerate corpus (~95 s, 1 core)
    python3 -I claims/build_claims.py                   # rebuild + verify claims.json
    harness/python-selftest/build.sh
    python3 -I driver/run.py                            # all registered impls
    python3 -I driver/run.py --impl python-regex --families b_casefold,c_word --cpu 3
    python3 -I driver/run.py --summary-only             # recompute cross-engine splits + SUMMARY.md

## Judging

Per case the driver picks the engine's applicable claim (`claims.json`, most specific `when` flags) for the
case's `claim_key`, giving a model (`unicode`, `ascii`, `full`, `turkic`, `lf`, `java`, `js`, `pcre2_ucp`, ...).
The corpus stores the expected result for every modelled behaviour (`models`, `alt_expected`), and the
expectation for each older UCD version (`alt_expected["ucd:<ver>"]`) so an engine is judged against the
Unicode version it reports.

* CLAIM_VIOLATION — result differs from the model the engine EXPLICITLY documents (serious).
* COMPILE_REJECT — pattern uses only syntax the engine documents as supported, yet fails to compile.
* DIALECT_DIFF — differs from UCD/UTS#18 but no documented claim is broken (documented dialect, unclaimed
  behaviour, undocumented/unsupported syntax, inferred claim); `doc_conflict` marks engines claiming UTS#18
  Level 1 while documenting a non-Level-1 dialect.
* CROSS_ENGINE_SPLIT — engines claiming the same model give different results (results/cross_engine.jsonl).
* KNOWN-ELSEWHERE — `\w`-dependent cases (`\w`, `\b`, `\B`) for PCRE2 and CPython re: recorded in the matrix,
  not reported (already reported by another project).
* ERROR / CRASH / TIMEOUT — harness-level failures, bisected to single cases. SKIP — needs an unoffered flag.
* UNJUDGED — no UCD truth and no documented model (e.g. non-multiline `$`, `\p{Lu}` under /i for most engines).

## Families (corpus/)

a_props (GC short/long/gc=/Is, \P, [^\p], scripts bare/sc=/Script=/Is, scx, binary props; findall over a
stratified 21,721-code-point sample incl. every GC/script/scx/property boundary in all 5 UCD versions, plus single-char
fullmatch) · b_casefold (every code point in a simple/full/Turkic folding relation; multi-char folds; crafted ß/ſ/K/Σ/İ/
titlecase/Cherokee/Georgian/Deseret; /i classes and ranges; \p{Lu} under /i; backreferences) · c_word (\w over the
sample; \b./.\b/\B. over crafted and random texts; RL1.4 vs Annex C) · d_newline (. .+ ^ $ with/without m/s over
LF CR CRLF NEL LS PS VT FF) · e_space · f_digit · g_backtrack (possessive/atomic) · h_astral · i_setops (UTS#18 RL1.3).

## Integration notes (2026-12-07)

* `driver/overrides.json`: these rules reclassify CLAIM_VIOLATION or COMPILE_REJECT results as DIALECT_DIFF when triage
  showed the behaviour is documented, or the claims table had a modelling gap. Each rule carries its reason. Rules never touch
  PASS results.
* Driver glue in `driver/run.py`:
  * `IMPLICIT_FLAGS`: pcre2-ucp → `ucp`; mrab-regex fullcase → `fullcase`.
  * The JS `v` impl receives `u` cases with `u` replaced by `v`.
  * `ENGINE_CLAIM_FALLBACK`: fancy_regex inherits the rust claims.
  * Per-version model expectations (`<model>@ucd:<ver>`).
  * Cross-engine splits only compare engines that use the same expectation.
* Triage: `findings/CLASSIFICATION.md`, `findings/<engine>.md`, `findings/repro/` (public-API reproducers),
  `findings/tools/fullscan.py`.
