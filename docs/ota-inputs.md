# Recover the 28 Mali inputs from the A317r4 full OTA

Use [extract-ota.py](../extract-ota.py) if you already have an authorized,
verified copy of the signed **full** A317r4 package. The helper only accepts
the following file contents. It checks the SHA-256 of the entire file before
opening the ZIP. The digest identifies a specific previously verified release.
Verify the origin and signature of your copy independently.

```text
d844891cb0d10cce606852f6135a9306a47498983da88fbbce819390156c290d  lineage-24.0-A317r4-UNOFFICIAL-ossi.zip
```

This route supplies the same 28 items as a matching installed LineageOS
dump. The other 6,121 inputs still require an authorized PEYM00 ColorOS
dump. A target-files archive already works directly with
[restore-inputs.py](inputs.md). Other OTAs, including repacked or re-signed
copies, will fail the digest check.

## Requirements

Use a Linux host with Python 3.11+, the Brotli runtime library
`libbrotlidec.so.1`, `debugfs` from e2fsprogs, DTC 1.7.2 and JDK 17.
The subsequent installer also needs patchelf 0.18.0. No phone or elevated
permissions are required.

Choose a new private output directory outside all source repositories.
Its parent filesystem must support sparse files and have at least 2.5 GiB
free in addition to the package. The temporary images live beside the
output. The largest logical partition spans 3 GiB, with about 2.07 GiB
of new blocks. The helper processes one partition at a time. Only about
58 MiB of selected files remain after extraction.

## Run offline

From the directory containing the sibling repositories, set `OTA` to the
full ZIP, `LINEAGE_FILES` to the new output directory, `STOCK` to your
ColorOS dump and `WORK` to the workspace root.

```bash
D="$PWD/android_device_oplus_ossi"
LOS="$WORK/los/lineage-24"
python3 -B "$D/extract-ota.py" "$OTA" --output "$LINEAGE_FILES"
python3 -B "$D/restore-inputs.py" "$LOS" --stock "$STOCK" \
    --mali --lineage "$LINEAGE_FILES" --dry-run
```

Expect 28 verified OTA inputs followed by 6,149 verified source files.
Continue with the [Mali installation instructions](inputs.md) when ready.
Keep the extracted directory private. The full 6,169-file profile and
its separate vendor revision lock are unchanged.

The helper reads the board table from boot.img. It streams Brotli data into
new blocks according to the full v4 transfer lists for ODM, system and
vendor. Erased and zeroed blocks stay sparse. It opens those images with
debugfs in read-only mode and exports only the [listed files](../mali-inputs.tsv).
It never executes package code, mounts filesystems or contacts a device.
Before making the directory available, it runs the standard board and IMS
conversions in memory and checks each result against [inputs.tsv](../inputs.tsv).
It keeps the original partition file layout for use with `--lineage`.

The synthetic transfer and decoder tests require no private files.

```bash
python3 -B -m unittest discover -s "$D/tests" -p test_ota_inputs.py
```
