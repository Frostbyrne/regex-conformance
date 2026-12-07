#!/bin/sh
# Builds ./c_engines_harness serving PCRE2 / Oniguruma / ICU4C / RE2 (engine chosen by argv[1]).
#   PCRE2 10.47      built from the pinned release tarball (static, 8-bit, JIT disabled, -j1)
#   Oniguruma 6.9.10 built from the pinned release tarball (static, -j1)
#   ICU4C 78.3       system libicu (headers present); version asserted below
#   RE2 2025-11-05   system libre2 (+abseil); version asserted below
# Everything is built under nice -n 19 with one job. Build tree (build/) is deleted at the end.
set -eu
cd "$(dirname "$0")"
HERE=$(pwd)
PCRE2_VER=10.47
PCRE2_SHA=47fe8c99461250d42f89e6e8fdaeba9da057855d06eb7fc08d9ca03fd08d7bc7
ONIG_VER=6.9.10
ONIG_SHA=2a5cfc5ae259e4e97f86b68dfffc152cdaffe94e2060b770cb827238d769fc05
ICU_VER=78.3
RE2_VER=2025-11-05            # pkg-config reports 11.0.0 (soname); Arch package re2 2:2025.11.05
RE2_PC=11.0.0
RE2_UNICODE=15.1.0            # RE2 has no API for this; determined by probe (tests/extra.jsonl #10-12):
                              # \p{L} matches U+2EBF0 (new in 15.1), \p{Lu} rejects U+1C89 (new in 16.0)
ONIG_UNICODE=16.0.0           # src/unicode_property_data.c: UNICODE_PROPERTY_VERSION 160000

N="nice -n 19"
mkdir -p dl build deps
[ -f dl/pcre2-$PCRE2_VER.tar.bz2 ] || curl -sSL -o dl/pcre2-$PCRE2_VER.tar.bz2 \
  https://github.com/PCRE2Project/pcre2/releases/download/pcre2-$PCRE2_VER/pcre2-$PCRE2_VER.tar.bz2
[ -f dl/onig-$ONIG_VER.tar.gz ] || curl -sSL -o dl/onig-$ONIG_VER.tar.gz \
  https://github.com/kkos/oniguruma/releases/download/v$ONIG_VER/onig-$ONIG_VER.tar.gz
echo "$PCRE2_SHA  dl/pcre2-$PCRE2_VER.tar.bz2" | sha256sum -c -
echo "$ONIG_SHA  dl/onig-$ONIG_VER.tar.gz" | sha256sum -c -

if [ ! -f deps/lib/libpcre2-8.a ]; then
  (cd build && tar xjf ../dl/pcre2-$PCRE2_VER.tar.bz2 && cd pcre2-$PCRE2_VER &&
   $N ./configure -q --prefix="$HERE/deps" --disable-shared --enable-static --disable-jit --enable-unicode \
     --disable-pcre2grep-libz --disable-pcre2grep-libbz2 CFLAGS="-O2 -fPIC" >/dev/null &&
   $N make -j1 -s >/dev/null && make -s install >/dev/null)
fi
if [ ! -f deps/lib/libonig.a ]; then
  (cd build && tar xzf ../dl/onig-$ONIG_VER.tar.gz && cd onig-$ONIG_VER &&
   $N ./configure -q --prefix="$HERE/deps" --disable-shared --enable-static CFLAGS="-O2 -fPIC" >/dev/null &&
   $N make -j1 -s >/dev/null && make -s install >/dev/null)
fi

got=$(pkg-config --modversion icu-i18n); [ "$got" = "$ICU_VER" ] || { echo "ICU $got != pinned $ICU_VER" >&2; exit 1; }
got=$(pkg-config --modversion re2);      [ "$got" = "$RE2_PC" ]  || { echo "RE2 pc $got != pinned $RE2_PC" >&2; exit 1; }

$N g++ -O2 -std=c++17 -Wall -Ideps/include \
  -DRE2_PINNED_VERSION="\"$RE2_VER\"" -DRE2_UNICODE_VERSION="\"$RE2_UNICODE\"" -DONIG_UNICODE_VERSION="\"$ONIG_UNICODE\"" \
  harness.cc -o c_engines_harness deps/lib/libpcre2-8.a deps/lib/libonig.a \
  $(pkg-config --cflags --libs re2 icu-i18n icu-uc)
rm -rf build

for e in pcre2-utf pcre2-ucp onig icu re2; do echo '{"op":"info"}' | ./c_engines_harness $e; done
