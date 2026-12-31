#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Sourced from kernel.sh under the same lock and compiler environment.
work=$obj/ossi-modules
vendor=$PWD/kernel_modules_6.6/kernel
device=$vendor/kernel_device_modules-6.6
stage_sources "$src/../modules" "$work"
export OSSI_ROOT=$PWD OSSI_MODULES=$work
build_module() {
    local dir=$1
    shift
    echo "Building ossi/$dir"
    kbuild M="$work/$dir" -Otarget "$@" modules
}
build_module ipi
build_module scp
build_module hub KBUILD_EXTRA_SYMBOLS="$work/scp/Module.symvers $work/ipi/Module.symvers"
build_module md
build_module usip
build_module gauge
build_module policy OSSI_BOARD=1
build_module amp
build_module codec
build_module afe KBUILD_EXTRA_SYMBOLS="$work/codec/Module.symvers $work/amp/Module.symvers"
build_module tee
build_module cpu
build_module thermal
build_module ntc
build_module fingerprint VENDOR="$vendor/vendor/oplus/kernel" OSSI_FP_TP_RELAY=0
build_module nfc
build_module ese CONFIG_NXP_ESE_P73=m KBUILD_EXTRA_SYMBOLS="$work/nfc/Module.symvers"
build_module media
build_module camera
build_module camera/sensors

conn=$work/conn
base=(DEVICE_MODULES_PATH="$device" CONFIG_MTK_COMBO=m
      CONFIG_MTK_COMBO_CHIP_CONSYS_6893=y TARGET_BUILD_VARIANT=user)
build_module conn "${base[@]}" KO_CODE_PATH="$conn/conninfra" KBUILD_EXTRA_SYMBOLS="$work/md/Module.symvers"
common="-I$device/include -I$device/include/uapi -Wno-error=missing-prototypes"
common+=" -DCONFIG_MTK_COMBO_MODULE=1 -DCONFIG_MTK_COMBO_CHIP_CONSYS_6893=1"
for name in adaptor gen4m; do
    symbols=$conn/Module.symvers
    opts=(MODULE_NAME=wmt_chrdev_wifi_connac2 CONNAC_VER=2_0)
    if [[ $name == gen4m ]]; then
        symbols+=" $conn/adaptor/Module.symvers"
        opts=(MODULE_NAME=wlan_drv_gen4m_6893 SEGMENT=SP CONFIG_MTK_CONNSYS_DEDICATED_LOG_PATH=y)
    fi
    build_module conn/$name "${base[@]}" TOP="$vendor" KO_PATH="$conn/$name" KO_CODE_PATH="$conn/$name" \
        CONFIG_MTK_SUPPORT_OS=linux CONFIG_PMIC_LBAT_SERVICE=m CONFIG_MTK_EMI_LEGACY=m \
        KCFLAGS="$common -DCONFIG_MTK_EMI_LEGACY_MODULE=1 -DCONFIG_PMIC_LBAT_SERVICE_MODULE=1" \
        KBUILD_EXTRA_SYMBOLS="$symbols" "${opts[@]}"
done
for name in btif connfem bt/6893; do
    symbols=$conn/Module.symvers
    if [[ $name == bt/6893 ]]; then
        symbols+=" $conn/btif/Module.symvers $conn/connfem/Module.symvers"
    fi
    build_module conn/$name "${base[@]}" TOP="$vendor" KO_PATH="$conn/$name" KO_CODE_PATH="$conn/$name" \
        CONFIG_MTK_BTIF=m CONN_INFRA_SRC="$conn/conninfra" CONNFEM_SRC="$conn/connfem" BTIF_SRC="$conn/btif" \
        KCFLAGS="-I$conn/btif/common/inc -I$conn/btif/common/plat_inc $common -DCONFIG_MTK_BTIF_MODULE=1" \
        KBUILD_EXTRA_SYMBOLS="$symbols"
done
build_module conn/gps/data_link/plat/v010 "${base[@]}" KO_PATH="$conn/gps/data_link/plat/v010" \
    CONFIG_MTK_GPS_SUPPORT=y CONFIG_MTK_EMI_LEGACY=m CONNINFRA_SRC_FOLDER="$conn/conninfra" \
    KCFLAGS="$common -DCONFIG_MTK_EMI_LEGACY_MODULE=1" KBUILD_EXTRA_SYMBOLS="$conn/Module.symvers"
