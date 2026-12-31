#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

DEVICE_PATH := device/oplus/ossi

# Architecture
TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_ABI := arm64-v8a
TARGET_CPU_ABI2 :=
TARGET_CPU_VARIANT := generic
TARGET_CPU_VARIANT_RUNTIME := cortex-a55

TARGET_2ND_ARCH := arm
TARGET_2ND_ARCH_VARIANT := armv7-a-neon
TARGET_2ND_CPU_ABI := armeabi-v7a
TARGET_2ND_CPU_ABI2 := armeabi
TARGET_2ND_CPU_VARIANT := generic
TARGET_2ND_CPU_VARIANT_RUNTIME := cortex-a55


# Bootloader
TARGET_BOOTLOADER_BOARD_NAME := k6893v1_64_k419
TARGET_NO_BOOTLOADER := true

# Platform
TARGET_BOARD_PLATFORM := mt6893

# Display
TARGET_SCREEN_DENSITY := 480

# Assert
TARGET_OTA_ASSERT_DEVICE := PEYM00,ossi,RMX3031
TARGET_RELEASETOOLS_EXTENSIONS := $(DEVICE_PATH)

# Kernel
BOARD_BOOT_HEADER_VERSION := 2
BOARD_KERNEL_BASE := 0x40078000
BOARD_KERNEL_OFFSET := 0x00008000
BOARD_RAMDISK_OFFSET := 0x11088000
BOARD_KERNEL_TAGS_OFFSET := 0x07c08000
BOARD_DTB_OFFSET := 0x07c08000
BOARD_KERNEL_CMDLINE := androidboot.hardware=mt6893 androidboot.fstab_suffix=mt6893 bootopt=64S3,32N2,64N2 buildvariant=$(TARGET_BUILD_VARIANT) fw_devlink=permissive watchdog.open_timeout=90 mtk_wdt.timeout=60 ramoops.mem_address=0x48090000 ramoops.mem_size=0xe0000 ramoops.pmsg_size=0x10000 ramoops.console_size=0x40000 ramoops.max_reason=4 clk_ignore_unused
ifeq ($(TARGET_BUILD_VARIANT),userdebug)
BOARD_KERNEL_CMDLINE += androidboot.selinux=permissive
endif
BOARD_KERNEL_PAGESIZE := 2048
BOARD_KERNEL_IMAGE_NAME := Image.gz
BOARD_MKBOOTIMG_ARGS += --header_version $(BOARD_BOOT_HEADER_VERSION)
BOARD_MKBOOTIMG_ARGS += --ramdisk_offset $(BOARD_RAMDISK_OFFSET)
BOARD_MKBOOTIMG_ARGS += --tags_offset $(BOARD_KERNEL_TAGS_OFFSET)
BOARD_MKBOOTIMG_ARGS += --dtb_offset $(BOARD_DTB_OFFSET)

include device/oplus/ossi/ack/config.mk
TARGET_KERNEL_SOURCE := kernel/ossi
TARGET_NO_KERNEL_OVERRIDE := true
BOARD_INCLUDE_DTB_IN_BOOTIMG := true

# Partitions
#
# A17 changed the default of AB_OTA_UPDATER: when it is unset it now becomes
# true (A14 left it empty = non-A/B).  ossi is an A-only device: single super
# "main" group, no _a/_b slots, and the fstab has no slotselect.  The A14-era
# LOS21 build was non-A/B and flashed fine, so force that here.  Without this,
# target-files gets misc_info "ab_update=true" but no META/ab_partitions.txt,
# and ota_from_target_files aborts ("META/ab_partitions.txt is required").
AB_OTA_UPDATER := false

BOARD_FLASH_BLOCK_SIZE := 131072 # (BOARD_KERNEL_PAGESIZE * 64)
BOARD_BOOTIMAGE_PARTITION_SIZE := 33554432
BOARD_RECOVERYIMAGE_PARTITION_SIZE := 134217728
BOARD_DTBOIMG_PARTITION_SIZE := 8388608
BOARD_VBMETAIMAGE_PARTITION_SIZE := 8388608
BOARD_CACHEIMAGE_PARTITION_SIZE := 469762048
BOARD_CACHEIMAGE_FILE_SYSTEM_TYPE := ext4
BOARD_SUPER_PARTITION_SIZE := 11039408128

BOARD_SUPER_PARTITION_GROUPS := main
BOARD_MAIN_PARTITION_LIST := \
    system \
    system_ext \
    vendor \
    product \
    odm
BOARD_MAIN_SIZE := 11037310976

# Dynamic partition sizes (must fit inside BOARD_MAIN_SIZE)
# NOTE: vendor must also hold the full recovery image (Lineage defaults
# BOARD_USES_FULL_RECOVERY_IMAGE := true, so the vendor-size assert checks
# vendor.img + recovery.img).  vendor.img is ~957M + recovery 128M, so 1GiB
# overflows; give vendor 1.5GiB and reclaim it from system_ext (image only
# ~407M) to keep the main group at 10GiB < BOARD_MAIN_SIZE.
BOARD_SYSTEMIMAGE_PARTITION_SIZE := 3221225472
BOARD_SYSTEM_EXTIMAGE_PARTITION_SIZE := 1610612736
BOARD_VENDORIMAGE_PARTITION_SIZE := 1610612736
BOARD_PRODUCTIMAGE_PARTITION_SIZE := 1073741824
BOARD_ODMIMAGE_PARTITION_SIZE := 3221225472

# Use real (separate) logical partition images for dynamic partitions.
# Without these the build treats vendor/product/system_ext/odm as directories
# under /system (system-as-root) and overflows system.img.
TARGET_COPY_OUT_VENDOR := vendor
TARGET_COPY_OUT_PRODUCT := product
TARGET_COPY_OUT_SYSTEM_EXT := system_ext
TARGET_COPY_OUT_ODM := odm

BOARD_SYSTEMIMAGE_FILE_SYSTEM_TYPE := ext4
BOARD_VENDORIMAGE_FILE_SYSTEM_TYPE := ext4
BOARD_PRODUCTIMAGE_FILE_SYSTEM_TYPE := ext4
BOARD_SYSTEM_EXTIMAGE_FILE_SYSTEM_TYPE := ext4
BOARD_ODMIMAGE_FILE_SYSTEM_TYPE := ext4

# Bring-up: full Treble + VNDK. Enabling PRODUCT_FULL_TREBLE makes the build
# produce the VNDK, which the stock vendor blobs require in order to link at
# runtime (e.g. android.hardware.light-V1-ndk_platform.so).
# NOTE: config.mk couples PRODUCT_ENFORCE_VINTF_MANIFEST and
# PRODUCT_TREBLE_LINKER_NAMESPACES to PRODUCT_FULL_TREBLE, so disabling the
# VINTF manifest check (via the _OVERRIDE) would also disable Treble. We must
# therefore leave the manifest check enabled.
KEEP_VNDK := true
PLATFORM_VNDK_VERSION := $(RELEASE_PLATFORM_VNDK_VERSION)
BOARD_VNDK_VERSION := current
BUILD_BROKEN_DUP_SYSPROP := true

# A17 disables the legacy AIDL "ndk_platform" backend by default, but our
# stock ColorOS 13.1 (API 33) vendor/odm blobs link against the legacy
# "android.hardware.*-V<n>-ndk_platform.so" sonames. Since
# PRODUCT_SHIPPING_API_LEVEL (33) < 36, requesting the backend is still
# permitted (build/make/core/config.mk only forbids it for API >= 36).
# This makes Soong emit the "*-ndk_platform.vendor" visible to compat_libs.mk.
NEED_AIDL_NDK_PLATFORM_BACKEND := true

BOARD_USES_METADATA_PARTITION := true
BOARD_HAS_LARGE_FILESYSTEM := true

TARGET_USERIMAGES_USE_EXT4 := true
TARGET_USERIMAGES_USE_F2FS := true

# Properties
TARGET_SYSTEM_PROP += $(DEVICE_PATH)/system.prop
TARGET_VENDOR_PROP += $(DEVICE_PATH)/vendor.prop
ifeq ($(OSSI_GPU),mali)
TARGET_VENDOR_PROP += $(DEVICE_PATH)/ack/gpu/mali/egl.prop
endif
TARGET_PRODUCT_PROP += $(DEVICE_PATH)/product.prop
TARGET_SYSTEM_EXT_PROP += $(DEVICE_PATH)/system_ext.prop
TARGET_SYSTEM_DLKM_PROP += $(DEVICE_PATH)/system_dlkm.prop
TARGET_ODM_PROP += $(DEVICE_PATH)/odm.prop
TARGET_ODM_DLKM_PROP += $(DEVICE_PATH)/odm_dlkm.prop
TARGET_VENDOR_DLKM_PROP += $(DEVICE_PATH)/vendor_dlkm.prop

# Recovery
TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/rootdir/etc/fstab.emmc
# minui RGBX maps to DRM_FORMAT_XBGR8888 on the primary plane.
TARGET_RECOVERY_PIXEL_FORMAT := RGBX_8888

VENDOR_SECURITY_PATCH := 2026-01-01

# Verified Boot
BOARD_AVB_ENABLE := true
# Non-A/B: recovery must be self-signed with its own key
BOARD_AVB_RECOVERY_KEY_PATH := external/avb/test/data/testkey_rsa4096.pem
BOARD_AVB_RECOVERY_ALGORITHM := SHA256_RSA4096
BOARD_AVB_RECOVERY_ROLLBACK_INDEX := 1
BOARD_AVB_RECOVERY_ROLLBACK_INDEX_LOCATION := 3

# Fingerprint / UDFPS
# NOTE: TARGET_SURFACEFLINGER_UDFPS_LIB is *not* consumed by A17 SurfaceFlinger;
# the extension is selected via the soong variable surfaceflinger.udfps_lib,
# set from device.mk (`soong_config_set,surfaceflinger,udfps_lib,...`).

# VINTF
DEVICE_MANIFEST_FILE += $(DEVICE_PATH)/manifest.xml

# Allow stock ODM/vendor VINTF manifests copied via PRODUCT_COPY_FILES (bring-up)
BUILD_BROKEN_VINTF_PRODUCT_COPY_FILES := true
BUILD_BROKEN_ELF_PREBUILT_PRODUCT_COPY_FILES := true

# Inherit the proprietary files
include vendor/oplus/ossi/BoardConfigVendor.mk
