#
# Vendor compatibility: restore HIDL/AIDL libraries that the Lineage
# extraction step skipped (treated as source-provided) but that Android 14
# no longer installs to /vendor, while prebuilt vendor/odm binaries still
# need them in the vendor linker namespace.
#
# Libraries that AOSP still builds are requested through Soong vendor
# variants (so no PRODUCT_COPY_FILES rule collides with Soong).
# Pure stock ColorOS 13.1 / v31 VNDK blobs are copied below.
#
PRODUCT_PACKAGES += \
    android.frameworks.cameraservice.common@2.0.vendor \
    android.frameworks.cameraservice.device@2.0.vendor \
    android.frameworks.cameraservice.device@2.1.vendor \
    android.frameworks.cameraservice.service@2.0.vendor \
    android.frameworks.cameraservice.service@2.1.vendor \
    android.frameworks.cameraservice.service@2.2.vendor \
    android.frameworks.sensorservice@1.0.vendor \
    android.hardware.audio.common-util.vendor \
    android.hardware.audio.common@5.0.vendor \
    android.hardware.audio.common@6.0-util.vendor \
    android.hardware.audio.common@6.0.vendor \
    android.hardware.audio.common@7.0-enums.vendor \
    android.hardware.audio.common@7.0-util.vendor \
    android.hardware.audio.common@7.0.vendor \
    android.hardware.audio.effect@6.0.vendor \
    android.hardware.audio.effect@7.0.vendor \
    android.hardware.audio@6.0.vendor \
    android.hardware.audio@7.0.vendor \
    android.hardware.audio@7.0-util.vendor \
    android.hardware.biometrics.common-V1-ndk_platform.vendor \
    android.hardware.biometrics.face-V1-ndk_platform.vendor \
    android.hardware.biometrics.fingerprint@2.1.vendor \
    android.hardware.biometrics.fingerprint@2.2.vendor \
    android.hardware.biometrics.fingerprint@2.3.vendor \
    android.hardware.bluetooth.audio@2.0.vendor \
    android.hardware.bluetooth.audio@2.1.vendor \
    android.hardware.bluetooth@1.0.vendor \
    android.hardware.bluetooth@1.1.vendor \
    android.hardware.camera.common@1.0.vendor \
    android.hardware.camera.device@1.0.vendor \
    android.hardware.camera.device@3.2.vendor \
    android.hardware.camera.device@3.3.vendor \
    android.hardware.camera.device@3.4.vendor \
    android.hardware.camera.device@3.5.vendor \
    android.hardware.camera.device@3.6.vendor \
    android.hardware.camera.device@3.7.vendor \
    android.hardware.camera.metadata@3.2.vendor \
    android.hardware.camera.metadata@3.3.vendor \
    android.hardware.camera.metadata@3.4.vendor \
    android.hardware.camera.metadata@3.5.vendor \
    android.hardware.camera.metadata@3.6.vendor \
    android.hardware.camera.provider@2.4.vendor \
    android.hardware.camera.provider@2.5.vendor \
    android.hardware.camera.provider@2.6.vendor \
    android.hardware.camera.provider@2.7.vendor \
    android.hardware.common-V2-ndk_platform.vendor \
    android.hardware.drm@1.0.vendor \
    android.hardware.drm@1.1.vendor \
    android.hardware.drm@1.2.vendor \
    android.hardware.drm@1.3.vendor \
    android.hardware.drm@1.4.vendor \
    android.hardware.gnss-V1-ndk_platform.vendor \
    android.hardware.gnss.measurement_corrections@1.0.vendor \
    android.hardware.gnss.measurement_corrections@1.1.vendor \
    android.hardware.gnss.visibility_control@1.0.vendor \
    android.hardware.gnss@1.0.vendor \
    android.hardware.gnss@1.1.vendor \
    android.hardware.gnss@2.0.vendor \
    android.hardware.gnss@2.1.vendor \
    android.hardware.graphics.common-V2-ndk_platform.vendor \
    android.hardware.keymaster-V3-ndk_platform.vendor \
    android.hardware.keymaster@3.0.vendor \
    android.hardware.keymaster@4.0.vendor \
    android.hardware.keymaster@4.1.vendor \
    android.hardware.light-V1-ndk_platform.vendor \
    android.hardware.media.c2@1.0.vendor \
    android.hardware.media.c2@1.1.vendor \
    android.hardware.media.c2@1.2.vendor \
    android.hardware.neuralnetworks@1.0.vendor \
    android.hardware.neuralnetworks@1.1.vendor \
    android.hardware.neuralnetworks@1.2.vendor \
    android.hardware.neuralnetworks@1.3.vendor \
    android.hardware.nfc@1.0.vendor \
    android.hardware.nfc@1.1.vendor \
    android.hardware.nfc@1.2.vendor \
    android.hardware.power-V2-ndk_platform.vendor \
    android.hardware.power.stats-V1-ndk_platform.vendor \
    android.hardware.power@1.0.vendor \
    android.hardware.power@1.1.vendor \
    android.hardware.power@1.2.vendor \
    android.hardware.radio.config@1.0.vendor \
    android.hardware.radio.config@1.1.vendor \
    android.hardware.radio.config@1.2.vendor \
    android.hardware.radio.config@1.3.vendor \
    android.hardware.radio@1.2.vendor \
    android.hardware.radio@1.3.vendor \
    android.hardware.radio@1.4.vendor \
    android.hardware.radio@1.5.vendor \
    android.hardware.radio@1.6.vendor \
    android.hardware.secure_element@1.0.vendor \
    android.hardware.secure_element@1.1.vendor \
    android.hardware.secure_element@1.2.vendor \
    android.hardware.security.keymint-V1-ndk_platform.vendor \
    android.hardware.security.secureclock-V1-ndk_platform.vendor \
    android.hardware.sensors@1.0.vendor \
    android.hardware.sensors@2.0-ScopedWakelock.vendor \
    android.hardware.sensors@2.0.vendor \
    android.hardware.sensors@2.1.vendor \
    android.hardware.soundtrigger@2.1.vendor \
    android.hardware.soundtrigger@2.2.vendor \
    android.hardware.soundtrigger@2.3.vendor \
    android.hardware.tetheroffload.config@1.0.vendor \
    android.hardware.tetheroffload.control@1.0.vendor \
    android.hardware.tetheroffload.control@1.1.vendor \
    android.hardware.thermal@1.0.vendor \
    android.hardware.thermal@2.0.vendor \
    android.hardware.usb.gadget@1.0.vendor \
    android.hardware.usb.gadget@1.1.vendor \
    android.hardware.usb@1.0.vendor \
    android.hardware.usb@1.1.vendor \
    android.hardware.usb@1.2.vendor \
    android.hardware.usb@1.3.vendor \
    android.hardware.vibrator-V2-ndk_platform.vendor \
    android.hardware.wifi@1.0.vendor \
    android.hardware.wifi@1.1.vendor \
    android.hardware.wifi@1.2.vendor \
    android.hardware.wifi@1.3.vendor \
    android.hardware.wifi@1.4.vendor \
    android.hardware.wifi@1.5.vendor \
    android.hardware.wifi.hostapd@1.0.vendor \
    android.hardware.wifi.hostapd@1.1.vendor \
    android.hardware.wifi.hostapd@1.2.vendor \
    android.hardware.wifi.hostapd@1.3.vendor \
    android.hardware.wifi.supplicant@1.0.vendor \
    android.hardware.wifi.supplicant@1.1.vendor \
    android.hardware.wifi.supplicant@1.2.vendor \
    android.hardware.wifi.supplicant@1.3.vendor \
    android.hardware.wifi.supplicant@1.4.vendor \
    android.hidl.allocator@1.0.vendor \
    android.system.wifi.keystore@1.0.vendor \
    audioclient-types-aidl-cpp.vendor \
    camera.device@3.2-impl \
    camera.device@3.3-impl \
    ese_spi_nxp \
    framework-permission-aidl-cpp.vendor \
    libalsautils \
    libaudioclient_aidl_conversion.vendor \
    libaudiofoundation.vendor \
    libavservices_minijail_vendor \
    libcamera2ndk_vendor \
    libchrome.vendor \
    libcodec2_hidl@1.0.vendor \
    libcodec2_hidl@1.1.vendor \
    libcodec2_hidl@1.2.vendor \
    libcodec2_hidl_plugin \
    libcodec2_soft_common.vendor \
    libcodec2_vndk.vendor \
    libcppbor_external.vendor \
    libcppcose_rkp.vendor \
    libdrm.vendor \
    libflatbuffers-cpp.vendor \
    libhidltransport.vendor \
    libhwbinder.vendor \
    libkeymaster4.vendor \
    libkeymaster41.vendor \
    libkeymaster4_1support.vendor \
    libkeymaster4support.vendor \
    libkeymaster_messages.vendor \
    libkeymaster_portable.vendor \
    libkeystore-engine-wifi-hidl \
    libkeystore-wifi-hidl \
    libnbaio_mono \
    libpcap.vendor \
    libprotobuf-cpp-full-3.9.1-vendorcompat \
    libprotobuf-cpp-lite-3.9.1-vendorcompat \
    libpuresoftkeymasterdevice.vendor \
    libruy.vendor \
    libsfplugin_ccodec_utils.vendor \
    libshmemcompat.vendor \
    libshmemutil.vendor \
    libsoft_attestation_cert.vendor \
    libstagefright_bufferpool@2.0.1.vendor \
    libstagefright_softomx.vendor \
    libtextclassifier_hash.vendor \
    libtinycompress \
    shared-file-region-aidl-cpp.vendor \
    vendor.nxp.nxpese@1.0.vendor \
#
#
# libsensorndkbridge / libwifi-hal: the AOSP Android 14 rebuilds are ABI-
# incompatible with the MTK proprietary blobs, so they are replaced by stock
# MTK prebuilts via the Soong source/prebuilt mechanism (see Android.bp:
# `source_module_name` + `prefer`). At the make layer the prebuilt modules are
# exposed under the SOURCE names below, so we must request those exact names
# here (NOT the internal `*_stock` names, and NOT PRODUCT_COPY_FILES).
#
PRODUCT_PACKAGES += \
    libsensorndkbridge \
    libwifi-hal
#
# libwpa_sk_dup_compat: re-exports the legacy BoringSSL `sk_dup` symbol that the
# stock MTK wpa_supplicant blob needs. The binary is patched (DT_NEEDED) to load
# it; see wpa_compat/ and STATE.md.
#
PRODUCT_PACKAGES += \
    libwpa_sk_dup_compat
#
# libprocessgroup_compat: re-exports the plain-C `SetTaskProfiles` symbol that
# A17 libprocessgroup dropped (only the C++ span / initializer_list overloads
# remain). The stock MTK hwcomposer.mt6893 blob is patched (DT_NEEDED) to load
# it; see processgroup_compat/ and STATE.md.
#
PRODUCT_PACKAGES += \
    libprocessgroup_compat
#
# composer: the stock ColorOS 13.1 composer_a13_* prebuilts were removed -- the
# AOSP android.hardware.graphics.composer@2.3-service + AOSP A17
# interface/-resources libs drive the MTK hwcomposer blob fine. Requested in
# k9_a17_compat.mk; see Android.bp for the (mis-)diagnosis history.
#
#
# android.hardware.light@2.0: the AOSP HIDL light interface was removed in A17
# (hardware/interfaces/light now only ships aidl). The stock ColorOS 13.1
# /vendor/bin/factory binary still links the HIDL lib, so copy the stock blob.
# The actual lights HAL runs as the stock AIDL lights-service.mediatek, which
# uses android.hardware.light-V1-ndk_platform.so (requested above).
#
PRODUCT_COPY_FILES += \
    vendor/oplus/ossi/compat_libs/vendor/lib64/android.hardware.light@2.0.so:$(TARGET_COPY_OUT_VENDOR)/lib64/android.hardware.light@2.0.so

# The biometrics common/face AIDL stubs are rebuilt by Soong and requested via
# PRODUCT_PACKAGES above; copying the stock blobs here would collide with the
# Soong install rules in installs-lineage_ossi.mk.
PRODUCT_COPY_FILES += \
    vendor/oplus/ossi/compat_libs/vendor/lib64/hw/android.hardware.gnss-impl-mediatek.so:$(TARGET_COPY_OUT_VENDOR)/lib64/hw/android.hardware.gnss-impl-mediatek.so \
    vendor/oplus/ossi/compat_libs/vendor/lib64/android.hardware.power-service-mediatek.so:$(TARGET_COPY_OUT_VENDOR)/lib64/android.hardware.power-service-mediatek.so \
    vendor/oplus/ossi/compat_libs/vendor/lib/libc++_shared.so:$(TARGET_COPY_OUT_VENDOR)/lib/libc++_shared.so \
    vendor/oplus/ossi/compat_libs/vendor/lib64/libc++_shared.so:$(TARGET_COPY_OUT_VENDOR)/lib64/libc++_shared.so \
    vendor/oplus/ossi/compat_libs/vendor/lib/libpixelflinger.so:$(TARGET_COPY_OUT_VENDOR)/lib/libpixelflinger.so \
    vendor/oplus/ossi/compat_libs/vendor/lib64/libpixelflinger.so:$(TARGET_COPY_OUT_VENDOR)/lib64/libpixelflinger.so \
    vendor/oplus/ossi/compat_libs/vendor/lib/libstdc++.so:$(TARGET_COPY_OUT_VENDOR)/lib/libstdc++.so \
    vendor/oplus/ossi/compat_libs/vendor/lib64/libstdc++.so:$(TARGET_COPY_OUT_VENDOR)/lib64/libstdc++.so
