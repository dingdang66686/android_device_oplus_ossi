# SPDX-License-Identifier: Apache-2.0
OSSI_GPU ?= mali
ossi_board := device/oplus/ossi/ack
PRODUCT_PACKAGES += watchdogd
# Device-specific init and profiles precede the inherited factory copies.
PRODUCT_COPY_FILES += \
    $(ossi_board)/ramdisk/task_profiles.json:$(TARGET_COPY_OUT_VENDOR)/etc/task_profiles.json \
    $(ossi_board)/vendor/camerahalserver.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/camerahalserver.rc \
    $(ossi_board)/vendor/vpud.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/vpud.rc \
    $(ossi_board)/vendor/pq.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/vendor.mediatek.hardware.pq@2.2-service.rc \
    $(ossi_board)/vendor/init.SN100x.nfc.rc:$(TARGET_COPY_OUT_ODM)/etc/init/init.SN100x.nfc.rc \
    $(ossi_board)/vendor/init.SN100x.se.rc:$(TARGET_COPY_OUT_ODM)/etc/init/init.SN100x.se.rc \
    $(ossi_board)/vendor/secure-element.rc:$(TARGET_COPY_OUT_ODM)/etc/init/android.hardware.secure_element@1.2-service.rc \
    $(ossi_board)/vendor/widevine.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/android.hardware.drm@1.4-service.widevine.rc \
    $(ossi_board)/vendor/init.cccimdinit.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/init.cccimdinit.rc \
    $(ossi_board)/vendor/vibrator-default.rc:$(TARGET_COPY_OUT_ODM)/etc/init/vibrator-default.rc
PRODUCT_COPY_FILES += $(ossi_board)/ramdisk/ueventd.ossi.rc:$(TARGET_COPY_OUT_VENDOR)/etc/ueventd.rc
PRODUCT_COPY_FILES += \
    $(ossi_board)/hal.conf:$(TARGET_COPY_OUT_VENDOR)/etc/sensors/hals.conf \
    $(ossi_board)/ramdisk/ossi-sensors.so:$(TARGET_COPY_OUT_VENDOR)/lib64/egl/ossi-sensors.so \
    $(ossi_board)/ramdisk/ossi-audio.so:$(TARGET_COPY_OUT_VENDOR)/lib/hw/audio.primary.ossi.so \
    $(ossi_board)/ramdisk/tfavib_platform.config:$(TARGET_COPY_OUT_ODM)/etc/tfavib_platform.config \
    $(ossi_board)/ramdisk/face-camera.so:$(TARGET_COPY_OUT_VENDOR)/lib64/egl/face/libcamera2ndk_vendor.so \
    $(ossi_board)/ramdisk/media_mdp.xml:$(TARGET_COPY_OUT_VENDOR)/etc/media_codecs_c2.xml \
    $(ossi_board)/ramdisk/lib/firmware/regulatory.db:$(TARGET_COPY_OUT_VENDOR)/firmware/regulatory.db \
    $(ossi_board)/ramdisk/lib/firmware/regulatory.db.p7s:$(TARGET_COPY_OUT_VENDOR)/firmware/regulatory.db.p7s
ifeq ($(OSSI_GPU),mali)
# Use Mali directly. Leave RenderEngine backend unset for Graphite selection.
PRODUCT_VENDOR_PROPERTIES += ro.hardware.egl=mali ro.hardware.vulkan=mali debug.hwui.renderer=skiavk
PRODUCT_COPY_FILES += $(ossi_board)/gpu/mali/egl/libgpud_shim.so:$(TARGET_COPY_OUT_VENDOR)/lib64/egl/libgpud_shim.so
else
PRODUCT_VENDOR_PROPERTIES += ro.hardware.egl=mesa ro.hardware.vulkan=panfrost
PRODUCT_COPY_FILES += $(ossi_board)/ramdisk/vulkan32.mali.so:$(TARGET_COPY_OUT_VENDOR)/lib/hw/vulkan.panfrost.so \
    $(ossi_board)/ramdisk/vulkan.mali.so:$(TARGET_COPY_OUT_VENDOR)/lib64/hw/vulkan.panfrost.so \
    $(ossi_board)/ramdisk/libEGL_meow.so:$(TARGET_COPY_OUT_VENDOR)/lib64/egl/libEGL_mesa.so \
    $(ossi_board)/ramdisk/libGLESv1_CM_meow.so:$(TARGET_COPY_OUT_VENDOR)/lib64/egl/libGLESv1_CM_mesa.so \
    $(ossi_board)/ramdisk/libGLESv2_meow.so:$(TARGET_COPY_OUT_VENDOR)/lib64/egl/libGLESv2_mesa.so
PRODUCT_COPY_FILES += $(ossi_board)/ramdisk/libgallium_dri.so:$(TARGET_COPY_OUT_VENDOR)/lib64/egl/libgallium_dri.so \
    $(ossi_board)/ramdisk/lib/firmware/valhall-1691526.wa:$(TARGET_COPY_OUT_VENDOR)/firmware/valhall-1691526.wa
endif
PRODUCT_COPY_FILES += device/oplus/ossi/rootdir/etc/tee.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/tee.rc
PRODUCT_COPY_FILES += device/oplus/ossi/rootdir/etc/trustonic.rc:$(TARGET_COPY_OUT_VENDOR)/etc/init/trustonic.rc
PRODUCT_COPY_FILES += $(ossi_board)/product/org.lineageos.aperture.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/permissions/org.lineageos.aperture.xml
