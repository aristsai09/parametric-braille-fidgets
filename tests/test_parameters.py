import unittest
import support
from common import check, configurations, defaults, dot_centers, parser, relief, transform
from encoding import encode


class ParameterTests(unittest.TestCase):
    def test_reconstruction_presets(self):
        for preset in ('v1','v2','v3'):
            configs=list(configurations(parser('test').parse_args(['--preset',preset])))
            self.assertEqual(len(configs),6)
            for p in configs:
                self.assertEqual(p['efficient'],preset=='v3')
                self.assertEqual(p['finishing_compensation'],0 if preset=='v1' else 0.15)

    def test_override_precedence(self):
        args=parser('test').parse_args(['--family','3','--preset','v1','--text','abc','--set','reinforcement=0.2'])
        p=list(configurations(args))[0]
        self.assertEqual(p['reinforcement'],0.2)
        self.assertEqual(p['cells'],encode('abc'))

    def test_all_default_combinations(self):
        for f in range(1,7):
            for h in range(3):
                for o in ("face_up","on_edge"):
                    check(dict(defaults(),family=f,relief_index=h,orientation=o))

    def test_invalid_parameters(self):
        cases={"grip":0.1,"wall":0.1,"width":0,"length":float('nan'),"reinforcement":-1,
               "dot_diameter":2.5,"dot_curvature":0,"relief_index":3,"orientation":"sideways",
               "edge_radius":2,"cell_pitch":2,"resolution":13,"guard_height":3,
               "cells":[[1,1]],"efficient":"true","relief_settings":[1,2],"finishing_compensation":-1}
        for key,value in cases.items():
            with self.subTest(key=key),self.assertRaises(ValueError):
                check(dict(defaults(),**{key:value}))

    def test_text_fit(self):
        check(dict(defaults(),cells=encode("abc")))
        with self.assertRaises(ValueError):
            check(dict(defaults(),cells=encode("alphabet")))

    def test_dot_coordinates(self):
        p=dict(defaults(),cells=[[1,2,3,4,5,6]])
        centers=dot_centers(p)
        self.assertEqual([round(c[0],4) for c in centers],[-1.25]*3+[1.25]*3)
        self.assertEqual([round(c[1],4) for c in centers],[26.5,24,21.5]*2)
        self.assertAlmostEqual(centers[0][2],5.8)

    def test_rotation(self):
        p=dict(defaults(),character_rotation=90)
        self.assertEqual(dot_centers(p)[0][:2],[-2.5,22.75])

    def test_relief_compensation(self):
        p=defaults()
        self.assertAlmostEqual(relief(p),0.8)
        self.assertAlmostEqual(relief(dict(p,finishing_compensation=0)),0.65)

    def test_orientation_roundtrip(self):
        p=dict(defaults(),orientation="on_edge")
        for point in ([3,4,5],[-19,-32,0],[19,32,5.8]):
            recovered=transform(transform(point,p),p,inverse=True)
            for a,b in zip(recovered,point):
                self.assertAlmostEqual(a,b)


if __name__=="__main__":
    unittest.main()
