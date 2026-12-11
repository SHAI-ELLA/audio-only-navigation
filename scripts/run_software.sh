#!/usr/bin/env bash
# Process-local software EGL selection; no dependency rebuild or device changes.
set -euo pipefail
if (( $# == 0 )); then
    echo "Usage: bash scripts/run_software.sh COMMAND [ARG ...]" >&2
    exit 2
fi
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
runtime_dir="$(mktemp -d /tmp/audio-nav-software-XXXXXXXX)"
# Keep the small build for provenance. Do not write binaries into the checkout.
cc -std=c99 -O2 -Wall -Wextra -Werror -shared -fPIC \
    "$script_dir/egl_software_device.c" -o "$runtime_dir/egl_software_device.so" \
    -Wl,--no-as-needed -lEGL -ldl
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe
export LD_PRELOAD="$runtime_dir/egl_software_device.so${LD_PRELOAD:+:$LD_PRELOAD}"
exec "$@"
