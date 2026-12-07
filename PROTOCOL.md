# Harness protocol

A harness is an executable that serves ONE engine (selected by argv). It reads JSON lines from stdin and writes
one JSON line per request to stdout, flushing after each line. It must never crash on a bad pattern.

    {"op":"info"}  ->  {"impl":"<engine + exact version + 'Unicode X.Y.Z' if known>","flags":[supported flag names]}
    {"op":"match","cases":[{"re":..,"flags":[..],"s":..,"mode":"search"|"fullmatch"|"findall"}, ...]}
                   ->  {"r":[ {"m":[[start,end],...],"groups":[[s,e]|null,...]} | "err:<message>", ... ]}

* Offsets are Unicode code point offsets (convert from UTF-8 bytes / UTF-16 units).
* `m`: search/fullmatch -> zero or one span; findall -> every non-overlapping match, scanning left to right
  (after an empty match advance by one code point; the corpus avoids empty-matchable findall patterns).
* `groups`: capture groups 1..n of the FIRST match (`null` for a group that did not participate); `[]` if no match.
* Errors: `err:compile:<msg>`, `err:runtime:<msg>`, `err:timeout` (if the harness enforces its own match limit),
  `err:unsupported flag <f>`. The driver treats anything else starting with `err:` as a compile rejection.
* Batches hold up to ~5000 cases / ~2 MB. The driver kills (only) the harness process group it started on
  timeout or crash and bisects the batch to find the guilty case (TIMEOUT / CRASH).

## Flag vocabulary

The case's `flags` list says exactly which options to enable. A harness lists in `info.flags` only flags it
implements; the driver does not send cases needing other flags (they are counted as SKIP).

| flag | meaning |
|---|---|
| `i` `m` `s` `x` | case-insensitive, multiline (^/$ at lines), dotall, extended |
| `u` | the engine's Unicode mode: JS `u`; PCRE2_UTF; Java UNICODE_CASE; Oniguruma UTF-8 encoding. Engines that are always Unicode/UTF-16 (Go, RE2 UTF-8, Rust, Python, .NET, ICU) accept it as a no-op |
| `v` | JS UnicodeSets mode (sent instead of `u`) |
| `ucp` | PCRE2_UCP |
| `ucc` | Java UNICODE_CHARACTER_CLASS |
| `turkic` | PCRE2_EXTRA_TURKISH_CASING |
| `caseless_restrict` | PCRE2_EXTRA_CASELESS_RESTRICT |
| `ext_class` | PCRE2_ALT_EXTENDED_CLASS (UTS#18 set operators in [...]) |
| `nl_any` | PCRE2 newline convention ANY (compile context) |
| `crlf` | Rust CRLF mode `(?R)` |
| `unixlines` | Java UNIX_LINES / ICU UREGEX_UNIX_LINES |
| `anynewline` | .NET RegexOptions.AnyNewLine (.NET 11+) |
| `culture_invariant` | .NET RegexOptions.CultureInvariant |
| `ecma` | .NET RegexOptions.ECMAScript |
| `uword` | ICU UREGEX_UWORD / Python regex WORD |
| `fullcase` | Python regex FULLCASE |
| `v1` | Python regex VERSION1 |
| `ascii` | Python re.ASCII / regex.ASCII |

## Registration

`harness/<dir>/impls.json`:

    {"impls": [{"name": "pcre2-10.47", "engine": "pcre2", "cmd": ["./pcre2_harness"],
                "unicode_version": "16.0.0", "pinned": {"pcre2": "10.47"}}]}

* `engine` is the key into `claims/claims.json` (`pcre2 re2 go rust python_re python_regex js_v8 java dotnet icu oniguruma`).
* `cmd` runs with cwd = `harness/<dir>`; the driver prefixes `nice -n 19` (and `taskset -c N` with `--cpu N`).
* `unicode_version` (optional) selects the UCD version the engine is judged against; if absent the driver parses
  `Unicode X.Y[.Z]` from `info.impl`. Expectations exist for every version under `data/ucd/`.
* `harness/<dir>/build.sh` builds the harness with pinned versions.
