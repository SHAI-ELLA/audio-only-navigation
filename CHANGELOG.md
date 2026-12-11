# Changelog

Meaningful changes reconstructed from Git history and repository documentation.
Dates below are commit dates unless an entry explicitly identifies a validation
date. Commit references identify the evidence for implementation history; current
reproduction commands are in [README](README.md).

## 2026-12-11 — Repository documentation practices

- Added repository-wide collaboration instructions in [AGENTS.md](AGENTS.md),
  covering focused commits, PR updates, evidence, reproducibility, privacy, and
  explicit approval before merging.
- Added this factual history for teammates. This documentation change does not
  modify simulator implementation or establish new experimental results.

## 2026-12-11 — WSL EGL diagnosis and software-rendering launcher

Commit: `110954f`.

- Reproduced EGL initialization failure outside the Codex sandbox. Ordinary WSL
  exposes a hardware EGL device first; the sandbox hides DRM nodes, leaving the
  software device at index zero. The pinned Habitat context defaults to EGL
  device zero and bypasses the Magnum wrapper that reads `MAGNUM_DEVICE`.
- Added an opt-in launcher and small process-local EGL adapter that select Mesa's
  software device and force llvmpipe. Updated setup and demonstration commands;
  no installed dependencies were rebuilt or upgraded, and navigation mechanics
  and device permissions were unchanged.
- Validation on 2026-12-11 outside the sandbox passed acoustic verification, all
  seven original environment tests, the manual simulator episode, RGB capture,
  recording, rendering, and control/mechanics comparison. Both videos decoded
  to 100 frames at 10 fps, 10 seconds, 640×544. Revised commands also passed from
  a clean environment followed by Conda activation.
- The adapter targets the pinned Linux/Mesa/Habitat path. The old archive lacks a
  complete context snapshot, so the cause of its historical success remains an
  inference supported by the current controlled comparison. See
  [diagnosis, alternatives, and limitations](docs/egl-wsl.md).

## 2026-12-11 — Experimental offscreen visualization

Commit: `3181d3b`.

- Added raw binaural episode recording, an RGB proof, and separate-process
  first-person and observer video rendering for human inspection. Preserved the
  audio-only policy interface and navigation implementation.
- Added output-path/overwrite protection, renderer cleanup, artifact provenance,
  and [visualization/reproduction documentation](docs/visualization.md).
- The archived validation reported successful acoustic verification, seven
  environment tests, manual execution, recording, rendering, mechanics checks,
  and video decoding. That validation did not establish ordinary-terminal WSL
  compatibility; the subsequent EGL entry records the failure and correction.
- This remains a scripted synthetic-scene demonstration with silent videos and
  impulse-response audio, not a trained policy, interactive viewer, or fresh
  installation validation.

## 2026-09-18 — Milestone 1: audio-only navigation environment

Commits: `18ee7fa`, `9c90c7d`, `fdd6a69`; merged through PR #1 as `00d657d`.

- Introduced the minimal environment with raw binaural `audio` observations,
  forward/turn/STOP actions, reward and timeout semantics, a scripted manual
  episode, and environment tests.
- Made seeded reset sampling reproducible, filtered forward movement through
  the navmesh, and aligned movement with Habitat orientation.
- Documented the policy/debug-data boundary and limitations in the
  [game specification](docs/game_spec.md). Later successful execution of the
  seven-test suite is recorded in the 2026-12-11 entries above; no separate
  September test-run result is asserted here.

## 2026-09-17 — Milestone 0: simulator infrastructure

Commit: `5b034a8`.

- Added pinned SoundSpaces/Habitat setup, dependency records, compatibility and
  build scripts, and a bundled-scene acoustic verification script.
- The verification checks geometry/navigation, finite nonzero mono impulse
  responses, and float-WAV round trips, and writes provenance outside Git.
- Documented [setup and scope](docs/setup.md) and excluded generated research
  data from Git. Infrastructure verification does not establish perceptual
  accuracy, realistic material behavior, or learned navigation performance.
