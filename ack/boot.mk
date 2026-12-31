# SPDX-License-Identifier: Apache-2.0
# Use the standard Android boot/recovery and target-files rules. Only the
# Image, MediaTek DTB table and signed modules are produced by Kbuild.
ossi_ack := device/oplus/ossi/ack
ossi_obj := $(OUT_DIR)/ossi-ack/kernel
ossi_env := OSSI_ACK_OBJECTS=$(abspath $(ossi_obj)) PATH=/usr/local/bin:/usr/sbin:/usr/bin:/bin
$(PRODUCT_OUT)/kernel: .KATI_IMPLICIT_OUTPUTS := $(PRODUCT_OUT)/dtb.img $(OSSI_MODULE_FILES)
$(PRODUCT_OUT)/kernel: $(BUILD_DATETIME_FILE) $(addprefix $(ossi_ack)/,kernel.sh modules.sh stage.py modules.list board/ossi.config board/mt6893-ossi.dts)
	$(hide) $(ossi_env) /bin/bash $(ossi_ack)/kernel.sh $(OSSI_GPU)
	$(hide) $(ossi_env) python3 -B $(ossi_ack)/stage.py $(OSSI_GPU) $(OSSI_MODULE_DIR) $(PRODUCT_OUT)/dtb.img
	$(hide) cp $(ossi_obj)/Image.gz $@
