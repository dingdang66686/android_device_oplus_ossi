#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

# Enable updating of APEXes
$(call inherit-product, $(SRC_TARGET_DIR)/product/updatable_apex.mk)

# API levels
PRODUCT_SHIPPING_API_LEVEL := 33

# Lineage Recovery imports this hardware-specific file before configuring USB.
PRODUCT_COPY_FILES += \
    device/oplus/ossi/rootdir/etc/init.recovery.mt6893.rc:recovery/root/init.recovery.mt6893.rc

# fastbootd
PRODUCT_PACKAGES += \
    android.hardware.fastboot@1.1-impl-mock \
    fastbootd

# Health
PRODUCT_PACKAGES += \
    android.hardware.health@2.1-impl \
    android.hardware.health@2.1-impl.recovery \
    android.hardware.health@2.1-service

# Overlays
PRODUCT_ENFORCE_RRO_TARGETS := *
PRODUCT_PACKAGES += OssiWifiOverlay
# Keep wlan0 in STA role by disabling P2P.
PRODUCT_COPY_FILES += \
    device/oplus/ossi/configs/wpa_supplicant_mainline_overlay.conf:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/wifi/wpa_supplicant_mainline_overlay.conf
# Device framework resource overlay (biometric sensor config; see overlay/).
PRODUCT_PACKAGE_OVERLAYS += device/oplus/ossi/overlay

# The SystemUI overlay only carries plain values (UDFPS colour/dimming flags),
# so like framework-res it can be delivered as a normal auto-generated runtime
# resource overlay.  (The old res/xml/qs_header.xml MotionScene was rolled back
# because the 144 px cutout made it unnecessary; that XML was the only reason
# this overlay used to be excluded from RRO enforcement.)

# Partitions
PRODUCT_USE_DYNAMIC_PARTITIONS := true

# Extra Android IDs referenced by stock init scripts (e.g. vendor_qti_diag).
TARGET_FS_CONFIG_GEN += device/oplus/ossi/configs/config.fs

# Product characteristics
PRODUCT_CHARACTERISTICS := default

include device/oplus/ossi/ack/hal.mk

# Rootdir
PRODUCT_PACKAGES += \
    init.insmod.sh \
    swap_enable.sh \

PRODUCT_PACKAGES += \
    factory_init.connectivity.common.rc \
    factory_init.connectivity.rc \
    factory_init.project.rc \
    factory_init.rc \
    init.aee.rc \
    init.ago.rc \
    init.cgroup.rc \
    init.connectivity.common.rc \
    init.connectivity.rc \
    init.modem.rc \
    init.mt6893.rc \
    init.mt6893.usb.rc \
    init.project.rc \
    init.sensor_2_0.rc \
    init_conninfra.rc \
    meta_init.connectivity.common.rc \
    meta_init.connectivity.rc \
    meta_init.modem.rc \
    meta_init.project.rc \
    meta_init.rc \
    meta_init.vendor.rc \
    multi_init.rc \

PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/rootdir/etc/fstab.emmc:$(TARGET_COPY_OUT_RAMDISK)/fstab.emmc \
    $(LOCAL_PATH)/rootdir/etc/fstab.mt6893:$(TARGET_COPY_OUT_RAMDISK)/fstab.mt6893 \
    $(LOCAL_PATH)/rootdir/etc/fstab.emmc:$(TARGET_COPY_OUT_VENDOR)/etc/fstab.emmc \
    $(LOCAL_PATH)/rootdir/etc/fstab.mt6893:$(TARGET_COPY_OUT_VENDOR)/etc/fstab.mt6893

# K9 FBE bring-up: the stock OPlus ODM rc files (face / cryptoeng) create the
# top-level /data/vendor_de with the implicit default encryption action. Since
# Android 14 made that action kRequire (was kAttempt on A13), and /data/vendor_de
# is already populated by the time these run (init.mt6893.rc) -> the fscrypt
# policy set fails with ENOTEMPTY -> init requests a data wipe. /data/vendor_de
# is meant to be unencrypted at this level (vold sets per-user policies on
# /data/vendor_de/<user>; the whole partition is still covered by the
# dm-default-key metadata encryption), so pin encryption=None. These entries
# must stay before `inherit-product vendor/oplus/ossi/ossi-vendor.mk` below:
# PRODUCT_COPY_FILES keeps the first entry seen for a destination.
PRODUCT_COPY_FILES += \
    device/oplus/ossi/rootdir/etc/face.rc:$(TARGET_COPY_OUT_ODM)/etc/init/vendor.oplus.hardware.biometrics.face@1.0-service.rc \
    $(LOCAL_PATH)/odm/etc/init/vendor.oplus.hardware.cryptoeng@1.0-service_FDE.rc:$(TARGET_COPY_OUT_ODM)/etc/init/vendor.oplus.hardware.cryptoeng@1.0-service_FDE.rc

# Soong namespaces
PRODUCT_SOONG_NAMESPACES += \
    $(LOCAL_PATH) \
    hardware/oplus

# Fingerprint
#
# The stock OPPO vendor HAL (vendor.oplus.hardware.biometrics.fingerprint@2.1)
# only delivers its touch/UDFPS notifications through the *vendor* client
# callback registered via IOplusBiometricsFingerprint::setHalCallback(). The
# AOSP fingerprint service talks to the standard
# android.hardware.biometrics.fingerprint interface instead, so that callback
# pointer stays NULL and OpticalFingerprint::notify() crashes (SIGSEGV at
# fault addr 0x0) as soon as the sensor is touched (enroll/authenticate).
#
# The LineageOS wrapper service below implements the standard interface on top
# of the vendor HAL and registers itself as the vendor HAL's callback, which
# fixes both enrollment and authentication.
PRODUCT_PACKAGES += \
    android.hardware.biometrics.fingerprint@2.3-service.oplus \
    libshims_fingerprint.oplus

# UDFPS (in-display optical fingerprint) composition wiring for MTK.
#
# A17 SurfaceFlinger has no consumer for the old TARGET_SURFACEFLINGER_UDFPS_LIB
# BoardConfig variable; the composition extension is selected through the soong
# variable `surfaceflinger.udfps_lib` (see frameworks/native/.../UdfpsExtension.cpp
# and libcompositionengine/Android.bp).  The module lives in the hardware/oplus
# namespace, which is already in PRODUCT_SOONG_NAMESPACES below.
$(call soong_config_set,surfaceflinger,udfps_lib,//hardware/oplus:libudfps_extension.oplus)
#
# We run the AOSP HWC (android.hardware.graphics.composer@2.3-service) instead of
# the MediaTek one, and the AOSP HWC does not implement in-hardware UDFPS
# illumination.  The panel's fingerprint HBM is global (whole-panel), so the
# "localized" illuminate has to come from the framework: SystemUI draws a white
# illumination oval plus a "Dim Layer for UDFPS" that darkens the rest.  For that
# to be visible the oval must compose above the dim layer.
#
# `has_mtk_udfps=true` would define MTK_IN_DISPLAY_FINGERPRINT, which compiles the
# UdfpsExtension z-order handling out of CompositionEngine (leaving the oval
# buried under the TYPE_NAVIGATION_BAR_PANEL dim layer -> the whole panel just
# looks bright).  Keep it false so the OPLUS UdfpsExtension in
# libudfps_extension.oplus raises the touched layer (0x41000033) above the dim
# layer (0x41000005), i.e. a localized bright spot with dimmed surroundings.
$(call soong_config_set,surfaceflinger,has_mtk_udfps,false)

# Inherit the proprietary files
$(call inherit-product, vendor/oplus/ossi/ossi-vendor.mk)

# Bring-up: use the stock vendor SELinux policy shipped as blobs (see
# device/oplus/ossi/Android.mk). Disable the build-time precompiled policy so
# init compiles the CIL at runtime using the stock v31 vendor policy + the
# platform mapping file.
PRODUCT_PRECOMPILED_SEPOLICY := false

# Restore vendor HIDL compat libraries that the extraction step skipped but
# that Android 14 no longer installs to /vendor (needed by prebuilt vendor
# HALs, e.g. libhwbinder/libhidltransport/libkeymaster4).
$(call inherit-product, device/oplus/ossi/compat_libs.mk)

# Restore HIDL passthrough impl libs in /vendor/lib(64)/hw that the vendor
# extraction skipped. Without them the libhidl passthrough loader (which scans
# <pkg>@<ver>-impl*.so in hw/) finds nothing, so the audio HAL aborts with
# "Could not register Audio Core API", the gralloc HAL exits with status 1, and
# other passthrough HALs fail to register.
$(call inherit-product, device/oplus/ossi/k9_vendor_hw_impl.mk)

# Restore stock vendor files with no soong module (feature permission XMLs,
# wifi daemons, misc init rc) that the vendor extraction dropped.
$(call inherit-product, device/oplus/ossi/k9_vendor_restore.mk)

# Restore the stock /odm/etc/permissions feature XMLs (missing feature made the
# NfcNci APEX app self-disable -> no NfcService) plus the NFC framework jars /
# access lists the extraction dropped. See k9_nfc_restore.mk and STATE.md #18.
$(call inherit-product, device/oplus/ossi/k9_nfc_restore.mk)

# A17/MTK-4.19 vendor compatibility blobs (stock A13 libs the MTK blobs link,
# libbase_compat). See k9_a17_compat.mk and Android.bp.
$(call inherit-product, device/oplus/ossi/k9_a17_compat.mk)

# MTK 4.19 has no /dev/dma_heap; build libdmabufheap (and libion) with the
# upstream legacy /dev/ion implementation so gralloc's dma-buf allocation works.
$(call soong_config_set_bool,libion,legacy_impl,true)

# MediaTek IMS stack (ported from the stock Android 13 image). Required for
# VoLTE/VoNR on this MTK modem.
$(call inherit-product, device/oplus/ossi/ims/ims.mk)

# LineageOS vendor compat shims. The A17 telephony-common removed
# com.android.internal.telephony.metrics.TelephonyMetrics, which the stock
# Android 13 MTK IMS app (com.mediatek.ims / ImsService) references from
# ImsRILAdapter.<init>. Without the stub on the boot classpath the app aborts
# with NoClassDefFoundError and IMS/VoLTE never comes up. compat.mk installs the
# telephony-common-stub module and adds it to PRODUCT_BOOT_JARS.
$(call inherit-product, hardware/lineage/compat/frameworks/compat.mk)

# EGL/GLES driver names that Android's libEGL loader expects (built from
# ro.hardware.egl=meow) but that the vendor provides only as the combined
# libGLES_mali.so blob. See Android.bp.
PRODUCT_PACKAGES += \
    libEGL_meow_symlink \
    libGLESv1_CM_meow_symlink \
    libGLESv2_meow_symlink \
    libEGL_meow_32_symlink \
    libGLESv1_CM_meow_32_symlink \
    libGLESv2_meow_32_symlink
