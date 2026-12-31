# PEYM00 kernel and boot integration

Build from the Android root using android_manifest_ossi/build.sh. The board
uses a v2 boot header with the MediaTek DTB table. Android generates the
ramdisk, first-stage init, module metadata, filesystems and target-files zip.
The first-stage module list loads UFS. Android fs_mgr mounts the five logical
partitions and metadata. Vendor modprobe loads the remaining drivers in
groups using modules.options and the device init file. Trustonic starts
after persist mounts. Android early_hal and vold handle encrypted data.

The default GPU is Mali kbase r53p0 with 64-bit r49p1 and the existing
32-bit vendor libraries. Set OSSI_GPU=panfrost before lunch to select the
experimental Mesa build. Do not mix boot and vendor across builds.
The alternate 32-bit GL stack has not been qualified.

kernel.sh runs Kbuild for the ACK, the selected GPU and all external modules.
stage.py signs the modules and verifies their symbol versions. The directory
named ramdisk contains some historical private inputs for installed HALs and
firmware. It is not packed into boot. See inputs.tsv for the original hashes.

Use a complete, signed non-A/B OTA. Recovery must report project 21061.
The RMX3031 identifier alone is not sufficient to authorize this installation.

## A317r4 recovery

The standard recovery ramdisk loads 38 board modules. RGBX_8888 in minui
matches the primary DRM plane. Video clocks and power domains precede the
shared SMI and IOMMU providers. The Type-C charger path notifies MTU3 when a
data-capable USB connection is present. Its battery gauge depends on the
board AUXADC. Recovery loads ossi-recovery-auxadc independently, while normal
Android registers the same provider through the modem module.

If a recovery-only driver changes, build the standalone recovery and the
OTA from the same target-files. Check the embedded recovery image before
installing. Recheck the menu and hardware keys as well as actual sideload
transfer and signature verification. A visible sideload menu alone does not
confirm USB enumeration.
