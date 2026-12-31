# Android IDs that AOSP's android_filesystem_config.h does not define but that
# the stock OPPO/MTK init scripts reference (pulled in via TARGET_FS_CONFIG_GEN).
#
# The range 2900-2999 is reserved for the vendor partition, so this AID lands in
# /vendor/etc/passwd and is also auto-aliased as oem_2901.

[AID_VENDOR_QTI_DIAG]
value: 2901
