"""Regression tests for the guide's recorded Blueflame mix. No network."""
import unittest
from replay import cases, panels
from discharge import raw, discharge


class DischargeTests(unittest.TestCase):
    def test_sources_first(self):
        # 100% fire conversion, 46% gained as fire, 6% of cold gained as lightning
        row = (20, 50, 100, 6, 0, 0, 46)
        self.assertEqual(raw(row, False, 0), (0, 0, 46))
        self.assertEqual(raw(row, True, 0), (20, 0, 55.2))
        self.assertEqual(raw(row, True, 3), (29, 250, 124.2))
        self.assertEqual(raw(row, True, 4), (32, 300, 147.2))
        self.assertEqual(raw(row, False, 4, False), (0, 200, 0))
        self.assertEqual(raw(row[:-1] + (0,), False, 0), (0, 0, 0))

    def test_every_snapshot(self):
        self.assertEqual(len(cases), 211)
        for key, panel in panels.items():
            z = panel['skill']['D']
            with self.subTest(key=key):
                self.assertEqual(list(discharge(z, True, 1)), z['parts'])
                self.assertEqual(discharge(z, True, 0)[1], 0)
                self.assertEqual(discharge(z, False, 4)[0], 0)
                for shock in (False, True):
                    a, b, c = (discharge(z, shock, n) for n in (2, 3, 4))
                    for x, y, v in zip(a, b, c):
                        self.assertAlmostEqual(y - x, v - y)
                        self.assertGreaterEqual(v, y)


if __name__ == '__main__':
    unittest.main()
