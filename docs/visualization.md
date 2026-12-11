# Experimental offscreen visualization

Milestone 0 (pinned simulator/acoustic verification) and Milestone 1 (minimal
audio-only navigation and seven tests) are complete. These visualization scripts
are experimental research inspection tools. Milestone 2 research planning may
have begun, but its implementation and CL1 integration have not. The environment
implementation and simulation mechanics remain unchanged.

## Existing environment

Use the existing `~/miniconda3/envs/ss` installation with Python 3.9.25 and the
versions in [setup.md](setup.md). Do not rebuild Habitat-Sim or install GUI,
notebook, or training dependencies for this workflow. The installed ImageIO
FFmpeg binary supports MP4 encoding. WSLg is not required for offscreen capture.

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
```

Prefix simulator commands with `bash scripts/run_software.sh` as below. The
launcher builds a small EGL adapter in `/tmp` using the existing `cc` and EGL
headers, then selects only Mesa’s software device and forces llvmpipe. It does
not rebuild Habitat-Sim or change device permissions. See [EGL diagnosis](egl-wsl.md).

These exports affect only the current shell. Open VS Code with `code .` from
a fresh WSL terminal before restricting PATH. Select the existing `ss/bin/python`
interpreter in VS Code if its Python extension is available.
`RUN_DIR` persists the demonstration outputs; disposable caches remain in `/tmp`.

Run the original simulator checks:

```bash
bash scripts/run_software.sh python scripts/verify_soundspaces.py --output-dir "$RUN_DIR/verification"
bash scripts/run_software.sh python -m unittest discover -s tests -v
bash scripts/run_software.sh python scripts/run_manual_episode.py
```

The manual episode is scripted: reset, left turn, forward, right turn, STOP.
It is not a learned controller or an interactive keyboard application.

## Fresh installation (teammates only)

The commands above assume an existing working installation. A new Linux x86_64
or WSL Ubuntu machine must first follow [setup.md](setup.md):

1. Clone this project into `~/projects/audio-only-navigation` and select the
   reviewed commit or PR branch. The visualization scripts are on
   `experimental/offscreen-visualization` until its PR is merged.
2. Provision the documented system prerequisites and Conda environment using
   `requirements/conda-linux-64-explicit.txt`. Install the exact pinned Python
   requirements, including the documented packaging-tool overrides.
3. Place the pinned external checkouts under `~/third_party`, initialize their
   required submodules, apply the three documented compatibility patches, and
   build/install using the setup instructions. This build is for a **new**
   machine; do not rebuild the existing verified installation.
4. Confirm that the bundled `simple_room.glb` asset is present. No large scene
   dataset is needed. The video captions use the system font
   `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf`; it must be available.
5. Run acoustic verification and the seven tests before using visualization.

This is a pinned reproduction recipe, not a claim that a fresh-machine install
was tested during infrastructure finalization. No notebook server, pygame,
native GUI viewer, CUDA, or training stack is required for this demonstration.

## Generate a proof image, record, then render

```bash
bash scripts/run_software.sh python scripts/experimental/render_rgb.py --output "$RUN_DIR/rgb-proof"
bash scripts/run_software.sh python scripts/experimental/offscreen_episode.py record --output "$RUN_DIR/episode"
bash scripts/run_software.sh python scripts/experimental/offscreen_episode.py render \
  --episode "$RUN_DIR/episode/episode.json" --output "$RUN_DIR/views"
```

Every output directory must be new and external to the repository. Commands
refuse existing directories. Run without Python's `-O` flag: assertions perform
validation. Failed runs may leave partial outputs; retain them and use a new
directory for another attempt.

The recorder defaults to raw NPY audio only. Add `--write-wav` to `record` for
lossless float WAV listening copies. Add `--save-frames` to `render` for individual
lossless PNGs. MP4s and render validation are always written. For a copied script
outside the checkout, pass `--project-root "$HOME/projects/audio-only-navigation"`
to `offscreen_episode.py`.

| Output | Meaning |
| --- | --- |
| `rgb-proof/rgb.png` | Independent 640x480 RGB proof of the existing geometry |
| `episode/audio/00_reset.npy` through `04_stop.npy` | Original float32 two-channel impulse responses, shape `(2, samples)` |
| `episode/episode.json` | Config, action/pose/reward sequence, source position, sample rate, source and audio hashes |
| `views/first_person.mp4` | Camera at agent height 1.5 m, exact saved heading, horizontal field of view 110 degrees |
| `views/observer.mp4` | External camera: blue agent/heading, red source, green trajectory |
| `views/render-validation.json` | Frame checks, replay-pose invariants, audio preservation and camera settings |

The two videos are silent, 10 seconds, 10 fps, 640x544 including captions. Each
of the five recorded states is held for two seconds. There is no interpolation
or invented motion between actions. The actual forward step is only 0.25 m, so
the green trajectory is short. The source is fixed.

## Policy isolation and validation

The recording process imports the original `AudioNavEnv` and calls its normal
`reset()` and `step()` methods. It asserts that every observation has exactly
the `audio` key. It saves the returned samples without normalization, padding,
convolution, or resampling, and verifies exact NPY round trips (and WAV round
trips if enabled).

The renderer runs later as a separate command, with a separate Habitat
simulator, two rendering-only agents, and no acoustic sensor. It never receives
a live `AudioNavEnv`. The first rendering agent follows the saved poses; the
second is an independent observer. An assertion checks that observer operations
do not change the first agent's pose. Markers use Habitat debug lines, not
collision or acoustic geometry. Episode and audio hashes are checked before
and after rendering. Only NPYs are required: archived manifests may retain
optional WAV references after those regenerable copies are omitted.

All images, coordinates, maps, headings, geodesic distances, and episode JSON
are **privileged human-debug data**. Never pass them to a navigation policy.
The recorder does not add RGB to the environment observation dictionary.

For a second independent execution and exact comparison of navigation state:

```bash
bash scripts/run_software.sh python scripts/experimental/offscreen_episode.py record --output "$RUN_DIR/control"
bash scripts/run_software.sh python scripts/experimental/offscreen_episode.py compare \
  --episode "$RUN_DIR/episode/episode.json" \
  --control "$RUN_DIR/control/episode.json" \
  --output "$RUN_DIR/mechanics-validation.json"
```

This checks actions, poses, source position, rewards, termination, observation
keys, and expected movement/rotation. Acoustic equality across runs is not
required. The original two validation runs happened to produce byte-identical
audio, but exact reproduction on another installation is not guaranteed.

## Open artifacts from Windows

For any new run, from the WSL shell:

```bash
/mnt/c/Windows/explorer.exe "$(wslpath -w "$RUN_DIR/views/observer.mp4")"
/mnt/c/Windows/explorer.exe "$(wslpath -w "$RUN_DIR/views/first_person.mp4")"
/mnt/c/Windows/explorer.exe "$(wslpath -w "$RUN_DIR/rgb-proof/rgb.png")"
```

Use your existing Windows video/image applications. The MP4s contain no sound;
optional float WAV files are brief acoustic impulses, not speech or background
audio. NPY files are scientific arrays, not media-player files.

The preserved inspection run is outside Git at:

```text
~/data/audio-only-navigation/debug-episodes/2026-12-10-offscreen-compact-RRfUg3Mt/
```

To open that preserved run from **Windows PowerShell**, resolve its path through
WSL without hard-coding a Linux username. Replace `Ubuntu` with your distribution
name if needed (`wsl.exe --list --quiet` lists them):

```powershell
$run = (wsl.exe -d Ubuntu -- bash -lc 'wslpath -w ~/data/audio-only-navigation/debug-episodes/2026-12-10-offscreen-compact-RRfUg3Mt').Trim()
Start-Process "$run\views\observer.mp4"
Start-Process "$run\views\first_person.mp4"
Start-Process "$run\rgb-proof\rgb.png"
```

The resolved UNC path can also be pasted into Windows Explorer. This historical
archive exists only on machines where it has been preserved; teammates should
generate their own run using the commands above.

## Compact preservation and provenance

The original recovery archive remains unchanged under
`~/data/audio-only-navigation/audits/2026-12-10-recovery-RRfUg3Mt/`.

The compact episode archive retains one set of raw NPY observations, original
episode metadata, scene/source hashes, validation summaries, test logs, both
MP4s, and the RGB proof. Its original metadata is preserved byte-for-byte;
optional WAV paths and hashes refer to omitted derivatives. WAV samples can be
recreated from each NPY by transposing to `(samples, 2)` and writing a float WAV
at the recorded sample rate.

The archive also preserves the scripts that actually generated the original
artifacts and a snapshot of the prepared repository scripts/documentation.
Earlier temporary implementation files are retained in a small compressed
source archive for provenance; they are not recommended entry points. Temporary
files have not been deleted.

Verify persistent files without altering them:

```bash
cd ~/data/audio-only-navigation/debug-episodes/2026-12-10-offscreen-compact-RRfUg3Mt
sha256sum -c SHA256SUMS
```

Keep reusable scripts, docs, configurations, and dependency pins in Git. Keep
raw experimental samples and provenance outside Git. Duplicate control audio,
WAV derivatives, per-frame PNGs, verbose failed-run logs, and caches need not be
archived. Do not discard temporary results until the persistent copy is verified
and cleanup is explicitly approved. `/tmp` is not persistent storage.

## Limitations

- `simple_room.glb` is a small untextured platform with simple block/table-like
  geometry, not a furnished enclosed room. The scripted heading faces outward,
  so first-person frames are sparse. The observer view is more informative.
- The renderer uses Habitat's existing default-lighting override for human
  visibility. This affects only the independent renderer, not acoustic materials
  or navigation. Few distinct colors are expected in this synthetic asset.
- No live GUI, physics-based robot body, learned policy, source-waveform
  convolution, or neural interface is provided.
- Rendering uses software Mesa; larger scenes could be slow. Exact image/video
  bytes may vary with graphics drivers or encoders. Raw acoustic samples are
  retained so interpretation does not depend on perfect regeneration.
- The scripts are specific to the current synthetic scene and short scripted
  episode. They are inspection utilities, not a general dataset pipeline.
