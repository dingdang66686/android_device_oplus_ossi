# SPDX-License-Identifier: Apache-2.0
# Keep the device contexts. Android 17 installs former VNDK-SP libraries
# directly in vendor/lib{,64}, outside the old VNDK APEX.
NR == FNR { seen[$1] = 1; print; next }
$2 == "u:object_r:same_process_hal_file:s0" && !seen[$1] && \
    index($1, "/(vendor|system/vendor)/lib(64)?/") == 1 && NF == 2 {
    name = substr($1, length("/(vendor|system/vendor)/lib(64)?/") + 1)
    if (index(name, "/") == 0) print
}
# MT6893 also installs the identical libdpframework dependency at the top level.
END {
    path = "/vendor/lib(64)?/libaiselector\\.so"
    if (!seen[path]) print path, "u:object_r:same_process_hal_file:s0"
}
