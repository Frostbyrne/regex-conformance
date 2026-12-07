#!/bin/sh
# Fetch UCD.zip for each Unicode version into data/ucd/<ver>/ and extract the files the oracle needs.
# Usage: data/fetch_ucd.sh [versions...]   (default: latest + every version an engine reports)
set -eu
cd "$(dirname "$0")"
VERS="${*:-15.0.0 15.1.0 16.0.0 17.0.0 18.0.0}"
for v in $VERS; do
  d=ucd/$v; mkdir -p "$d"
  [ -f "$d/UCD.zip" ] || nice -n 19 curl -sSf -o "$d/UCD.zip" "https://www.unicode.org/Public/$v/ucd/UCD.zip"
  (cd "$d" && sha256sum UCD.zip > UCD.zip.sha256 && unzip -qo UCD.zip UnicodeData.txt CaseFolding.txt SpecialCasing.txt \
     Scripts.txt ScriptExtensions.txt PropList.txt DerivedCoreProperties.txt PropertyValueAliases.txt PropertyAliases.txt \
     emoji/emoji-data.txt auxiliary/WordBreakProperty.txt ReadMe.txt)
  echo "$v ok"
done
