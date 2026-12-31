#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Build ACK from the board sources. Keep the Kbuild tree outside the Android
# intermediates to allow Soong and the kernel to be cleaned independently.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../../../../../.."
src=$PWD/kernel_ossi_mainline/ossi-7.3/common
obj=${OSSI_ACK_OBJECTS:-$PWD/kernel_ossi_mainline/out/lineage-ossi}
mkdir -p "$obj"
exec 9>"$obj/.build.lock"
flock 9
cfg=$here/board/ossi.config
cmp -s "$cfg" "$obj/.config" || cp "$cfg" "$obj/.config"
export JOBS=${OSSI_KERNEL_JOBS:-12}
export OSSI_ACK_SOURCE=$src OSSI_ACK_OBJECTS=$obj
kbuild() { MAKEFLAGS= PILOT=0 bash scripts/ossi-ack/build.sh "$@"; }
# Only mirror sources into our private Kbuild scratch directories. Drop removed
# sources while preserving generated objects and dependency files for Kbuild.
stage_sources() {
    test -d "$1"
    [[ $2 == "$obj"/ossi-* ]] || return 2
    mkdir -p "$2"
    rsync -a --delete --exclude='.*' --exclude='*.o' --exclude='*.ko' \
        --exclude='*.mod' --exclude='*.mod.c' --exclude='Module.symvers' \
        --exclude='modules.order' "$1/" "$2/"
}
kbuild olddefconfig
cmp "$cfg" "$obj/.config"
kbuild Image.gz modules
test "$(cat "$obj/include/config/kernel.release")" = 7.3.0-mainline-ossi-a1-4k
python3 -B scripts/ossi-ack/modem/recompress.py "$obj/arch/arm64/boot/Image.gz" "$obj/Image.gz"
case ${1:-mali} in
    mali)
        dst="$obj/ossi-kbase/midgard"
        stage_sources "$src/../midgard" "$dst"
        kbuild -Otarget M="$dst" CONFIG_MALI_MIDGARD=m CONFIG_MALI_REAL_HW=y \
            CONFIG_MALI_KUTF=n CONFIG_MALI_PLATFORM_NAME=ossi modules
        ;;
    panfrost) ;;
    *) exit 2 ;;
esac
source "$here/modules.sh"
