#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#
# Hand-written by bring-up: A17 vendor compatibility.
#
# Two mechanisms are used:
#   * `PRODUCT_PACKAGES += <lib>.vendor` for `vendor_available` AOSP libraries
#     whose A17 vendor variant must be shipped (they are ABI-stable; no stock
#     blob needed, and PRODUCT_COPY_FILES cannot override a Soong install).
#   * Stock ColorOS 13.1 (A13) blobs copied below (or via `cc_prebuilt_*`
#     `source_module_name` overrides in Android.bp) for the few pieces that are
#     genuinely ABI-incompatible with the A17 rebuilds.
#
# Stock blobs referenced by the PRODUCT_COPY_FILES rules live under
# vendor/oplus/ossi/compat_libs/; the Soong prebuilts live under
# device/oplus/ossi/compat_libs/.

# libbase_compat: re-exports libbase symbols that A17 dropped (Trim/Basename/
# WriteStringToFd with std::string). It is loaded as a DT_NEEDED of the few
# stock blobs that reference those symbols, patched in-place by
# libbase_compat/patch_consumers.sh. The AOSP libbase is left untouched.
PRODUCT_COPY_FILES += \
    vendor/oplus/ossi/compat_libs/vendor/lib/libbase_compat.so:$(TARGET_COPY_OUT_VENDOR)/lib/libbase_compat.so \
    vendor/oplus/ossi/compat_libs/vendor/lib64/libbase_compat.so:$(TARGET_COPY_OUT_VENDOR)/lib64/libbase_compat.so

# Stock MTK vendor binaries (prebuilts, not Soong modules) link these libs, so
# nothing in the vendor image has a build-time dependency that would pull the
# A17 vendor variant in. Request the A17 vendor variants explicitly with the
# `.vendor` suffix (the same mechanism compat_libs.mk already uses). The stock
# A13 blobs cannot be shipped here: PRODUCT_COPY_FILES cannot override a Soong
# install rule, and a `vendor: true` prebuilt cannot replace a `vendor_available`
# (system-partition) source module. libion is the legacy (ION) build because of
# libion.legacy_impl in device.mk; libexpat/libgatekeeper/libjsoncpp/... are
# ABI-stable AOSP libs, so the A17 vendor variants replace the A13 blobs.
PRODUCT_PACKAGES += \
    libexpat.vendor \
    libgatekeeper.vendor \
    libion.vendor \
    libjsoncpp.vendor \
    libprocessgroup.vendor \
    libcurl.vendor \
    libnl.vendor \
    libsync.vendor \
    libdumpstateutil.vendor

# liburee_meta_drmkeyinstall.so (stock A13, /vendor/lib64) is a DT_NEEDED of the
# cryptoeng HAL and links libnetutils.so, which ColorOS kept on /system (a VNDK
# core lib). A17 no longer exposes libnetutils to the vendor namespace, so ship
# the A17 vendor build in the vendor image. libyuv is the same story for the
# OPlus virtual-camera HAL (its /odm @1.0-impl also needs libyuv).
PRODUCT_PACKAGES += \
    libnetutils.vendor \
    libyuv.vendor

# Stock A13 vendor blobs that link A17 /system-only (non-LLNDK) libraries, which
# the vendor linker namespace cannot reach. These modules are all
# `vendor_available`, so request their A17 vendor variants explicitly (same
# mechanism as above):
#   * libexif  <- libmtkcam_hwnode.so (camera HAL node): without it
#                camerahalserver's dlopen of the node fails.
#   * libpng   <- libminiui.so, libstereoinfoaccessor_vsdof.so.
#   * libsysutils <- libdecrypt.so.
# Both 32/64-bit variants are needed (the stock blobs exist in lib/ and lib64/).
PRODUCT_PACKAGES += \
    libexif.vendor \
    libpng.vendor \
    libsysutils.vendor

# Composer: ship the AOSP `vendor: true` android.hardware.graphics.composer@2.3
# service and the AOSP A17 interface / -resources libraries. They drive the stock
# MTK hwcomposer.mt6893 blob fine (see Android.bp for why the earlier "A17 service
# does not drive the MTK blob" conclusion was a misdiagnosis). The `-resources`
# vendor variants are requested explicitly (`:64`) because they are
# `system_ext_specific`, so their default install target is /system_ext, not the
# /vendor/lib64 the vendor composer service searches. The interface libs
# (@2.1/2.2/2.3) are pulled in as shared_lib deps of the service.
PRODUCT_PACKAGES += \
    android.hardware.graphics.composer@2.3-service \
    android.hardware.graphics.composer@2.1-resources.vendor:64 \
    android.hardware.graphics.composer@2.2-resources.vendor:64

# libprocessgroup_compat: re-exports the plain-C `SetTaskProfiles` symbol that
# A17 libprocessgroup dropped. The stock MTK hwcomposer.mt6893 blob references
# it, so without the shim the blob's dlopen fails ("cannot locate symbol") and
# the composer never brings the display up. The blob is patched with a DT_NEEDED
# on the shim (processgroup_compat/patch_consumers.sh); the AOSP libprocessgroup
# is left untouched. Requested in compat_libs.mk.

# Force the A17 vendor variants of libssl / libwifi-system-iface into the vendor
# image. They are `vendor_available` (so A17 can build them) but nothing else in
# the vendor image links them, so Soong never installs the vendor build. The
# stub module's shared_libs pull them in (see Android.bp).
PRODUCT_PACKAGES += libk9_vendor_compat_deps

# libtinyxml2: the A17 rebuild is tinyxml2 11.0.0, whose XMLDocument grew by
# ~0x80 bytes (MemPool/DynArray counters int -> size_t), so the A13 MTK/OPLUS
# blobs that put an XMLDocument on the *stack* (pq-2-2, audio.primary.mt6893,
# libpowerhal, librt_extamp_intf, dconfig, lights) get their saved registers
# clobbered by the 11.0.0 constructor: on pq-2-2 the saved x24 (`this`) in
# loadPqparamMappingCoefficient was zeroed, leading to a NULL loadPqparamTable ->
# memcpy(0x3e4) crash. Shipped as the stock A13 (tinyxml2 9.0.0) prebuilt
# `libtinyxml2_stock` installed to /odm/lib{,64} (see Android.bp), which the
# vendor linker namespace searches before /vendor — the A17 system consumers keep
# the A17 lib + header (overriding the module instead would drop its exported
# header and break libeffectsconfig / libcameraservice / libinput / base jni).
PRODUCT_PACKAGES += \
    libtinyxml2_stock

# libmtkutils: the stock A13 MTK RIL utility library re-exports 500+ AOSP
# `android::*` symbols (libutils/libbinder/libbase internals it was statically
# linked against). On A17 those collide with the A17 libbinder/libutils and make
# the A17 libbinder's static initializers bind to the A13 copies, whose object
# layouts differ → SIGSEGV in android::SharedBuffer::acquire() and a dead
# mtkfusionrild (no `phone`/`telephony.registry`, com.android.phone ANR loop).
# Shipped as the `libmtkutils_stock` prebuilt (see Android.bp) installed to
# /odm/lib64, where the 257 colliding symbols have been localized so the A17
# libraries win. The vendor linker namespace searches /odm/${LIB} before
# /vendor/${LIB}; the stock /vendor copy is untouched and unused.
PRODUCT_PACKAGES += \
    libmtkutils_stock

# VINTF: the stock ColorOS 13.1 (A13) vendor/odm images carry VINTF metadata at
# device target-level 5 and declare ~90 MTK/OPLUS/QTI vendor HAL instances that
# the A17 framework compatibility matrix does not list. See manifest.xml
# (target-level bumped to 7, the lowest level that still admits a 4.19 kernel)
# and compatibility_matrix.ossi.xml (the added HAL instances). The A17 FCM level
# 7 kernel requirements demand a 4.19.325+ LTS kernel, but this device ships a
# 4.19.191 MTK kernel, so the build-time kernel-version enforcement is disabled;
# the kernel VINTF info is still packaged for OTA.
PRODUCT_PACKAGES += \
    framework_compatibility_matrix.ossi.xml

PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS := false
