# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
"""Filename checks for known exclusions. See docs/submission.md for review scope."""
from pathlib import PurePosixPath

PREFIXES = ("libmegface", "libmegjpeg", "libmegskeleton", "libmegvii", "libmgbeauty", "libmgface")
# Additional PEYM00 algorithms and consumers linked to libstfd_mobile_api.
EXCLUDED = {
    "libstblur_api.so", "libstblur_capture_api.so", "libstface_fd_api.so",
    "libstfaceunlockppl.so", "libstfd_mobile_api.so", "libfdclite.so",
    "libfacedistortioncorrection.so",
}


def excluded(path):
    name = PurePosixPath(path).name.lower()
    return name.endswith(".lic") or name.startswith(PREFIXES) or name in EXCLUDED
