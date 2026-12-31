# Hand-written by bring-up: restore HIDL passthrough impls in /vendor/lib(64)/hw
# that the auto-generated vendor extraction skipped. libhidl's passthrough
# loader scans /vendor/lib(64)/hw non-recursively for <pkg>@<ver>-impl*.so;
# without them the audio HAL aborts ("Could not register Audio Core API"),
# the gralloc HAL exits and other passthrough HALs never register.
#
# Part 1: MTK-specific impls with no soong module -> copy the stock blob.
PRODUCT_COPY_FILES += \
    vendor/oplus/ossi/proprietary/vendor/lib/hw/android.hardware.audio@6.0-impl-mediatek.so:vendor/lib/hw/android.hardware.audio@6.0-impl-mediatek.so \
    vendor/oplus/ossi/proprietary/vendor/lib/hw/android.hardware.audio@7.0-impl-mediatek.so:vendor/lib/hw/android.hardware.audio@7.0-impl-mediatek.so \
    vendor/oplus/ossi/proprietary/vendor/lib/hw/android.hardware.bluetooth@1.1-impl-mediatek.so:vendor/lib/hw/android.hardware.bluetooth@1.1-impl-mediatek.so \
    vendor/oplus/ossi/proprietary/vendor/lib/hw/android.hardware.graphics.allocator@4.0-impl-mediatek.so:vendor/lib/hw/android.hardware.graphics.allocator@4.0-impl-mediatek.so \
    vendor/oplus/ossi/proprietary/vendor/lib/hw/android.hardware.graphics.mapper@4.0-impl-mediatek.so:vendor/lib/hw/android.hardware.graphics.mapper@4.0-impl-mediatek.so \
    vendor/oplus/ossi/proprietary/vendor/lib/hw/memtrack.default.so:vendor/lib/hw/memtrack.default.so \
    vendor/oplus/ossi/proprietary/vendor/lib64/hw/android.hardware.audio@6.0-impl-mediatek.so:vendor/lib64/hw/android.hardware.audio@6.0-impl-mediatek.so \
    vendor/oplus/ossi/proprietary/vendor/lib64/hw/android.hardware.audio@7.0-impl-mediatek.so:vendor/lib64/hw/android.hardware.audio@7.0-impl-mediatek.so \
    vendor/oplus/ossi/proprietary/vendor/lib64/hw/android.hardware.bluetooth@1.1-impl-mediatek.so:vendor/lib64/hw/android.hardware.bluetooth@1.1-impl-mediatek.so \
    vendor/oplus/ossi/proprietary/vendor/lib64/hw/android.hardware.camera.provider@2.6-impl-mediatek.so:vendor/lib64/hw/android.hardware.camera.provider@2.6-impl-mediatek.so \
    vendor/oplus/ossi/proprietary/vendor/lib64/hw/android.hardware.gnss@2.1-impl-mediatek.so:vendor/lib64/hw/android.hardware.gnss@2.1-impl-mediatek.so \
    vendor/oplus/ossi/proprietary/vendor/lib64/hw/android.hardware.graphics.allocator@4.0-impl-mediatek.so:vendor/lib64/hw/android.hardware.graphics.allocator@4.0-impl-mediatek.so \
    vendor/oplus/ossi/proprietary/vendor/lib64/hw/android.hardware.graphics.mapper@4.0-impl-mediatek.so:vendor/lib64/hw/android.hardware.graphics.mapper@4.0-impl-mediatek.so \
    vendor/oplus/ossi/proprietary/vendor/lib64/hw/android.hardware.sensors@2.X-subhal-mediatek.so:vendor/lib64/hw/android.hardware.sensors@2.X-subhal-mediatek.so \
    vendor/oplus/ossi/proprietary/vendor/lib64/hw/memtrack.default.so:vendor/lib64/hw/memtrack.default.so

# Part 2: AOSP modules that soong already builds but the device tree never
# listed in PRODUCT_PACKAGES, so they were absent from vendor.img.
PRODUCT_PACKAGES += \
    android.hardware.audio.effect@6.0-impl \
    android.hardware.audio.effect@7.0-impl \
    android.hardware.bluetooth.audio@2.0-impl \
    android.hardware.bluetooth.audio@2.1-impl \
    android.hardware.gatekeeper@1.0-impl \
    android.hardware.renderscript@1.0-impl \
    android.hardware.soundtrigger@2.3-impl \
    android.hardware.thermal@1.0-impl \
    audio.bluetooth.default \
    audio.r_submix.default \
    audio.usb.default \
    audio_policy.stub \
    consumerir.default \
    sensors.dynamic_sensor_hal

# Part 3: service binaries (and their .rc/.xml) the extractor dropped because
# their names matched AOSP modules; without the composer service SurfaceFlinger
# cannot start, without gatekeeper keystore cannot come up.
# A17 removed the HIDL memtrack@1.0 HAL entirely; the framework now uses the
# AIDL android.hardware.memtrack.IMemtrack, so ship the AOSP AIDL service.
#
# The composer service is NOT requested here: it is requested in
# k9_a17_compat.mk as the AOSP android.hardware.graphics.composer@2.3-service
# (the stock A13 prebuilt was dropped). Requesting the module here too would be
# harmless, but it is kept in one place.
PRODUCT_PACKAGES += \
    android.hardware.gatekeeper@1.0-service \
    android.hardware.hardware_keystore.km41.xml \
    android.hardware.memtrack-service.example \
    applypatch \
    dmabuf_dump \
    vndservice \
    vndservicemanager
