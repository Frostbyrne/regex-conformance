#!/bin/sh
# Builds the V8 / java.util.regex / .NET harnesses (PROTOCOL.md) with pinned versions:
#   Node.js 22.23.5 (V8 12.4.254.21-node.57, ICU 78.3, Unicode 17.0) official linux-x64 tarball -> vendor/node
#   Eclipse Temurin JDK 21.0.13.1+2 (Adoptium linux-x64 hotspot tarball)                   -> vendor/jdk
#   .NET 10: system SDK 10.0.301 / Microsoft.NETCore.App runtime 10.0.9 (asserted below; RollForward=LatestPatch)
# Unicode versions (probe: tests/probe_unicode.py, \p{Cn} on code points new in each UCD version):
#   V8 17.0.0 (all 17.0 additions assigned, all 18.0 unassigned); Java 21 15.0.0; .NET 10 16.0.0 (BMP only:
#   .NET matches UTF-16 code units, so astral code points never match a single \p{..}).
# Everything runs under nice -n 19 with one job. Download tarballs (vendor/dl) and .NET obj/bin are deleted at
# the end; vendor/node + vendor/jdk (~550 MB) stay.
set -eu
cd "$(dirname "$0")"
N="nice -n 19"
NODE_VER=v22.23.5
NODE_SHA_PIN=cdeb8670a0c81f51b4dc4ac61919f9b1ad917b304bf8221eb939570663d240f8
JDK_URL='https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/OpenJDK21U-jdk_x64_linux_hotspot_21.0.13.1_2.tar.gz'
JDK_SHA=bb8a93f9ae6e7a693b2b721e85dbeff26ae1a77447985a8d7afcdd9c7cf6222e
DOTNET_SDK=10.0.301
DOTNET_RT=10.0.9

mkdir -p vendor/dl
if [ ! -x vendor/node/bin/node ]; then
  $N curl -sSL -o vendor/dl/node.tar.xz https://nodejs.org/dist/$NODE_VER/node-$NODE_VER-linux-x64.tar.xz
  echo "$NODE_SHA_PIN  vendor/dl/node.tar.xz" | sha256sum -c -
  mkdir -p vendor/node && $N tar -xJf vendor/dl/node.tar.xz -C vendor/node --strip-components=1
fi
if [ ! -x vendor/jdk/bin/java ]; then
  $N curl -sSL -o vendor/dl/jdk21.tar.gz "$JDK_URL"
  echo "$JDK_SHA  vendor/dl/jdk21.tar.gz" | sha256sum -c -
  mkdir -p vendor/jdk && $N tar -xzf vendor/dl/jdk21.tar.gz -C vendor/jdk --strip-components=1
fi
rm -rf vendor/dl

test "$(vendor/node/bin/node -p 'process.versions.node+" "+process.versions.v8+" "+process.versions.unicode')" = "22.23.5 12.4.254.21-node.57 17.0"
vendor/jdk/bin/java -version 2>&1 | grep -q 'Temurin-21.0.13.1+2'

# Java
rm -rf java/build && mkdir -p java/build
$N vendor/jdk/bin/javac -J-XX:ActiveProcessorCount=1 -encoding UTF-8 -d java/build java/RxJava.java

# .NET
test "$(dotnet --version)" = "$DOTNET_SDK"
dotnet --list-runtimes | grep -q "Microsoft.NETCore.App $DOTNET_RT "
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1
(cd dotnet && rm -rf out && $N dotnet publish -c Release -o out -m:1 --nologo -v q && rm -rf bin obj)

# smoke tests
for k in u v; do vendor/node/bin/node js/harness.js $k < tests/smoke_js_$k.jsonl; done
vendor/jdk/bin/java -XX:ActiveProcessorCount=1 -XX:+UseSerialGC -cp java/build RxJava < tests/smoke_js_u.jsonl
for w in interp compiled nonbacktracking; do dotnet/out/RxDotnet $w < tests/smoke_js_u.jsonl; done
