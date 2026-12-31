#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

# Equivalent to $(SRC_TARGET_DIR)/product/full_base_telephony.mk, but without
# telephony_vendor.mk.
#
# telephony_vendor.mk's only useful entry in this tree is the AOSP `rild`,
# which this platform never uses: MediaTek runs its own RIL daemon
# (mtkfusionrild via mtkrild.rc / ccci), and the AOSP rild cannot even find
# mtk-ril.so, so it just crash-loops as `vendor.ril-daemon` at boot.
#
# AOSP's product node mechanism expands `$(call inherit-product, ...)` tags
# only after the product makefile has been parsed, so a plain
# `PRODUCT_PACKAGES := $(filter-out rild,$(PRODUCT_PACKAGES))` in the device
# product cannot remove it. Omitting the inherit is the reliable way.

PRODUCT_VENDOR_PROPERTIES += \
    keyguard.no_require_sim?=true \
    ro.com.android.dataroaming?=true

PRODUCT_COPY_FILES += \
    frameworks/native/data/etc/handheld_core_hardware.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/handheld_core_hardware.xml

$(call inherit-product, $(SRC_TARGET_DIR)/product/aosp_base.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/telephony_system.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/telephony_system_ext.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/telephony_product.mk)
