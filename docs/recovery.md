# Recovering individual A317r4 inputs

Use the [normal extraction path](inputs.md) when you have the complete
A317r4 image set. The optional [recovery helper](../recover-extras.py)
can also assemble all 26 inputs from the local sources below.
This is useful when an old dump is incomplete or when checking the
provenance of a build. The helper does not download files or access a phone.

Keep all private files outside source control. Use authorized inputs only.
Run from the directory containing the device, hardware and kernel source
repositories. The helper calls tools in the sibling hardware repository.

## Choose available sources

| Flag | Count | Local input and operation |
| --- | ---: | --- |
| `--stock "$STOCK"` | 11 | PEYM00 ColorOS partitions. The [raw file list](../stock-compat.tsv) pins the original files by SHA-256. |
| `--ims-apk "$IMS_APK"` | 1 | Pinned SDK 31 APK from the [MT6893 vendor project](#ims-service-provenance) before platform signing. |
| `--r8 "$LOS/prebuilts/r8/r8.jar"` | 1 | In combination with `--stock`, extract the eight IMS interface classes from the stock Oplus framework using the pinned D8. |
| `--regdb "$LOS/external/wireless-regdb"` | 2 | The Lineage manifest's wireless-regdb project provides regulatory.db and its signature. Both are copied intact. |
| `--dtb "$WORK/board.dtb"` | 1 | Reconstruct the MediaTek table using the [kernel repository](https://github.com/dingdang66686/android_kernel_oplus_ossi/tree/lineage-24.0/board). Its digest and the decompiled board DTS must both match. |
| `--shim-from "$LOS"` | 1 | Rebuild the [open GPU compatibility shim](https://github.com/dingdang66686/android_hardware_oplus_ossi/tree/lineage-24.0/scripts/ossi-ack/graphics) with the existing Android intermediates. |
| `--hal-build "$WORK/tmp/ossi-ack"` | 6 | Five rebuilt board HALs and one generated TFA route. |
| `--agate-vendor "$AGATE_VENDOR"` | 3 | Your matching 64-bit r49p1 libraries in the layout below. Stock PEYM00 graphics libraries have different hashes. |

For the optional twelve ColorOS inputs, a complete extracted image needs no
extra step. When collecting over ADB instead, include `--with-compat` in
the stock command from [the extraction guide](inputs.md). This adds ten
new paths, including `system/framework/oplus-framework.jar`. The other two already occur in the ordinary list.
Use `--with-hal` as well for a hardware composer rebuild.

```bash
D="$PWD/android_device_oplus_ossi"
K="$PWD/android_kernel_oplus_ossi"
LOS="$WORK/los/lineage-24"
python3 "$D/extract-files.py" stock --with-compat --with-hal --list
```

The HAL and GPU shim commands need a previous Android build's generated
headers, runtime objects and shared libraries. Follow the
[hardware setup](https://github.com/dingdang66686/android_hardware_oplus_ossi/tree/lineage-24.0)
for toolchain versions and the kernel instructions for the board sources.
Run only the commands for the sources you have.

```bash
python3 "$K/board/assemble.py" "$WORK" --dtb "$WORK/board.dtb"
(cd "$WORK" && OSSI_STOCK="$STOCK" bash scripts/ossi-ack/rebuild-hals.sh --from-source)
```

For r49p1, the [agate source list](https://github.com/exerprjkt/android_device_xiaomi_agate/blob/94278c413520be33c777d3174b56258c6b36d5a5/proprietary-files.txt)
documents the driver family. The matching [vendor tree](https://github.com/exerprjkt/vendor_xiaomi_agate/tree/db7fa5e41426e34ad4175aa0cf4845b928afa2bc/proprietary/vendor)
is pinned to db7fa5e41426e34ad4175aa0cf4845b928afa2bc. Only three files
are needed. Point `AGATE_VENDOR` at the directory containing these
three relative paths, or omit the flag to source them from A317r4.

```text
lib64/egl/mt6893/libGLES_mali.so
lib64/hw/mt6893/vulkan.mali.so
lib64/libgpud.so
```

## Assemble and verify a new directory

Pass only the flags for source groups you have available. Omit
`--lineage` to prepare a partial directory and list everything still
needed. Supply `--lineage` to require a complete result. The helper fills
the remaining paths from an extracted A317r4 directory or its target-files
ZIP. Each run requires a new output directory. A failed hash check leaves
no new output and never falls back to another source.

```bash
python3 "$D/recover-extras.py" --output "$LINEAGE_FILES" \
    --stock "$STOCK" --r8 "$LOS/prebuilts/r8/r8.jar" --regdb "$LOS/external/wireless-regdb" \
    --dtb "$WORK/board.dtb" --shim-from "$LOS" \
    --hal-build "$WORK/tmp/ossi-ack" --agate-vendor "$AGATE_VENDOR" \
    --ims-apk "$IMS_APK"
python3 "$D/restore-inputs.py" "$LOS" --stock "$STOCK" \
    --mali --lineage "$LINEAGE_FILES" --dry-run
```

When all eight groups are supplied, the expected result is 26 verified
inputs. If only the IMS APK is available separately, use this command
with an authorized A317r4 dump or target-files ZIP for the remaining 25.

```bash
python3 "$D/recover-extras.py" --ims-apk "$IMS_APK" \
    --lineage "$REMAINING" --output "$LINEAGE_FILES"
```

All inputs are checked against [inputs.tsv](../inputs.tsv), including
converted representations. The board HALs and GPU shim need previous
Android build intermediates. A fresh platform checkout alone cannot
supply them.

## ColorOS transformations

The helper only edits scratch copies. It retains the original copyright
notice in occe_create.rc while converting its header to Android init
comments. The crypto engine directory, GameOpt interface declaration and
Keymaster logging directive use the syntax expected by this product. The
NFC manifest defers SIM secure element declarations to the existing SIM
manifests to prevent duplicate instances.

The compatibility step uses patchelf 0.18.0 to rename the two libbase
SONAMEs. For both libsf_cpupolicy libraries it reproduces an earlier
add/remove cycle to obtain the historical ELF layout. There is no extra
libprocessgroup_compat dependency in the result. The radio symbol fix
uses the existing hardware repository's libmtkutils script and symbol list.
Every output is checked before the private directory becomes available.

The 64-bit power HAL in A317r4 has a compatibility stub in
`libpowerhal_Init`. It returns zero without running the stock initializer.
The helper reproduces this behavior only on the exact PEYM00 input in
the list. Both the starting and final hashes are mandatory. The 32-bit
library stays unchanged. Stock power HAL initialization and its performance
hints need separate testing before this compatibility change can be removed.

The [IMS AIDL helper](../ims_aidl.py) checks the stock framework and D8
digests, selects the eight IImsRil and IImsRilInd interface classes, and
matches the original annotation order in the generated unsigned DEX.
Both the DEX and JAR must match the pinned inputs. The telephony service
APK and user data are never used to generate these classes.

## IMS service provenance

Use the [MT6893 SDK 31 APK](https://github.com/mt6893-development/proprietary_vendor_oplus_mt6893-common/blob/8fe449a1b6aad2b3c6db675c2131b590a7584cf3/proprietary/priv-app/ImsService/ImsService.apk)
from `mt6893-development/proprietary_vendor_oplus_mt6893-common` at
`8fe449a1b6aad2b3c6db675c2131b590a7584cf3`. Its Git blob ID matches
the A317r4 build input. Use only an authorized local copy. The repository
includes no copy of the APK.

| Field | Expected value |
| --- | --- |
| Package | `com.mediatek.ims` |
| Size | 4,549,548 bytes |
| Git blob | `7bcd4112bd6770cdedb2c6e3bd3275fdc4c4242e` |
| SHA-256 | `0b475affdb2e0947d5add1a9d2bd4475d0750a679477214bff508f410f259226` |

`--ims-apk` accepts the exact file before Android platform signing.
For an installed copy signed during a previous build, use `--lineage`.
The installer repacks the installed archive and checks the same digest.
Keep the existing platform certificate rule and the ColorOS IMS interface
libraries. The PEYM00 ColorOS 13.1 APK targets SDK 33 and differs from this input.

## TinyXML2 compatibility

The [ODM module](../compat/tinyxml2/Android.bp) builds both architectures
from the unmodified [AOSP Android 14 TinyXML2 9.0.0 sources](https://android.googlesource.com/platform/external/tinyxml2/+/ee96a3b2668fedaec341a91c75b41c441af6443c/).
Lee Thomason's original notices and the zlib license are preserved.
The header matches VNDK 33 and 34. The ABI check requires a 448-byte
`XMLDocument` on ARM and 776 bytes on ARM64. The platform version on
Android 17 uses 880 bytes on ARM64. Older vendor callers allocate the
object on their own stack, so using the larger constructor can overwrite
adjacent data. Android's platform library and public headers remain unchanged.

The source build replaces both legacy ODM binaries. Verify both dynamic
symbol tables and exercise display, audio and camera on a new build before
claiming runtime compatibility.
