# Obtaining device inputs

Use files you are authorized to access. Keep every dump and generated file
outside the public repositories. The project does not host firmware, keys or
the private vendor checkout.

ColorOS provides 6,106 destinations for the default Mali build.
The remaining 26 require a matching A317r4 installation, target-files,
a [verified OTA](ota-inputs.md) or [alternative sources](recovery.md).
Stock alone cannot provide them. See the [Mali mapping](../mali-inputs.tsv)
and [submission checklist](submission.md) before attempting a fresh build.

The scripts require a case-sensitive Linux filesystem, Python 3.11+, patchelf
0.18.0, DTC 1.7.2 and a JDK 17 with Java source-file execution. Other tool
versions may change the bytes. Use the versions above if a converted file
fails validation. Never change a pinned digest to work around a mismatch.

## 1. Prepare read-only inputs

Use these two independent directory layouts. The names below are relative
to the directories named by the shell variables.

| Variable | Contents |
| --- | --- |
| STOCK | Extracted PEYM00_13.1.0.254(CN01) partitions under system/, system_ext/, vendor/ and odm/. The OTA identifier is PEYM00_11.F.31_2310_202604021750. |
| LINEAGE_FILES | Extracted A317r4 system/, vendor/ and odm/ files plus one of boot.img, recovery.img or BOOT/dtb. Alternatively set this variable to the matching target-files ZIP. For the signed full OTA use [extract-ota.py](ota-inputs.md) first. |

An unpacked system partition may contain a second system directory. Align
the layout with the paths printed by the following commands. No device
access is needed to list the 6,065 unique ColorOS files and the 25 Lineage
files in the mounted partitions.

```bash
D="$PWD/android_device_oplus_ossi"
python3 "$D/extract-files.py" stock --list
python3 "$D/extract-files.py" lineage --list
```

If a source system is already running on an authorized PEYM00, the following
optional commands read its selected files using Android ADB and toybox tar.
Each example needs the corresponding system. An existing local dump works
without connecting a phone. Run these commands only for the inputs you lack,
using a new output directory and the serial reported by `adb devices`.

```bash
python3 "$D/extract-files.py" stock --with-hal --serial "$STOCK_SERIAL" --output "$STOCK"
python3 "$D/extract-files.py" lineage --serial "$LINEAGE_SERIAL" --output "$LINEAGE_FILES"
```

The optional `--with-hal` adds the ColorOS SystemUI APK used to rebuild the
hardware composer. The HWC recipe verifies the pressed fingerprint graphic.
Omit that flag if you only need the 6,065 standard stock paths.

The collector checks project 21061, uses the current shell permissions, and
requests only listed read-only files. It does not read /data, dump raw
partitions, request root, reboot or flash. If the phone denies access, use
an offline partition dump. The stream reader has been tested with local
archives. Live extraction over ADB still needs hardware validation.

Place your matching A317r4 boot.img or Lineage recovery.img alongside
system/, vendor/ and odm/ after ADB extraction. The device tree is recovered
from its MediaTek DTB table. A stock or TWRP recovery image will not supply
this table. The helper checks its digest before running DTC.

## 2. Check and install the Mali inputs

From the directory containing the sibling source repositories, begin with
a dry run. It checks all source hashes and conversions in a temporary
directory. The final installation needs about 3.3 GiB. Do the installation
after `prepare.py install` from the [manifest instructions](https://github.com/dingdang66686/android_manifest_ossi).
That installer needs fresh device and vendor directories.

```bash
D="$PWD/android_device_oplus_ossi"
LOS="$WORK/los/lineage-24"
export OSSI_GPU=mali
python3 "$D/extract-files.py" install "$LOS" --stock "$STOCK" --lineage "$LINEAGE_FILES" --dry-run
python3 "$D/extract-files.py" install "$LOS" --stock "$STOCK" --lineage "$LINEAGE_FILES"
python3 "$D/restore-inputs.py" "$LOS" --mali --verify
```

The expected result is 6,132 verified files. Of the ColorOS files, 6,086 are
direct copies and 20 have pinned original and post-patchelf hashes. Of the
Lineage extras, 23 are exact copies, one is the board DTS, and two are IMS
archives. The helpers restore the unsigned input layout from the installed
IMS dex and resources. Android signs the APK during the build. All results
must match the same SHA-256 values in [inputs.tsv](../inputs.tsv). Existing
destinations with a different hash or executable bits stop the install.

[proprietary-files.txt](../proprietary-files.txt) lists the raw stock paths.
Check it with `python3 extract-files.py stock --proprietary-list | cmp - proprietary-files.txt`
in the device checkout. Our custom extractor uses [inputs.tsv](../inputs.tsv)
for destination mapping, permissions and hashes. It checks the four vendor
rule templates from the paired manifest, installs missing rules and rejects
conflicting edits. Keep both checkouts alongside each other.

## 3. Maintain the complete input set

The default full profile verifies 6,152 files and requires the pinned private
checkout or the 46-file supplement. Panfrost requires this profile.
The [vendor revision](../vendor-revision) applies to the private Git checkout.
These inputs contain final file contents, including ELF adjustments.

```bash
python3 "$D/restore-inputs.py" "$LOS" --vendor-repo "$VENDOR_REPO"
python3 "$D/restore-inputs.py" "$LOS" --verify
```

An existing full checkout can export a supplement for use with ColorOS
partitions. This path also preserves the 6,152-file check.

```bash
python3 "$D/restore-inputs.py" "$EXTRA" --save-from "$EXISTING_LOS"
python3 "$D/restore-inputs.py" "$LOS" --stock "$STOCK" --supplement "$EXTRA"
python3 "$D/restore-inputs.py" "$LOS" --verify
```

The Mali profile excludes six Mesa libraries, twelve superseded development
inputs and two duplicate Trustonic init files. The board provides both init
files from rootdir/etc. The vendor templates omit the duplicate rules.
Use a fresh staging tree or reconcile old files before reusing a build output.

```bash
bash "$D/tools/check-mali-graph.sh" "$LOS/out"
python3 -B -m unittest discover -s "$D/tests"
```

The new input set passed local dry runs. A fresh build and Android
runtime checks remain pending.
