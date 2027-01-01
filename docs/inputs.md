# Obtaining device inputs

Use files you are authorized to access. Keep every dump and generated file
outside the public repositories. The project does not host firmware, keys or
the private vendor checkout.

The default Mali build uses 6,106 destinations from the ColorOS mapping
and 19 from the [supplemental recipe](recovery.md). It also derives six
board inputs from platform sources, kernel headers and ColorOS. You can
prepare all inputs without a previous Android build. A matching A317r4
image is an alternative source for the 19 supplemental entries only.
See the [Mali mapping](../mali-inputs.tsv) and [submission checklist](submission.md).

The scripts require a case-sensitive Linux filesystem, Python 3.11+, patchelf
0.18.0, DTC 1.7.2 with fdtput and fdtoverlay, cpp, GNU patch, binutils,
ImageMagick 6, xxd and JDK 17 with Java source-file execution. Other tool
versions may change the bytes. Use the versions above if a converted file
fails validation. Never change a pinned digest to work around a mismatch.

## 1. Prepare read-only inputs

Use absolute paths. See [exact supplier revisions](recovery.md).
The optional [four-file cache](vendor.md#acquire-the-four-external-files)
supplies IMS_APK and AGATE_VENDOR without a full vendor checkout.

| Variable | Contents |
| --- | --- |
| STOCK | Extracted PEYM00_13.1.0.254(CN01) partitions under system/, system_ext/, vendor/ and odm/. The OTA identifier is PEYM00_11.F.31_2310_202604021750. |
| IMS_APK | The SDK 31 ImsService.apk before platform signing. |
| AGATE_VENDOR | The agate proprietary/vendor directory with the three pinned r49p1 files. |
| LINEAGE_FILES | Optional replacement for IMS_APK and AGATE_VENDOR. Extracted A317r4 system/, vendor/ and odm/ files plus one of boot.img, recovery.img or BOOT/dtb. Alternatively set this variable to the matching target-files ZIP. For the signed full OTA use [extract-ota.py](ota-inputs.md) first. |

An unpacked system partition may contain a second system directory. Align
the layout with the paths printed by the following commands. No device
access is needed. From the parent of the five repository checkouts, run
the following before syncing Android. The check reads 6,076 unique stock
paths plus the four external files. It does not invoke the build tools.

```bash
D="$PWD/android_device_oplus_ossi"
LOS="$WORK/los/lineage-24"
python3 "$D/extract-files.py" stock --with-compat --with-hal --list
inputs=(--stock "$STOCK" --ims-apk "$IMS_APK" --agate-vendor "$AGATE_VENDOR")
python3 "$D/extract-files.py" install "$LOS" "${inputs[@]}" --check-sources
```

If a source system is already running on an authorized PEYM00, the following
optional commands read its selected files using Android ADB and toybox tar.
Each example needs the corresponding system. An existing local dump works
without connecting a phone. Run these commands only for the inputs you lack,
using a new output directory and the serial reported by `adb devices`.

```bash
python3 "$D/extract-files.py" stock --with-compat --with-hal --serial "$STOCK_SERIAL" --output "$STOCK"
# Only for the optional A317r4 route
python3 "$D/extract-files.py" lineage --serial "$LINEAGE_SERIAL" --output "$LINEAGE_FILES"
```

Use both stock flags for a fresh build. `--with-compat` adds ten paths
to the basic 6,065 and `--with-hal` adds SystemUI for the fingerprint
graphic. For the A317r4 route only, you can omit `--with-compat`.

The collector checks project 21061, uses the current shell permissions, and
requests only listed read-only files. It does not read /data, dump raw
partitions, request root, reboot or flash. If the phone denies access, use
an offline partition dump. The stream reader has been tested with local
archives. Live extraction over ADB still needs hardware validation.

For the optional Lineage dump, place your matching A317r4 boot.img or Lineage recovery.img alongside
system/, vendor/ and odm/ after ADB extraction. The device tree is recovered
from its MediaTek DTB table. A stock or TWRP recovery image will not supply
this table. The helper checks its digest before running DTC.

## 2. Check and install the Mali inputs

Follow [BUILD.md](https://github.com/dingdang66686/android_manifest_ossi/blob/lineage-24.0/BUILD.md)
through workspace assembly. Run the installer from the sibling device
checkout, using the `inputs` array above. To use a previous system instead,
set `inputs=(--stock "$STOCK" --lineage "$LINEAGE_FILES")`. The installation
needs about 3.3 GiB. The optional dry run performs the full conversions,
including DT compilation and D8, in scratch space.

```bash
export OSSI_GPU=mali
python3 "$D/extract-files.py" install "$LOS" "${inputs[@]}"
python3 "$D/restore-inputs.py" "$LOS" --mali --verify
python3 "$WORK/scripts/ossi-ack/prepare-board.py" "$LOS" --verify
```

Expect 6,125 destinations. ColorOS supplies 6,086 direct copies and 20
ELF adjustments with original and final hashes. The other 19 consist of
16 copies, one converted board DTS and two IMS archives. The service APK
uses the same unsigned layout whether supplied directly or recovered
from a signed image. Android signs it during the build. The installer
checks [inputs.tsv](../inputs.tsv) and rejects conflicting files or
executable bits. Board preparation checks six further files before Soong
starts. These stay in `device/oplus/ossi/board/derived/` in the build tree.

[proprietary-files.txt](../proprietary-files.txt) lists the raw stock paths.
Check it with `python3 extract-files.py stock --proprietary-list | cmp - proprietary-files.txt`
in the device checkout. Our custom extractor uses [inputs.tsv](../inputs.tsv)
for destination mapping, permissions and hashes. It checks the four vendor
rule templates from the paired manifest, installs missing rules and rejects
conflicting edits. Keep both checkouts alongside each other.

## 3. Maintain the complete input set

The default full profile verifies 6,145 files and requires the pinned private
checkout or the 39-file supplement. Panfrost requires this profile.
The [vendor revision](../vendor-revision) applies to the private Git checkout.
These inputs contain final file contents, including ELF adjustments.
For either full-profile method, run the following after assembly. You
still need the ColorOS board inputs including SystemUI.

```bash
python3 "$D/setup-makefiles.py" --target "$LOS"
python3 "$WORK/scripts/ossi-ack/prepare-board.py" "$LOS" --stock "$STOCK"
```

Then choose the matching private checkout or the supplement below.
For a Mali-only restore from the private checkout, add `--mali` to both
commands. The 24 archive-only entries stay out of both profiles. Local
repository metadata is never installed into Android.

```bash
python3 "$D/restore-inputs.py" "$LOS" --vendor-repo "$VENDOR_REPO"
python3 "$D/restore-inputs.py" "$LOS" --verify
```

An existing full checkout can export a supplement for use with ColorOS
partitions. This path also preserves the 6,145-file check.

```bash
python3 "$D/restore-inputs.py" "$EXTRA" --save-from "$EXISTING_LOS"
python3 "$D/restore-inputs.py" "$LOS" --stock "$STOCK" --supplement "$EXTRA"
python3 "$D/restore-inputs.py" "$LOS" --verify
```

The Mali profile excludes six Mesa libraries, twelve superseded development
inputs and two duplicate Trustonic init files. The board provides both init
files from rootdir/etc. The vendor templates omit the duplicate rules.
Use a fresh staging tree or reconcile old files before reusing a build output.

Only run the graph check after generating a Mali build. The Python tests
run independently.

```bash
bash "$D/tools/check-mali-graph.sh" "$LOS/out"
python3 -B -m unittest discover -s "$D/tests"
```

Static reconstruction verified 6,123 of 6,125 destinations. The board DTS
and IMS interface JAR still need their generation tools. A fresh build and
runtime checks remain pending.
