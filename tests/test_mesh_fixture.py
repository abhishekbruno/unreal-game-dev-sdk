import json
import struct
import unittest

from scripts.mesh_fixture import build_glb


class OriginalMeshFixtureTests(unittest.TestCase):
    def test_wire_format_is_self_contained_and_deterministic(self):
        glb = build_glb()
        self.assertEqual(glb, build_glb())
        self.assertEqual(struct.unpack_from("<4sII", glb), (b"glTF", 2, len(glb)))
        json_size, chunk_type = struct.unpack_from("<I4s", glb, 12)
        self.assertEqual(chunk_type, b"JSON")
        doc = json.loads(glb[20:20 + json_size])
        bin_size, bin_type = struct.unpack_from("<I4s", glb, 20 + json_size)
        self.assertEqual(bin_type, b"BIN\x00")
        self.assertEqual(doc["buffers"], [{"byteLength": bin_size}])
        self.assertEqual(len(glb), 28 + json_size + bin_size)
        attrs = doc["meshes"][0]["primitives"][0]["attributes"]
        self.assertEqual(doc["accessors"][attrs["POSITION"]]["count"], 24)
        self.assertEqual(doc["accessors"][attrs["NORMAL"]]["count"], 24)
