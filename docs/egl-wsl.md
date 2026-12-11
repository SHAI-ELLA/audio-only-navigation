# WSL EGL device selection: investigation and reproduction

The 2026-12-11 independent reproduction failure was reproduced outside the Codex
sandbox at commit `3181d3bd773418e5fb2f37e1349b3563f1f6722d`. The same installation
passes with the opt-in `scripts/run_software.sh` launcher. No dependency rebuild,
upgrade, permission change, or navigation change is needed.

## Confirmed cause

The pinned simulator selects EGL device **zero**, which is not necessarily the
software device. `LIBGL_ALWAYS_SOFTWARE=1` requests software rendering but cannot
turn an explicitly selected hardware EGL device into a software device.

| Observed property | Sandboxed process | Ordinary WSL process |
| --- | --- | --- |
| Effective user/group | 1000/1000 | 1000/1000 |
| `/dev/dri` | Absent | `card0`, `renderD128` visible |
| EGL devices | Software at index 0 | DRM hardware at 0, software at 1 |
| Hardware access | No nodes | Both nodes inaccessible to this user |
| Effective capabilities | None | None |
| Seccomp / NoNewPrivs | 2 / 1 | 0 / 0 |
| Unmodified simulator | llvmpipe succeeds | EGL initialization fails |

Outside the sandbox, `card0` is mode 0660, owned by root/group 44, and
`renderD128` is mode 0660, owned by root/group 992. The ordinary user's groups
do not include either device group. Sandbox supplementary groups are mapped
differently; the decisive observable difference is that no DRM nodes are visible.
No permissions or groups were changed during this investigation.

The paired probes inherited identical relevant environment variables and loaded
the same system libraries: `libEGL.so.1.1.0`, `libEGL_mesa.so.0.0.0`,
`libGLdispatch.so.0.0.0`, and `libdrm.so.2.125.0` under
`/usr/lib/x86_64-linux-gnu`. Installed Mesa is `25.2.8-0ubuntu0.24.04.2`.
The successful ordinary run reports `llvmpipe (LLVM 20.1.2, 256 bits) by Mesa`.
Thus a different Conda Python or EGL library is not needed to explain the failure.

## Why MAGNUM_DEVICE was ignored

Inspected local pinned sources:

- Habitat-Sim `4f61e321477708fa606fbd8f42b4bef41d67c672`,
  `src/esp/gfx/WindowlessContext.cpp`: constructs a `WindowlessGLContext`
  directly, sets `Configuration::setCudaDevice(device)`, and never calls
  `setDevice()`.
- Magnum `eb382b3096666f320b59f4b098643a4203ccaafa`,
  `src/Magnum/Platform/WindowlessEglApplication.cpp`: the configuration defaults
  its EGL index to zero. Passing -1 as the CUDA device yields the unsigned
  all-ones sentinel, disabling CUDA matching. The context consequently chooses
  EGL index zero. Environment parsing for `MAGNUM_DEVICE` lives in the separate
  `WindowlessEglApplication` constructor, which Habitat does not use.

`MAGNUM_LOG` still works because GL context logging has its own argument parsing.
The log prefix mentioning `WindowlessEglApplication` does not prove that the
application wrapper was instantiated.

Outside-sandbox trials of `MAGNUM_DEVICE=1`, `GALLIUM_DRIVER=llvmpipe`,
`MESA_LOADER_DRIVER_OVERRIDE=swrast`, `EGL_PLATFORM=surfaceless`, and
`MESA_EXTENSION_OVERRIDE=-EGL_EXT_platform_device` with surfaceless all retained
device zero and failed. These are recorded experiments, not recommended fixes.
Mesa's [EGL documentation](https://docs.mesa3d.org/egl.html) describes
`EGL_PLATFORM` as selecting the native platform; it does not override the explicit
device-platform request made by this Magnum code.

## Archive audit and limits of the historical evidence

The complete `validation-runner.py`, preservation script, publication metadata,
copy provenance, and validation summary were inspected in
`2026-12-11-final-validation-iM0QnDdT`. All 35 archived SHA256 entries verified.
The runner copies `os.environ`, then sets PATH, software rendering, bytecode, and
cache variables. It contains no extra EGL selector. Publication metadata links
the tested file hashes to commit `3181d3b`; all seven simulator logs show llvmpipe.

The archive does **not** contain a complete inherited environment, process
permission, mount, or EGL enumeration snapshot. Therefore the exact historical
namespace cannot be reconstructed from that archive alone. The paired current
experiment confirms that sandbox isolation hides the failure; attributing the
historical success to the same isolation is strongly supported, but remains an
inference. The previous sandbox-only validation was insufficient evidence for
ordinary-terminal reproducibility.

## Minimal runtime adapter

No working environment-variable-only selector was found for this pinned path.
`bash scripts/run_software.sh COMMAND ...` builds the small
`egl_software_device.c` adapter using the existing C compiler and EGL development
headers, then loads it for that command via `LD_PRELOAD`. Build files remain in a
new `/tmp/audio-nav-software-*` directory; installed libraries are untouched.

The adapter intercepts the `eglQueryDevicesEXT` function obtained through
`eglGetProcAddress`, enumerates the real devices, and exposes only a device whose
extensions contain `EGL_MESA_device_software`. It does not hard-code index 1.
The launcher also sets `LIBGL_ALWAYS_SOFTWARE=1` and `GALLIUM_DRIVER=llvmpipe`.
If no software device exists, initialization fails instead of selecting hardware.
The preload applies to the command and its children, not the parent terminal.

This is a targeted compatibility adapter for the pinned Linux/Mesa/Habitat path,
not a general EGL replacement. It requires the existing `cc`, EGL headers, and
linker library (already part of this installation's build prerequisites).
It is unnecessary for software selection once upstream exposes a usable EGL
device selector. A simulator rebuild would be a separate decision.

## Validation and exact commands

Follow the complete commands in [README](../README.md#run-the-existing-environment)
or [visualization](visualization.md#existing-environment). Every simulator command
is prefixed with `bash scripts/run_software.sh`; do not omit the prefix.

The full archived runner was rerun outside the sandbox with the adapter. Acoustic
verification, all seven original tests, manual episode, RGB proof, recording,
both videos, second recording/mechanics comparison, audio preservation, resource
cleanup, and output-rejection checks passed. Both videos decoded to 100 H.264
frames, 10 fps, 10 seconds, 640×544. All seven simulator logs confirm llvmpipe.

The revised documented commands were also exercised outside the sandbox from a
clean environment (`env -i`, followed by Conda activation). This retains ordinary
device visibility and user permissions and removes reliance on inherited Codex,
WSLg, or graphics variables. Generated artifacts and diagnostic provenance are
kept outside Git under `~/data/audio-only-navigation/debug-episodes/`.
