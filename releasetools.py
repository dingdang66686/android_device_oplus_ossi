# SPDX-License-Identifier: Apache-2.0
def FullOTA_Assertions(info):
    # The PEYM00 TWRP port inherits its device name from the donor.
    info.script.AppendExtra('assert(getprop("ro.boot.prjname") == "21061" || abort("Expected OPPO PEYM00 project 21061"));')
