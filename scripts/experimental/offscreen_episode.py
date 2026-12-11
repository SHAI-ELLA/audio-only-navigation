"""Human-only episode recording and offline Habitat rendering.

Record and render are deliberately separate processes: rendering never receives
an AudioNavEnv instance. No changes to policy observations or navigation code.
All output destinations must be new. Raw audio is never normalized or padded.
"""
import argparse
from dataclasses import asdict
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

import quaternion  # Required before habitat_sim in the pinned stack.
import habitat_sim
import numpy as np

PROJECT = Path(__file__).resolve().parents[2]
SCENE = Path.home() / 'third_party/habitat-sim/data/test_assets/scenes/simple_room.glb'
ACTIONS = ['TURN_LEFT', 'MOVE_FORWARD', 'TURN_RIGHT', 'STOP']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    with path.open('x') as f:
        json.dump(value, f, indent=2)
        f.write('\n')


def new_output(output):
    if output.resolve().is_relative_to(PROJECT.resolve()):
        raise ValueError('Generated artifacts must be outside the project repository')
    output.mkdir(parents=True, exist_ok=False)


def verify_audio(root, records):
    for row in records:
        assert sha(root / row['audio_npy']) == row['npy_sha256']
        # Old manifests retain WAV provenance even when compact archives omit
        # those regenerable listening copies. NPY is always authoritative.
        if row.get('audio_wav') and (root / row['audio_wav']).exists():
            assert sha(root / row['audio_wav']) == row['wav_sha256']


def record(output, write_wav=False):
    from scipy.io import wavfile
    sys.path.insert(0, str(PROJECT / 'src'))
    from audio_nav import AudioNavConfig, AudioNavEnv
    new_output(output)
    (output / 'audio').mkdir()
    source = PROJECT / 'src/audio_nav/environment.py'
    source_hash = sha(source)
    cfg = AudioNavConfig(max_steps=8)
    env = AudioNavEnv(cfg)
    records = []

    def capture(obs, action, reward, done, info):
        assert set(obs) == {'audio'}, 'Privileged observation leakage'
        audio = obs['audio']
        assert audio.dtype == np.float32 and audio.ndim == 2 and audio.shape[0] == 2
        assert audio.shape[1] and np.isfinite(audio).all() and np.any(audio != 0)
        before = audio.copy()
        index = len(records)
        name = f'{index:02d}_{action.lower()}'
        npy = output / 'audio' / f'{name}.npy'
        wav = output / 'audio' / f'{name}.wav'
        with npy.open('xb') as f:
            np.save(f, audio, allow_pickle=False)
        # Float WAV preserves values; transpose only changes channel layout.
        if write_wav:
            with wav.open('xb') as f:
                wavfile.write(f, cfg.audio_sample_rate, audio.T)
            rate, saved = wavfile.read(str(wav))
            assert rate == cfg.audio_sample_rate and np.array_equal(saved.T, before)
        assert np.array_equal(np.load(npy, allow_pickle=False), before)
        assert np.array_equal(audio, before) and set(obs) == {'audio'}
        state = env.sim.get_agent(0).get_state()
        np.testing.assert_array_equal(state.position, env.agent_position)
        records.append({
            'index': index, 'action': action, 'reward': reward, 'done': done,
            'success': bool(info.get('success', False)), 'timeout': bool(info.get('timeout', False)),
            'position': env.agent_position.tolist(), 'source': env.source_position.tolist(),
            'yaw': float(env.agent_yaw), 'rotation_wxyz': quaternion.as_float_array(state.rotation).tolist(),
            'geodesic_distance': env.geodesic_distance, 'policy_keys': sorted(obs),
            'audio_shape': list(audio.shape), 'audio_dtype': str(audio.dtype),
            'audio_npy': str(npy.relative_to(output)),
            'npy_sha256': sha(npy),
        })
        if write_wav:
            records[-1].update(audio_wav=str(wav.relative_to(output)), wav_sha256=sha(wav))

    try:
        capture(env.reset(), 'RESET', None, False, {})
        for action in ACTIONS:
            obs, reward, done, info = env.step(action)
            capture(obs, action, reward, done, info)
            if done:
                break
        assert len(records) == 5 and records[-1]['done']
    finally:
        env.close()
    assert sha(source) == source_hash
    data = {'purpose': 'PRIVILEGED HUMAN DEBUG ONLY — never policy input',
            'config': asdict(cfg), 'scene': str(SCENE), 'scene_sha256': sha(SCENE),
            'environment_sha256': source_hash, 'records': records,
            'audio_preservation': 'Unmodified float32; exact NPY round trip; optional float WAV',
            'adapter_sha256': sha(Path(__file__)),
            'project_commit': subprocess.check_output(
                ['git', '-C', str(PROJECT), 'rev-parse', 'HEAD'], text=True).strip(),
            'project_status': subprocess.check_output(
                ['git', '-C', str(PROJECT), 'status', '--porcelain'], text=True)}
    write_json(output / 'episode.json', data)
    print('Recorded 5 audio-only observations; exact audio round trips PASS')


def camera(uuid, height=0, hfov=90):
    c = habitat_sim.CameraSensorSpec()
    c.uuid = uuid
    c.sensor_type = habitat_sim.SensorType.COLOR
    c.sensor_subtype = habitat_sim.SensorSubType.PINHOLE
    c.resolution = [480, 640]
    c.position = [0, height, 0]
    c.hfov = hfov
    a = habitat_sim.agent.AgentConfiguration()
    a.sensor_specifications = [c]
    return a


def render(episode_path, output, save_frames=False):
    import magnum as mn
    from PIL import Image, ImageDraw, ImageFont
    from habitat_sim.utils import viz_utils
    new_output(output)
    if save_frames:
        for sub in ('first_person', 'observer'):
            (output / sub).mkdir()
    episode = json.loads(episode_path.read_text())
    episode_hash = sha(episode_path)
    root = episode_path.parent
    assert sha(SCENE) == episode['scene_sha256']
    verify_audio(root, episode['records'])
    cfg = habitat_sim.SimulatorConfiguration()
    cfg.scene_id = str(SCENE)
    cfg.gpu_device_id = -1
    cfg.enable_physics = False
    cfg.load_semantic_mesh = False
    cfg.scene_light_setup = habitat_sim.gfx.DEFAULT_LIGHTING_KEY
    cfg.override_scene_light_defaults = True
    frames = {'first_person': [], 'observer': []}
    stats = []
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 17)
    observer_pos = [0.0, 9.0, -7.0]
    observer_target = [0, 0.4, -0.6]
    observer_matrix = mn.Matrix4.look_at(mn.Vector3(*observer_pos),
                                         mn.Vector3(*observer_target), mn.Vector3(0, 1, 0))
    observer_rotation = quaternion.from_rotation_matrix(np.asarray(observer_matrix.rotation()))
    path = []
    colors = {'agent': mn.Color4(0.0, 0.35, 1.0, 1.0),
              'source': mn.Color4(1.0, 0.1, 0.05, 1.0),
              'path': mn.Color4(0.0, 0.75, 0.25, 1.0)}

    def vec(p):
        return mn.Vector3(*[float(x) for x in p])

    def frame_stat(frame):
        rgb = frame[:, :, :3]
        assert rgb.shape == (480, 640, 3) and rgb.dtype == np.uint8
        assert np.isfinite(rgb).all()
        return {'std': float(rgb.std()), 'min': int(rgb.min()), 'max': int(rgb.max()),
                'unique_colors': len(np.unique(rgb.reshape(-1, 3), axis=0))}

    def decorate(frame, row, kind):
        base = viz_utils.observation_to_image(frame, 'color').convert('RGB')
        out = Image.new('RGB', (640, 544), '#15202c')
        out.paste(base, (0, 64))
        draw = ImageDraw.Draw(out)
        text = f"{kind} | {row['index']}: {row['action']} | reward {row['reward']}"
        draw.text((12, 7), text, font=font, fill='white')
        subtitle = ('Blue: agent / heading   Red: source   Green: path' if kind == 'Observer'
                    else 'Human inspection only | exact recorded poses | audio-only policy')
        draw.text((12, 34), subtitle, font=font, fill='#b9d2e7')
        return np.asarray(out).copy()

    # Finish preparation before creating native resources. Every operation after
    # creation, including debug-renderer initialization, must reach sim.close().
    # This simulator has two rendering-only agents and NO audio sensor.
    sim = habitat_sim.Simulator(habitat_sim.Configuration(
        cfg, [camera('first_person', height=1.5, hfov=110), camera('observer')]))
    try:
        lines = sim.get_debug_line_render()
        lines.set_line_width(3)
        for row in episode['records']:
            s = habitat_sim.AgentState()
            s.position = row['position']
            s.rotation = quaternion.from_float_array(np.array(row['rotation_wxyz']))
            sim.get_agent(0).set_state(s, True)
            first_before = sim.get_agent(0).get_state()
            first = np.array(sim.get_sensor_observations(0)['first_person'], copy=True)
            # Move only the rendering simulator's observer agent (1).
            observer = habitat_sim.AgentState()
            observer.position = observer_pos
            observer.rotation = observer_rotation
            sim.get_agent(1).set_state(observer, True)
            pos = np.array(row['position']) + [0, 0.12, 0]
            src = np.array(row['source']) + [0, 0.12, 0]
            path.append(pos)
            # These are visual debug lines, never collision/acoustic geometry.
            lines.draw_circle(vec(pos), 0.18, colors['agent'])
            forward = habitat_sim.utils.common.quat_rotate_vector(s.rotation, habitat_sim.geo.FRONT)
            tip = pos + 0.65 * forward
            lines.draw_transformed_line(vec(pos), vec(tip), colors['agent'])
            side = np.cross(forward, [0, 1, 0])
            for sign in (-1, 1):
                lines.draw_transformed_line(vec(tip), vec(tip - 0.2 * forward + sign * 0.12 * side), colors['agent'])
            lines.draw_circle(vec(src), 0.22, colors['source'])
            lines.draw_transformed_line(vec(src), vec(src + [0, 1.5, 0]), colors['source'])
            lines.draw_circle(vec(src + [0, 1.5, 0]), 0.12, colors['source'])
            for a, b in zip(path, path[1:]):
                lines.draw_transformed_line(vec(a), vec(b), colors['path'])
            external = np.array(sim.get_sensor_observations(1)['observer'], copy=True)
            first_after = sim.get_agent(0).get_state()
            np.testing.assert_array_equal(first_before.position, first_after.position)
            np.testing.assert_array_equal(quaternion.as_float_array(first_before.rotation),
                                          quaternion.as_float_array(first_after.rotation))
            for key, frame in [('first_person', first), ('observer', external)]:
                name = f"{row['index']:02d}_{row['action'].lower()}.png"
                image = viz_utils.observation_to_image(frame, 'color')
                encoded = io.BytesIO()
                image.save(encoded, format='PNG')
                if save_frames:
                    with (output / key / name).open('xb') as f:
                        f.write(encoded.getvalue())
                encoded.seek(0)
                with Image.open(encoded) as saved:
                    assert np.array_equal(np.asarray(saved.convert('RGB')), frame[:, :, :3])
                measured = frame_stat(frame)
                assert measured['std'] > 5 and measured['unique_colors'] > 1, (key, measured)
                stats.append({'step': row['index'], 'view': key, **measured})
                decorated = decorate(frame, row, 'Observer' if key == 'observer' else 'First person')
                # Hold each actual state for 2s. No invented intermediate motion.
                frames[key].extend([{'human_rgb': decorated}] * 20)
    finally:
        sim.close()
    for key, observations in frames.items():
        viz_utils.make_video(observations, 'human_rgb', 'color', str(output / f'{key}.mp4'),
                             fps=10, open_vid=False)
    assert sha(episode_path) == episode_hash
    verify_audio(root, episode['records'])
    write_json(output / 'render-validation.json', {
        'status': 'PASS', 'renderer_process_has_no_navigation_env': True,
        'observer_preserves_replay_agent_pose': True, 'episode_and_audio_hashes_unchanged': True,
        'views': stats, 'video_fps': 10,
        'video_frames': len(episode['records']) * 20,
        'duration_s': len(episode['records']) * 2,
        'adapter_sha256': sha(Path(__file__)),
        'saved_individual_frames': save_frames,
        'interpolation': 'None; each recorded state held for 2 seconds',
        'first_person_hfov': 110, 'first_person_height_m': 1.5,
        'observer_position': observer_pos, 'observer_target': observer_target,
        'lighting': 'Habitat DEFAULT_LIGHTING_KEY; render-only override',
        'audio_track': 'None; original impulse responses are separate NPY files; WAV optional'})
    print('Rendered two videos; pose and audio invariants PASS')


def compare(first, control, output):
    if output.resolve().is_relative_to(PROJECT.resolve()):
        raise ValueError('Generated artifacts must be outside the project repository')

    a = json.loads(first.read_text()); b = json.loads(control.read_text())
    fields = ['index', 'action', 'reward', 'done', 'success', 'timeout', 'position',
              'source', 'yaw', 'rotation_wxyz', 'geodesic_distance', 'policy_keys']
    assert len(a['records']) == len(b['records']) == 5
    for x, y in zip(a['records'], b['records']):
        for f in fields:
            assert x[f] == y[f], (x['index'], f, x[f], y[f])
    r = a['records']
    np.testing.assert_allclose(r[1]['yaw'], np.pi / 6)
    np.testing.assert_allclose(np.linalg.norm(np.array(r[2]['position']) - r[1]['position']), 0.25, atol=1e-6)
    assert r[3]['yaw'] == 0 and [x['reward'] for x in r[1:]] == [-0.01, -0.01, -0.01, 0.0]
    assert r[-1]['done'] and not r[-1]['success']
    write_json(output, {'status': 'PASS', 'exact_match_fields': fields, 'states_compared': 5,
                        'raw_acoustic_samples_compared_between_runs': False,
                        'reason': 'Acoustic ray tracing is stochastic; originals preserved per run',
                        'default_motion_rewards_and_stop': 'PASS'})
    print('Independent control episode: exact navigation mechanics match PASS')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=['record', 'render', 'compare'])
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--episode', type=Path)
    p.add_argument('--control', type=Path)
    p.add_argument('--project-root', type=Path, default=PROJECT,
                   help='Repository location; needed when using an archived script copy')
    p.add_argument('--write-wav', action='store_true', help='Also save lossless float WAVs during recording')
    p.add_argument('--save-frames', action='store_true', help='Also save individual PNGs during rendering')
    args = p.parse_args()
    PROJECT = args.project_root.resolve()
    if args.mode in ('render', 'compare') and args.episode is None:
        p.error('--episode is required for render and compare')
    if args.mode == 'compare' and args.control is None:
        p.error('--control is required for compare')
    if not __debug__:
        p.error('Run without -O: validation assertions must remain enabled')
    if args.mode == 'record': record(args.output, args.write_wav)
    elif args.mode == 'render': render(args.episode, args.output, args.save_frames)
    else: compare(args.episode, args.control, args.output)
