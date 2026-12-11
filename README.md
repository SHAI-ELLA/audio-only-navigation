# audio-only-navigation
Can a biological neural network control an audio-only agent navigating toward a sound source in a simulated acoustic environment?

Milestones 0 and 1 are complete: the pinned SoundSpaces acoustic stack works,
and the minimal navigation environment passes its seven tests. The recovery
audit on 2026-12-10 verified the existing installation without rebuilding or
upgrading it. Milestone 2 research planning may have begun; its implementation
and CL1 integration have not started.

The environment exposes only raw binaural impulse responses under the `audio`
key. Positions, maps, orientation, RGB images, and debug metrics are exclusively
for human inspection and must never be passed to a policy.

## Run the existing environment

From Ubuntu/WSL, open the project with `code .` before restricting the runtime
PATH. Activate the existing environment; no installation is needed:

```bash
cd ~/projects/audio-only-navigation
source ~/miniconda3/etc/profile.d/conda.sh
conda activate ss
export PATH="$HOME/miniconda3/envs/ss/bin:/usr/local/bin:/usr/bin:/bin"
export LIBGL_ALWAYS_SOFTWARE=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$HOME/data/audio-only-navigation/debug-episodes"
RUN_DIR="$(mktemp -d "$HOME/data/audio-only-navigation/debug-episodes/demo-XXXXXXXX")"
CACHE_DIR="$(mktemp -d /tmp/audio-navigation-cache-XXXXXXXX)"
export NUMBA_CACHE_DIR="$CACHE_DIR/numba-cache"
export MESA_SHADER_CACHE_DIR="$CACHE_DIR/mesa-cache"

bash scripts/run_software.sh python scripts/verify_soundspaces.py --output-dir "$RUN_DIR/verification"
bash scripts/run_software.sh python -m unittest discover -s tests -v
bash scripts/run_software.sh python scripts/run_manual_episode.py
```

The launcher selects Mesa’s software EGL device explicitly and forces llvmpipe.
It compiles a small process-local adapter in `/tmp` using the existing C compiler
and EGL headers; it does not rebuild Habitat-Sim. Plain `LIBGL_ALWAYS_SOFTWARE=1`
is insufficient when WSL exposes a hardware EGL device first. See the
[EGL diagnosis](docs/egl-wsl.md) for evidence and limitations.

The verification script saves a **mono** impulse-response WAV. The navigation
episode returns **binaural** audio and runs a fixed action sequence; it is not a
keyboard-controlled viewer.

For a **fresh teammate installation**, first follow the pinned Linux/WSL setup
in [docs/setup.md](docs/setup.md), then use these runtime commands. That path
requires provisioning the documented dependencies and building the pinned
simulator on the new machine; do not repeat installation steps on the verified
working environment. See the [teammate checklist](docs/visualization.md#fresh-installation-teammates-only).

## Experimental human-only visualization

The separate scripts below record the unchanged environment and render its
saved poses in another process using Habitat-Sim's existing offscreen renderer:

```bash
bash scripts/run_software.sh python scripts/experimental/render_rgb.py --output "$RUN_DIR/rgb-proof"
bash scripts/run_software.sh python scripts/experimental/offscreen_episode.py record --output "$RUN_DIR/episode"
bash scripts/run_software.sh python scripts/experimental/offscreen_episode.py render \
  --episode "$RUN_DIR/episode/episode.json" --output "$RUN_DIR/views"
```

Outputs include `rgb-proof/rgb.png`, `views/first_person.mp4`,
`views/observer.mp4`, and the original `episode/audio/*.npy` observations.
Directories must be new and outside the repository. Raw NPY files are the
compact default; WAVs and individual PNG frames are optional.

Open results in Windows Explorer from WSL:

```bash
/mnt/c/Windows/explorer.exe "$(wslpath -w "$RUN_DIR/views")"
```

See [offscreen visualization and artifact preservation](docs/visualization.md)
for Windows playback commands, validation, persistent output locations, and
reproducibility. This remains experimental inspection tooling, not Milestone 2.

## Scope and documentation

See [CHANGELOG](CHANGELOG.md) for the implementation history and
[AGENTS.md](AGENTS.md) for repository collaboration and evidence standards.

See [SoundSpaces setup and reproduction](docs/setup.md) for pinned versions and
installation history, and [the game specification](docs/game_spec.md) for
actions, rewards, STOP, and timeout semantics.

The scene is a tiny untextured synthetic platform, not a realistic furnished
room. The first-person view can be sparse when facing its edge. Videos hold
each recorded state for two seconds; they are not continuous physical motion.
Audio is an impulse response, not a convolved microphone waveform. There is no
trained policy, neural preprocessing, CL1 connection, or biological experiment.

This repository contains project source code, configs, scripts and documentation.
External Habitat-Sim, Habitat-Lab and SoundSpaces checkouts live under
`~/third_party/`. Large scenes, audio, generated outputs and experiment data
belong under `~/data/audio-only-navigation/` and are excluded from Git.

Keep reusable source, documentation, configurations, and dependency pins in
Git. Keep exact raw experimental observations and their provenance outside Git;
regenerate disposable frames, listening WAVs, and caches as needed.
