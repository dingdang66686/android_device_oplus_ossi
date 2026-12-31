#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Check the generated PEYM00 Kati / Soong Ninja files before changing the Mali profile.
set -euo pipefail
export LC_ALL=C
device=$(cd "$(dirname "$0")/.." && pwd)
out=${1:?Usage: check-mali-graph.sh LINEAGE_OUT}
make="$out/build-lineage_ossi.ninja"
soong=("$out"/soong/build.lineage_ossi*.ninja)
test -s "$make"
test -s "$out/soong/build.lineage_ossi.ninja"
# The private versions of these two files are deliberately shadowed by the board.
for rc in tee.rc trustonic.rc; do
    grep -E -m1 "^build [^ ]*/vendor/etc/init/$rc: [^ ]+ device/oplus/ossi/rootdir/etc/$rc " "$make" >/dev/null
done
list=$(mktemp)
trap 'rm "$list"' EXIT
awk -F '\t' '$2 == "exclude" {print $1}' "$device/mali-inputs.tsv" > "$list"
test "$(wc -l < "$list")" -eq 20
# Kati lists shadowed copies in the compliance report and ignored-copy diagnostics.
# Fail on any other occurrence, including command inputs without declared edges.
{
    grep -hFf "$list" "$out"/build-lineage_ossi*.ninja "${soong[@]}" || test "$?" = 1
} | awk '
  /^ +rspfile_content = .*compliance-metadata\/lineage_ossi\/make_metadata.csv/ {next}
  /^ +command = .*product_copy_files_ignored.txt/ {next}
  {print "Review excluded Mali input in rule: " substr($0,1,160) > "/dev/stderr"; failed=1}
  END {exit failed}
'
echo "Checked Mali exclusions against Kati and ${#soong[@]} Soong graphs"
