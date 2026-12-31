# SPDX-License-Identifier: Apache-2.0
OSSI_GPU ?= mali
ifneq ($(OSSI_GPU),mali)
ifneq ($(OSSI_GPU),panfrost)
$(error OSSI_GPU must be mali or panfrost)
endif
endif

OSSI_MODULE_DIR := $(OUT_DIR)/ossi-ack/modules/$(OSSI_GPU)
OSSI_MODULE_NAMES := $(shell cut -d' ' -f1 device/oplus/ossi/ack/modules.list)
ifeq ($(OSSI_GPU),mali)
OSSI_MODULE_NAMES := $(filter-out panfrost.ko gpu-sched.ko,$(OSSI_MODULE_NAMES))
else
OSSI_MODULE_NAMES := $(filter-out mali_kbase.ko,$(OSSI_MODULE_NAMES))
endif
OSSI_MODULE_FILES := $(addprefix $(OSSI_MODULE_DIR)/,$(OSSI_MODULE_NAMES))
BOARD_GENERIC_RAMDISK_KERNEL_MODULES := $(OSSI_MODULE_DIR)/ufs-mediatek.ko
# Recovery runs without vendor, including while replacing the vendor image.
# Load storage first, then the PMIC, USB, display pipeline and local input.
OSSI_RECOVERY_MODULES := mt6397 mt6359-regulator mtu3 spmi-mtk-pmif \
    drm_dma_helper drm_display_helper clk-mt6893-mm mtk-cmdq-mailbox \
    mtk-cmdq-helper mtk-mmsys mtk-mutex ossi_dvfsrc \
    clk-mt6893-video mt6893-video-pd mtk-smi mtk_iommu \
    phy-mtk-mipi-dsi-drv i2c-mt65xx mt6360-core mt6360-regulator fan53870 \
    mediatek-drm panel-samsung-ams643ye04 mt6315-regulator lvts_thermal \
    ossi-recovery-auxadc thermal-generic-adc rtc-mt6397 mtk-pmic-keys edt-ft5x06
# MTU3 starts disconnected. Only the Type-C/charger stack can announce
# a data-capable host to the UDC. Include its ADC and gauge providers.
OSSI_RECOVERY_MODULES += kfifo_buf industrialio-triggered-buffer \
    mt6359-auxadc mt6360-adc mt6359p_battery mtk_battery_manager ossi-oplus-chg
BOARD_RECOVERY_KERNEL_MODULES := $(BOARD_GENERIC_RAMDISK_KERNEL_MODULES) \
    $(addprefix $(OSSI_MODULE_DIR)/,$(addsuffix .ko,$(OSSI_RECOVERY_MODULES)))
# Android already registers this provider as part of ossi-md.
BOARD_VENDOR_KERNEL_MODULES := $(filter-out $(BOARD_GENERIC_RAMDISK_KERNEL_MODULES) \
    $(OSSI_MODULE_DIR)/ossi-recovery-auxadc.ko,$(OSSI_MODULE_FILES))
BOARD_DO_NOT_STRIP_GENERIC_RAMDISK_MODULES := true
BOARD_DO_NOT_STRIP_RECOVERY_MODULES := true
BOARD_DO_NOT_STRIP_VENDOR_MODULES := true
BOARD_VENDOR_KERNEL_MODULES_OPTIONS_FILE := device/oplus/ossi/ack/modules.options
# Other modules need firmware, mounted filesystems or initialized services.
OSSI_EARLY_VENDOR := mt6397 mt6359-regulator mtu3 mcDrvModule ossi-rpmb \
    spmi-mtk-pmif drm_dma_helper drm_display_helper clk-mt6893-mm \
    mtk-cmdq-mailbox mtk-cmdq-helper mtk-mmsys mtk-mutex ossi_dvfsrc \
    clk-mt6893-video mt6893-video-pd mtk-smi mtk_iommu phy-mtk-mipi-dsi-drv \
    i2c-mt65xx mt6360-core mt6360-regulator fan53870 mediatek-drm \
    panel-samsung-ams643ye04 mt6315-regulator lvts_thermal thermal-generic-adc \
    $(if $(filter mali,$(OSSI_GPU)),mali_kbase,gpu-sched panfrost) \
    rtc-mt6397 mtk-pmic-keys edt-ft5x06 kfifo_buf industrialio-triggered-buffer \
    mt6359-auxadc mt6360-adc mt6359p_battery mtk_battery_manager ossi-oplus-chg \
    ossi-scp-ipi ossi-scp ossi-hub ossi-md ossi-speakers ossi-haptic \
    snd-soc-mt6359 ossi-afe ossi-fp-id gf_tee ossi-sn-nci rfkill cfg80211 \
    pmic_lbat_service pwrseq-mt6893
BOARD_VENDOR_KERNEL_MODULES_LOAD := $(addprefix $(OSSI_MODULE_DIR)/,$(addsuffix .ko,$(OSSI_EARLY_VENDOR)))
