#
# MediaTek IMS stack, ported from the stock ColorOS 13.1 (Android 13) image.
#
# Without this the device has no IMS implementation at all: the AOSP 14
# framework has no IMS service registered for the MTK modem, so VoLTE/VoNR is
# unavailable and outgoing CS calls fail ("cannot connect to mobile network").
#

# The MTK jars were boot classpath jars on the stock image and are referenced by
# the stock ImsService without a <uses-library> declaration, so they must stay
# on the boot classpath.
#
# mediatek-ims-extension-plugin is deliberately NOT a boot jar. The stock
# ImsService loads it at runtime through its own PathClassLoader:
#   com.mediatek.ims.plugin.ExtensionFactory
#       new PathClassLoader("/system/framework/mediatek-ims-extension-plugin.jar",
#                           mContext.getClassLoader())
# If the same jar is ALSO on the boot classpath, Android 14's class-access check
# (mirror::Class::CanAccess -> IsInSamePackage, which requires an identical class
# loader) resolves the outer class from the boot class loader but the anonymous
# inner class from the plugin loader. That throws IllegalAccessError from
# MtkMmTelFeature.createCallSession -> ImsCallSessionProxy.getImsExtSelfActivator
# -> ExtensionPluginFactoryImpl.makeImsSelfActivator, aborting every outgoing
# IMS call (the session then stays "callId:[UNINITIALIZED]" and the call never
# connects). Keeping the jar only on the plugin's own class loader fixes it.
PRODUCT_BOOT_JARS += \
    mediatek-common \
    mediatek-ims-base \
    mediatek-ims-common \
    mediatek-telephony-base \
    oplus-ims-aidl

PRODUCT_PACKAGES += \
    ImsService \
    mediatek-common \
    mediatek-ims-base \
    mediatek-ims-common \
    mediatek-telephony-base \
    mediatek-ims-extension-plugin \
    oplus-ims-aidl \
    privapp-permissions-com.mediatek.ims \
    com.mediatek.ims.config \
    mtk-ims-overlay \
    mtk-ims-telephony-overlay

# Native IMS / video-telephony libraries (stock /system/lib64). Without
# libmtk_vt_wrapper the stock ImsService aborts on startup when it calls
# System.loadLibrary("mtk_vt_wrapper"); the rest are its media dependencies.
#
# libhidltransport is NOT here as a prebuilt: the asset is the AOSP stub module
# (libhidltransport / libhwbinder were merged into libhidlbase on Android 14).
# This product does not inherit generic_system.mk, so only the .vendor variant
# (from compat_libs.mk) is present; the app class-loader namespace needs the
# /system one, exactly as on ColorOS.
PRODUCT_PACKAGES += \
    libhidltransport \
    libmtk_vt_wrapper \
    libmtk_vt_service \
    libimsma \
    libimsma_rtp \
    libimsma_adapt \
    libimsma_socketwrapper \
    libvcodec_cap \
    libvcodec_capenc \
    libcomutils \
    libsignal_mtk \
    libsink_mtk \
    libsource \
    libvt_avsync

# Expose VoLTE / ViLTE / WiFi calling in the UI, and gate them on the MTK IMS
# stack instead of AOSP's (empty) carrier-provisioning defaults.
PRODUCT_PRODUCT_PROPERTIES += \
    persist.dbg.volte_avail_ovr=1 \
    persist.dbg.vt_avail_ovr=1 \
    persist.dbg.wfc_avail_ovr=1
