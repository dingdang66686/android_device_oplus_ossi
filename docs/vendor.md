<!-- SPDX-License-Identifier: Apache-2.0 -->

# PEYM00 vendor sources and distribution review

The [LineageOS charter](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md#proprietary-files-extraction)
prioritizes public images of this model, followed by other device images.
Other sources require evidence of transferable rights. The charter also
requires extraction from an existing LineageOS install and excludes Megvii
and SenseTime blobs. Review progress is tracked in [submission.md](submission.md).

Publish the paths, checksums, recipes and build rules here. Keep extracted
binaries in a separate local directory. Source availability, provenance and
permission to redistribute are separate checks. This project's source license
does not cover external binaries. Review the terms for each input before use
or redistribution, including redistribution as part of an OTA.

## Default Mali build

| Installed input count | Source | Provenance and local processing |
| ---: | --- | --- |
| 6,086 | PEYM00_13.1.0.254(CN01) | Direct copies from the [stock list](../proprietary-files.txt), including the system fingerprint |
| 20 | Same PEYM00 image | Original SHA-256 and ELF operation in [inputs.tsv](../inputs.tsv) |
| 11 | Same PEYM00 image | [Original paths and digests](../stock-compat.tsv) and [fixups](../recover-extras.py) |
| 1 | Same PEYM00 image | [Eight IMS interface classes](../ims_aidl.py) from oplus-framework.jar |
| 1 | RMX2156_11_F.15 via MT6893 | IMS service before local platform signing |
| 3 | lyriq via agate | 64-bit Mali r49p1. GLES already includes the agate adjustment |
| 2 | [wireless-regdb](https://android.googlesource.com/platform/external/wireless-regdb/+/4bd0ffde4a8b98d8b22b29cb1eb95097b34cc8d6/) | Database and detached signature. Retain the full [ISC notice](../ack/ramdisk/lib/firmware/wireless-regdb.LICENSE) |
| 1 | [Board sources](https://github.com/dingdang66686/android_kernel_oplus_ossi/tree/lineage-24.0/board) | Reassemble the MTK table and verify the decompiled DTS |

The 6,125 destinations include repeated uses of some source files. The
[preflight](inputs.md) reads 6,076 unique stock paths including board
inputs, plus the four external files. Use a matching ColorOS dump.
The default profile has no dependency on the private vendor repository.

## Acquire the four external files

Skip this section if you already have the [matching inputs](recovery.md)
or a [matching A317r4 OTA](ota-inputs.md). Only run the optional fetch
for files you are authorized to obtain and use. No Android build, sync,
or extraction command calls the downloader. The plan runs offline.

From the parent of the source repositories, choose a new cache outside
Git worktrees. The transfer totals 58,754,429 bytes. It reads four files
from fixed commits on GitHub without cloning either repository. A wrong
size or checksum aborts the whole fetch before the cache is installed.

```bash
D="$PWD/android_device_oplus_ossi"
CACHE="$HOME/.cache/ossi/mt6893-r49p1"
python3 "$D/vendor_sources.py" --plan
python3 "$D/vendor_sources.py" --fetch "$CACHE"
```

The cache can also be populated manually. Use the paths printed by
`--plan`. Check the cache offline and pass it to the existing installer
after setting `STOCK` and `LOS` as described in [inputs.md](inputs.md).

```bash
python3 "$D/vendor_sources.py" --verify "$CACHE"
IMS_APK="$CACHE/ImsService.apk"
AGATE_VENDOR="$CACHE/agate"
inputs=(--stock "$STOCK" --ims-apk "$IMS_APK" --agate-vendor "$AGATE_VENDOR")
python3 "$D/extract-files.py" install "$LOS" "${inputs[@]}" --check-sources
```

## Evidence and remaining review

- [IMS source list](https://github.com/mt6893-development/android_device_oplus_mt6893-common/blob/e6bb504dcc5e9f5d64cd93d4276d617bf605c6bd/proprietary-files.txt#L937-L939)
  matches the [pinned APK](https://github.com/mt6893-development/proprietary_vendor_oplus_mt6893-common/tree/8fe449a1b6aad2b3c6db675c2131b590a7584cf3/proprietary/priv-app/ImsService).
  Other releases of this tree use a different IMS service.
- [Mali source list](https://github.com/exerprjkt/android_device_xiaomi_agate/blob/94278c413520be33c777d3174b56258c6b36d5a5/proprietary-files.txt#L874-L883)
  identifies lyriq. The [pinned agate tree](https://github.com/exerprjkt/vendor_xiaomi_agate/tree/db7fa5e41426e34ad4175aa0cf4845b928afa2bc/proprietary/vendor)
  supplies the adjusted GLES binary. The local shim builds from source.
- The [reference pins](../proprietary-files-extra.txt) list supplier SHA-1
  values and the GLES before/after pair. The installer requires the final
  SHA-256 in inputs.tsv. The two upstream device labels come from supplier
  lists. Independent donor image verification and full fingerprints remain
  open. A GitHub checksum alone cannot establish redistribution rights.
- The camera review covers 11 retained local inputs. These include the
  opaque singleblur license, both AlgoInterface libraries, three DLA
  loaders, four camera_core_hwi libraries and the vendor face service.
  Some reference optional libraries. Such references alone do not identify
  the copyright holder. Keep these on hold for distribution pending review.
  Another 15 known exclusions are already absent from the build manifests.
- Before advancing a source pin, record the exact image or revision, check
  the original file and any transformed result, preserve licensing evidence
  and retest extraction. Recheck the [submission checklist](submission.md)
  before proposing the device for official support.
