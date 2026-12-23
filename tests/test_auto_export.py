"""Tests for the export on save. Run with Blender's Python module: pip install bpy, then python -m unittest discover tests"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import blender_tracking


class AutoExportTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.tracking = self.folder / "tracking.json"
        blender_tracking.register()
        self.addCleanup(blender_tracking.unregister)
        self.new_file()

    def new_file(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def save(self, name):
        bpy.ops.wm.save_as_mainfile(filepath=str(self.folder / name))

    def save_tracked_file(self):
        tree = bpy.data.node_groups.new("Case", "GeometryNodeTree")
        tree.nodes.new("ShaderNodeMath")
        bpy.context.scene.geonodes_json_exporter_groups.add().group_ptr = tree
        self.save("main.blend")

    def tracked_inputs(self):
        return json.loads(self.tracking.read_text(encoding="utf-8"))["tracked_inputs"]

    def test_file_that_tracks_nothing_keeps_the_other_files_data(self):
        self.save_tracked_file()
        before = self.tracking.read_bytes()
        self.new_file()
        self.save("other.blend")
        self.assertEqual(self.tracking.read_bytes(), before)
        self.assertEqual(blender_tracking._cached_diff["status"], "OTHER_FILE")

    def test_tracked_file_still_exports_after_reopening(self):
        self.save_tracked_file()
        self.new_file()
        self.save("other.blend")
        bpy.ops.wm.open_mainfile(filepath=str(self.folder / "main.blend"))
        bpy.data.node_groups["Case"].nodes["Math"].inputs[0].default_value = 7.0
        bpy.ops.wm.save_mainfile()
        self.assertEqual(self.tracked_inputs()["Case"]["Math"]["inputs"]["Value[0]"], 7.0)

    def test_file_that_tracks_only_links_keeps_exporting(self):
        self.save("links.blend")
        bpy.data.node_groups.new("Added", "GeometryNodeTree")
        self.save("links.blend")
        self.assertIn("Added", json.loads(self.tracking.read_text(encoding="utf-8"))["all_node_trees"])


if __name__ == "__main__":
    unittest.main()
