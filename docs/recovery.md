# Recovering individual A317r4 inputs

Use the [normal extraction path](inputs.md) when you have the complete
A317r4 image set. The optional [recovery helper](../recover-extras.py)
can recreate parts of that input directory from other local sources.
This is useful when an old dump is incomplete or when checking the
provenance of a build. The helper does not download files or access a phone.

Keep all private files outside source control. Use authorized inputs only.
Run from the directory containing the device, hardware and kernel source
repositories. The helper calls tools in the sibling hardware repository.

## Choose available sources

| Flag | Count | Local input and operation |
| --- | ---: | --- |
| `--stock "$STOCK"` | 11 | PEYM00 ColorOS partitions. The [raw file list](../stock-compat.tsv) pins the original files by SHA-256. |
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
documents the driver family. Supply a private vendor directory with these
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
    --lineage "$REMAINING"
python3 "$D/restore-inputs.py" "$LOS" --stock "$STOCK" \
    --mali --lineage "$LINEAGE_FILES" --dry-run
```

With all seven source groups, `$REMAINING` still needs these three installed
files. Either uppercase or lowercase partition names work.

| A317r4 file | Why it is still required |
| --- | --- |
| `ODM/lib/libtinyxml2.so` | Exact 32-bit compatibility library from an earlier platform build |
| `ODM/lib64/libtinyxml2.so` | Matching 64-bit library |
| `SYSTEM/priv-app/ImsService/ImsService.apk` | Contains the adapted IMS service |

The helper validates the IMS archives and board table by applying the
same conversion used by restore-inputs.py and checking the result against
[inputs.tsv](../inputs.tsv). It keeps the original input format so the
normal installer can consume the directory unchanged. Successful
verification reports 6,149 inputs for Mali. The full private profile still
requires all 6,169 pinned files.

The local recovery test used the board assembler, a previous Android
out directory, the ColorOS dump, the wireless database, private r49p1
inputs and exactly the three A317r4 files above. The normal installer
verified all 6,149 files in dry-run mode. This check required existing
build intermediates. A clean Android build with these inputs remains
untested.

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

The required com.mediatek.ims APK targets SDK 31 and contains 2,043
classes. The SDK 33 APK from PEYM00 ColorOS 13.1 has 3,407 classes.
They are different services. The original supplier of the adapted APK
has not been independently established. Use only a matching, authorized
A317r4 input. Android signs the repackaged application with the platform key
when building the system.

## TinyXML2 compatibility

The two ODM libraries originate from a previous platform build. The
pinned Android tree also has TinyXML2 9 under
`prebuilts/vndk/v34/arm64/arch-{arm,arm64}-armv8-a/shared/vndk-core`.
Its exported names matched the existing libraries in both ABIs during
host checks. It has different bytes and remains untested on this port.
The current 64-bit Android platform's TinyXML2 uses a different
`XMLDocument` size (880 bytes versus 776 in VNDK 34). Keep the exact
ODM libraries for this revision.
