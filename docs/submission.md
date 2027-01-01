<!-- SPDX-FileCopyrightText: The LineageOS Project -->
<!-- SPDX-License-Identifier: Apache-2.0 -->

# PEYM00 device submission checklist

This port is unofficial. No new Android image has been built from the current
sources. Handset results in the manifest describe the earlier A317r4 build.

Review against the [device charter](https://github.com/LineageOS/charter/blob/main/device-support-requirements.md),
[repository requirements](https://wiki.lineageos.org/submission_expectations)
and [submission process](https://wiki.lineageos.org/submitting_device).
Reviewers need a reproducible vendor tree, the real history of the work and
a human maintainer who can explain it and has tested the required features.

## Source and input status

| Area | Available now | Still required |
| --- | --- | --- |
| Stock files | [Raw ColorOS paths](../proprietary-files.txt), source and result SHA-256 values, [installation](inputs.md) and [source notes](recovery.md) | Derive the exact vendor tree from a single installed release. Convert remaining custom extraction and pre-generated build rules to the common extract-utils workflow or document the full exception. The [four donor pins](../proprietary-files-extra.txt) include both GLES hashes. Confirm donor image fingerprints and [distribution evidence](vendor.md). |
| Fresh build | Five HALs and the Mali shim have Soong rules. Static reconstruction checked 6,123 of 6,125 destinations plus six board inputs. | Run the DT and IMS recipes, build from a fresh checkout with authorized inputs and verify the resulting target-files and OTA. |
| Camera and face | Removed three license files, two MegFace libraries and ten additional algorithm or dependent libraries. Input and target-files checks reject the known paths. | Check dynamically loaded features, camera modes, face enrollment, authentication and fallback. Resolve the [11 remaining review holds](vendor.md#evidence-and-remaining-review). A filename check cannot certify provenance. |
| Platform | The [roomservice dependency](../lineage.dependencies) names only LineageOS hardware/oplus. The manifest supplies the pinned tree and patches. | Rebase shared changes for Gerrit review. Verify the current common platform choices, standard breakfast workflow and kernel history. |
| SELinux | Development userdebug still uses permissive mode. | Verify enforcing boot, no permissive domains and device behavior in enforcing mode. |
| Authorship | New AI-assisted changes carry the assistance trailer. | Audit the public snapshot against original histories and preserve authorship, license notices and Change-Ids. Earlier snapshots and permissive development history do not meet submission requirements. Do not manufacture commit history. |
| Hardware | A317r4 upgrade and recovery observations are listed in the [status report](https://github.com/dingdang66686/android_manifest_ossi/blob/lineage-24.0/STATUS.md). | Test a clean build, recovery installation, encrypted data, OTA upgrade and the complete charter feature list on this revision. Include calls, data, Wi-Fi, GPS, audio, sensors, biometrics, media and camera. |

## Local checks

Run from the directory containing the five matched checkouts.

```bash
bash android_manifest_ossi/test.sh --static
python3 -B -m unittest discover -s android_device_oplus_ossi/tests
python3 android_device_oplus_ossi/extract-files.py install "$LOS" \
    --stock "$STOCK" --ims-apk "$IMS_APK" --agate-vendor "$AGATE_VENDOR" --check-sources
```

The first two commands require no private files. The last command uses
[authorized local inputs](inputs.md). Keep all private material outside
the source repositories. Use a new vendor staging directory when changing
profiles. Avoid copying the full legacy private checkout into a build.

The [LineageOS AI policy](https://github.com/LineageOS/charter/blob/main/ai-coding-assistants.md)
requires human review and attribution. Entirely AI-generated contributions
need an additional human reviewer. The human maintainer must personally
handle submission and review correspondence.
