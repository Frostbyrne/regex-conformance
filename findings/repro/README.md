# Reproducers (public APIs only)

All commands run from `~/regex-conformance`. Pinned engines are the ones the harnesses use; "latest" checks are noted.

| file | engine | status | command |
|---|---|---|---|
| `rust/fancy_backref_casei/` | fancy-regex 0.21.0 (latest on crates.io, 2026-12-03; main @958f15b8 has the same code) | NEW | `cd findings/repro/rust/fancy_backref_casei && CARGO_TARGET_DIR=/tmp/fbc nice -n 19 cargo run --release -j1` |
| `java/JavaRangeKelvinRepro.java` | java.util.regex, Temurin 21.0.13.1 and 27.0.1.1 (latest GA) | NEW | `J=harness/js-jvm-dotnet/vendor/jdk/bin; $J/javac -d /tmp/jc findings/repro/java/JavaRangeKelvinRepro.java && $J/java -cp /tmp/jc JavaRangeKelvinRepro` |
| `java/JavaCaseRepro.java` | java.util.regex | A*: NEW (I/ı/İ, likely by design); B*: KNOWN, fixed in JDK 26 (JDK-8365675); C*: same as JavaRangeKelvinRepro | same pattern |
| `java/JavaBoundRepro.java` | java.util.regex | KNOWN (JDK-8384137, JDK-8384082, JDK-8179668) | same pattern |
| `c/icu_space.c` | ICU4C 78.3 (doc + code on ICU main unchanged) | NEW (documentation) | `cc findings/repro/c/icu_space.c $(pkg-config --cflags --libs icu-i18n icu-uc) -o /tmp/icu_space && /tmp/icu_space` |
| `c/onig_word.c` | Oniguruma 6.9.10 (last release; repo archived 2025-04) | NEW (documentation), not fileable | `D=harness/c-engines/deps; cc findings/repro/c/onig_word.c -I$D/include $D/lib/libonig.a -o /tmp/onig_word && /tmp/onig_word` |
| `python/mrab_regex_dotted_i.py` | mrab-regex 2026.12.2 (module version of dist 2026.12.6) | KNOWN (#178, by design) | `harness/rust-go-py/.venv/bin/python -I findings/repro/python/mrab_regex_dotted_i.py` |

`findings/tools/fullscan.py <impl> <pattern> <ucd-ver>` runs a single class over all 1,112,062 scalar values through a
registered harness and compares with every `w_*` model in `oracle/models.py` (used for the Oniguruma `\w` finding).
