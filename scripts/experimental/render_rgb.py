"""Render one human-only RGB proof using the existing headless Habitat build."""
import argparse
import hashlib
import json
from pathlib import Path

import quaternion  # Must precede habitat_sim in this pinned environment.
import magnum as mn
import habitat_sim
import numpy as np
from PIL import Image
from habitat_sim.utils import viz_utils


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True,
                        help='New output directory outside the repository')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without -O: validation assertions must remain enabled')
    project = Path(__file__).resolve().parents[2]
    if args.output.resolve().is_relative_to(project):
        parser.error('Generated artifacts must be outside the repository')
    args.output.mkdir(parents=True, exist_ok=False)
    scene = Path.home() / 'third_party/habitat-sim/data/test_assets/scenes/simple_room.glb'
    cfg = habitat_sim.SimulatorConfiguration()
    cfg.scene_id = str(scene)
    cfg.gpu_device_id = -1
    cfg.enable_physics = False
    cfg.load_semantic_mesh = False
    cfg.scene_light_setup = habitat_sim.gfx.DEFAULT_LIGHTING_KEY
    cfg.override_scene_light_defaults = True
    camera = habitat_sim.CameraSensorSpec()
    camera.uuid = 'human_rgb'
    camera.sensor_type = habitat_sim.SensorType.COLOR
    camera.sensor_subtype = habitat_sim.SensorSubType.PINHOLE
    camera.resolution = [480, 640]
    camera.position = [0.0, 0.0, 0.0]
    camera.hfov = 90
    agent = habitat_sim.agent.AgentConfiguration()
    agent.sensor_specifications = [camera]
    sim = habitat_sim.Simulator(habitat_sim.Configuration(cfg, [agent]))
    try:
        state = habitat_sim.AgentState()
        state.position = [5.0, 5.0, 7.0]
        matrix = mn.Matrix4.look_at(mn.Vector3(*state.position),
                                   mn.Vector3(0, 0.5, 0), mn.Vector3(0, 1, 0))
        state.rotation = quaternion.from_rotation_matrix(np.asarray(matrix.rotation()))
        sim.get_agent(0).set_state(state)
        frame = np.array(sim.get_sensor_observations()['human_rgb'], copy=True)
        rgb = frame[:, :, :3]
        assert rgb.shape == (480, 640, 3) and rgb.dtype == np.uint8
        colors = len(np.unique(rgb.reshape(-1, 3), axis=0))
        # Flat untextured geometry legitimately has very few distinct colors.
        assert colors > 1 and rgb.std() > 5, (colors, rgb.std())
        target = args.output / 'rgb.png'
        with target.open('xb') as f:
            viz_utils.observation_to_image(frame, 'color').save(f, format='PNG')
        with Image.open(target) as saved:
            saved.load()
            assert np.array_equal(np.asarray(saved.convert('RGB')), rgb)
        report = {
            'status': 'PASS', 'scene': str(scene),
            'scene_sha256': hashlib.sha256(scene.read_bytes()).hexdigest(),
            'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'shape': list(rgb.shape), 'dtype': str(rgb.dtype),
            'unique_colors': colors, 'std': float(rgb.std()),
            'range': [int(rgb.min()), int(rgb.max())],
            'camera_position': list(state.position), 'camera_target': [0, 0.5, 0],
            'gpu_device_id': -1, 'hfov': 90,
            'lighting': 'DEFAULT_LIGHTING_KEY',
        }
        with (args.output / 'validation.json').open('x') as f:
            json.dump(report, f, indent=2)
            f.write('\n')
        print(json.dumps(report, indent=2))
    finally:
        sim.close()


if __name__ == '__main__':
    main()
