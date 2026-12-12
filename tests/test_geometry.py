import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
import numpy as np
import support
from common import ROOT, defaults, executable, export, write_source
from encoding import encode
from mesh import geometric_checks, inspect, read_stl, relief_variant, surface_heights, write_stl
from validate import validate


class MeshTests(unittest.TestCase):
    def test_ascii_preserves_coordinate_precision(self):
        mesh=support.cube()+1e-9
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'clean.stl'
            write_stl(path,mesh)
            np.testing.assert_equal(read_stl(path),mesh)
            self.assertEqual(inspect(read_stl(path))['errors'],[])

    def test_variant_rejects_structural_changes(self):
        with self.assertRaises(ValueError):
            relief_variant(support.cube(),defaults(),dict(defaults(),width=40))

    def test_watertight_cube(self):
        result=inspect(support.cube())
        self.assertEqual(result["errors"],[])
        self.assertAlmostEqual(result["volume_mm3"],1)

    def test_open_mesh_rejected(self):
        self.assertFalse(inspect(support.cube()[:-1])["watertight"])

    def test_reversed_winding_rejected(self):
        self.assertIn("Nonpositive oriented volume",inspect(support.cube()[:,::-1])["errors"])

    def test_disconnected_rejected(self):
        self.assertEqual(inspect(np.concatenate([support.cube(),support.cube()+3]))["components"],2)

    def test_nonmanifold_rejected(self):
        mesh=support.cube()
        self.assertFalse(inspect(np.concatenate([mesh,mesh[:1]]))["manifold"])

    def test_touching_vertex_rejected(self):
        mesh=np.concatenate([support.cube(),support.cube()+1])
        self.assertIn("Nonmanifold vertices",inspect(mesh)["errors"])

    def test_ray_intersection(self):
        heights=surface_heights(support.cube(),0.2,0.3)
        self.assertEqual(sorted(heights),[0,1])

    def test_binary_stl(self):
        mesh=support.cube()
        data=b'\0'*80+struct.pack('<I',len(mesh))
        for tri in mesh:
            data+=struct.pack('<12fH',0,0,0,*tri.flatten(),0)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'cube.stl'
            path.write_bytes(data)
            np.testing.assert_equal(read_stl(path),mesh)

    def test_ascii_stl(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'cube.stl'
            path.write_text('solid cube\n'+''.join('facet normal 0 0 0\nouter loop\n'+''.join('vertex '+' '.join(map(str,v))+'\n' for v in tri)+'endloop\nendfacet\n' for tri in support.cube())+'endsolid cube\n')
            np.testing.assert_equal(read_stl(path),support.cube())

    def test_unrelated_mesh_rejected(self):
        result=geometric_checks(support.cube(),defaults())
        self.assertIn("Missing dot or incorrect relief",result["errors"])
        json.dumps(result,allow_nan=False)

    def test_source_generation(self):
        with tempfile.TemporaryDirectory() as folder:
            path=write_source(defaults(),Path(folder))
            self.assertIn('include <',path.read_text())
            self.assertIn('cells = [[1]];',path.read_text())
            self.assertIn('assembly.scad',path.read_text())


class OpenSCADTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.binary=executable()
        except RuntimeError as exc:
            if os.environ.get('REQUIRE_OPENSCAD')=='1':
                raise RuntimeError('OpenSCAD is required for this test run') from exc
            raise unittest.SkipTest(str(exc))

    def test_all_families_export_and_validate(self):
        # Low-resolution smoke tests; production generation is a separate CLI batch.
        with tempfile.TemporaryDirectory() as folder:
            for family in range(1,7):
                with self.subTest(family=family):
                    path=export(dict(defaults(),family=family,resolution=24),Path(folder),self.binary)
                    result=validate(path)
                    self.assertTrue(result['accepted'],result)

    def test_edge_orientation(self):
        with tempfile.TemporaryDirectory() as folder:
            path=export(dict(defaults(),orientation='on_edge',resolution=24),Path(folder),self.binary)
            result=validate(path)
            self.assertTrue(result['accepted'],result)

    def test_customized_geometry_and_numeric_text(self):
        with tempfile.TemporaryDirectory() as folder:
            p=dict(defaults(),family=3,width=44,length=70,thickness=6,grip=3.2,
                   edge_radius=0.8,dot_diameter=1.6,dot_spacing_x=2.6,dot_spacing_y=2.6,
                   finishing_compensation=0.1,dot_curvature=0.9,cells=encode('12'),resolution=24)
            path=export(p,Path(folder),self.binary)
            result=validate(path)
            self.assertTrue(result['accepted'],result)

    def test_rotated_character(self):
        with tempfile.TemporaryDirectory() as folder:
            p=dict(defaults(),family=3,character_rotation=90,cells=encode('g'),resolution=24)
            path=export(p,Path(folder),self.binary)
            result=validate(path)
            self.assertTrue(result['accepted'],result)

    def test_batch_transform_matches_direct_csg(self):
        with tempfile.TemporaryDirectory() as folder:
            reference=dict(defaults(),family=3,cells=encode('abc'),resolution=24)
            base=read_stl(export(reference,Path(folder),self.binary))
            target=dict(reference,relief_index=2,orientation='on_edge')
            direct=read_stl(export(target,Path(folder),self.binary))
            derived=relief_variant(base,reference,target)
            self.assertEqual(inspect(derived)['errors'],[])
            self.assertEqual(geometric_checks(derived,target)['errors'],[])
            self.assertAlmostEqual(inspect(derived)['volume_mm3'],inspect(direct)['volume_mm3'],delta=0.05)

    def test_material_saving_preserves_valid_geometry(self):
        with tempfile.TemporaryDirectory() as folder:
            p=dict(defaults(),family=3,resolution=24)
            efficient=validate(export(p,Path(folder),self.binary))
            baseline=validate(export(dict(p,efficient=False),Path(folder),self.binary))
            self.assertTrue(efficient['accepted'],efficient)
            self.assertTrue(baseline['accepted'],baseline)
            self.assertLess(efficient['topology']['volume_mm3'],baseline['topology']['volume_mm3'])


if __name__=="__main__":
    unittest.main()
