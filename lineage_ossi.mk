#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

# Inherit from those products. Most specific first.
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit.mk)
$(call inherit-product, device/oplus/ossi/telephony_base.mk)


# Inherit from ossi device
$(call inherit-product, device/oplus/ossi/device.mk)


# Inherit some common Lineage stuff.
$(call inherit-product, vendor/lineage/config/common_full_phone.mk)


PRODUCT_DEVICE := ossi
PRODUCT_NAME := lineage_ossi
PRODUCT_BRAND := OPPO
PRODUCT_MODEL := PEYM00
PRODUCT_MANUFACTURER := OPPO

PRODUCT_GMS_CLIENTID_BASE := android-oplus

# VINTF: the build-time compatibility check cannot be disabled via
# PRODUCT_ENFORCE_VINTF_MANIFEST (obsolete in A17). Instead the device is made
# to pass it: see manifest.xml (target-level 7), compatibility_matrix.ossi.xml
# and PRODUCT_OTA_ENFORCE_VINTF_KERNEL_REQUIREMENTS in k9_a17_compat.mk.

# MediaTek uses its own RIL daemon (mtkfusionrild / ccci). The AOSP `rild`
# is dropped by not inheriting telephony_vendor.mk; see telephony_base.mk.

