# OPPO K9 Pro 5G · PEYM00 / ossi

<!-- SPDX-FileCopyrightText: The LineageOS Project -->
<!-- SPDX-License-Identifier: Apache-2.0 -->

Unofficial device tree for LineageOS 24.0 (Android 17) and ACK 7.3.
Start with the [workspace manifest and build instructions](https://github.com/dingdang66686/android_manifest_ossi).
Use all five pinned repositories together. This tree needs vendor files from
your own matching images. See [Obtaining device inputs](docs/inputs.md) before
starting a large source sync. The default recipe uses the PEYM00 ColorOS
dump and four [external files](docs/vendor.md#acquire-the-four-external-files). A matching A317r4
[full OTA](docs/ota-inputs.md) is optional.

| Component | A317r4 development baseline |
| --- | --- |
| Device | PEYM00 / OP5245, MT6893, project 21061 |
| Panel | oplus_samsung_ams643ye04_1080p_dsi_cmd |
| Partition layout | Non-A/B, dynamic super with five logical partitions |
| Stock reference | ColorOS 13.1 PEYM00_13.1.0.254(CN01), Android 13 |
| Graphics | Mali kbase r53p0, 64-bit r49p1 userspace, Vulkan Graphite and dual AFBC |
| Alternate graphics | Experimental Panfrost with Mesa, requires the full private input set |
| Build | userdebug with Android init, device fstab, authenticated ADB and permissive SELinux |

See the [submission checklist](docs/submission.md) for changes after A317r4,
including the source-built ODM TinyXML2 library and camera input exclusions.

## Validation on PEYM00

A316 was installed on a wiped phone. On its first boot the CPU frequency
policies were missing. A317r4 starts CPUHVFS after the voltage and temperature
providers are ready. The test device installed a signed A317r4 OTA through
Lineage Recovery with user data retained. All three CPU clusters changed
frequencies on that boot and the following normal reboot. A fresh data format
was not repeated for A317r4.

Lineage Recovery displayed the menu, accepted hardware key input and handled
ADB sideload. The owner subsequently installed TWRP separately. The source
configuration continues to build Lineage Recovery. See
[boot and recovery integration](ack/README.md) for dependencies.

AVC playback passed with software and hardware decoding, including ClearKey
streams that did not require a secure decoder. Hardware-protected playback
remains unverified. Wi-Fi reconnected and five cameras enumerated after reboot.
The battery percentage changed across reboot, and the magnetometer reported
an elevated field despite a calibrated status. SIM registration, fingerprint
enrollment and camera capture were outside this regression run.

## Release scope

This is a development configuration. The userdebug image uses permissive
SELinux. The build tree references an AOSP test key for the intermediate
recovery image. Keep release keys outside the source checkout and check
the signing identities in the final package. Validate enforcing SELinux,
fresh installation, encryption, updates and hardware before distribution.
Changing the build variant alone does not provide these checks.

Keep proprietary files, signing material, diagnostic captures, calibration
data and generated images out of source submissions. See [LICENSE](LICENSE),
the individual file headers and [GPLv2](LICENSES/GPL-2.0-only.txt) for the
kernel build scripts. No vendor binaries are supplied by this repository.

## Credits

- [LineageOS](https://github.com/LineageOS) and [aospdtgen](https://github.com/LineageOS/aospdtgen) for the original LineageOS 21 tree.
- [MT6893 kernel reference](https://github.com/wu17481748/android_kernel_mtk6893) for the earlier kernel work.
- [Android Common Kernel](https://android.googlesource.com/kernel/common/) for the current kernel base.
