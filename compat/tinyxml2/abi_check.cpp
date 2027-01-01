// SPDX-FileCopyrightText: The LineageOS Project
// SPDX-License-Identifier: Apache-2.0
#include "tinyxml2.h"

// The stock MediaTek callers allocate XMLDocument in their own stack frames.
static_assert(TINYXML2_MAJOR_VERSION == 9 && TINYXML2_MINOR_VERSION == 0 &&
              TINYXML2_PATCH_VERSION == 0, "Review the PEYM00 XML ABI before upgrading");
static_assert(sizeof(tinyxml2::XMLDocument) == (sizeof(void*) == 8 ? 776 : 448),
              "Unexpected XMLDocument size for PEYM00 vendor libraries");
