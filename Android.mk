#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

LOCAL_PATH := $(call my-dir)

ifeq ($(TARGET_DEVICE),ossi)
include $(LOCAL_PATH)/ack/boot.mk
include $(call all-subdir-makefiles,$(LOCAL_PATH))
endif

# Bring-up workaround: OPPO ships some encrypted/non-standard XML files in the
# vendor/odm partitions (e.g. odm/etc/orms/*). The default PRODUCT_COPY_FILES
# rule (copy-xml-file-checked) runs xmllint on every *.xml and fails on those.
# This file is processed (subdir_makefiles) before build/make/core/Makefile, so
# overriding XMLLINT here makes the copy happen verbatim.
XMLLINT := /bin/true

# Use the matching vendor policy and labels for both images and non-A/B OTAs.
# Android 17 owns three genfs paths previously defined in the 31.0 policy.
ifeq ($(TARGET_DEVICE),ossi)
ossi_policy := vendor/oplus/ossi/proprietary/vendor/etc/selinux
ossi_vendor_policy := $(TARGET_OUT_VENDOR)/etc/selinux
ossi_policy_inputs := $(filter-out %_debug.cil,$(wildcard $(ossi_policy)/*))
ossi_fc := $(PRODUCT_OUT)/obj/ETC/file_contexts.bin_intermediates/file_contexts.bin
ossi_fc_inputs := $(TARGET_OUT)/etc/selinux/plat_file_contexts \
    $(TARGET_OUT_SYSTEM_EXT)/etc/selinux/system_ext_file_contexts \
    $(TARGET_OUT_PRODUCT)/etc/selinux/product_file_contexts \
    $(ossi_vendor_policy)/vendor_file_contexts \
    $(TARGET_OUT_ODM)/etc/selinux/odm_file_contexts
ossi_policy_stamp := $(PRODUCT_OUT)/obj/PACKAGING/ossi_policy_intermediates/installed
ossi_sphal_rules := device/oplus/ossi/ack/sphal.awk system/sepolicy/vendor/file_contexts
$(ossi_policy_stamp): $(ossi_sphal_rules) $(ossi_policy_inputs) $(ossi_fc_inputs) $(ossi_fc) \
        $(addprefix $(ossi_vendor_policy)/,$(notdir $(ossi_policy_inputs))) \
        $(HOST_OUT_EXECUTABLES)/sefcontext_compile device/oplus/ossi/Android.mk
	$(hide) mkdir -p $(dir $@)
	$(hide) for f in $(ossi_policy_inputs); do \
	    cp "$$f" "$@.tmp" && mv "$@.tmp" "$(ossi_vendor_policy)/$$(basename "$$f")" || exit 1; \
	done
	$(hide) sed -i -E '/^\(genfscon (proc \/sys\/kernel\/firmware_config|proc \/sys\/vm\/dirty_writeback_centisecs|sysfs \/class\/typec) /d' $(ossi_vendor_policy)/vendor_sepolicy.cil
	$(hide) awk -f $(firstword $(ossi_sphal_rules)) $(ossi_vendor_policy)/vendor_file_contexts $(lastword $(ossi_sphal_rules)) > $@.sphal
	$(hide) mv $@.sphal $(ossi_vendor_policy)/vendor_file_contexts
	$(hide) for f in $(ossi_fc_inputs); do cat "$$f" || exit 1; echo; done > $@.contexts
	$(hide) $(HOST_OUT_EXECUTABLES)/sefcontext_compile -o $@.bin $@.contexts
	$(hide) mv $@.bin $(ossi_fc)
	$(hide) touch $@

$(PRODUCT_OUT)/vendor.img $(PRODUCT_OUT)/obj/PACKAGING/target_files_intermediates/$(TARGET_PRODUCT)-target_files.zip: $(ossi_policy_stamp)
endif
