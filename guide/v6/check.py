"""Regression tests for the guide's recorded Blueflame mix. No network."""
import unittest
from replay import cases, panels
from discharge import remaining_shocks, discharge


class DischargeTests(unittest.TestCase):
    def test_outputs(self):
        z = {"parts": [23, 150, 78.2]}
        self.assertEqual(discharge(z, False, 0), (0, 0, 78.2))
        self.assertEqual(discharge(z, True, 0), (23, 0, 78.2))
        self.assertEqual(discharge(z, False, 3), (0, 450, 78.2))
        self.assertEqual(discharge(z, True, 4), (23, 600, 78.2))

    def test_taken(self):
        for count in range(3):
            self.assertEqual(remaining_shocks(count, False), count)
            self.assertEqual(remaining_shocks(count, True), max(0, count-1))

    def test_tempest_switch(self):
        for i in range(3):
            key, opt, _, _, _ = cases[f'YK6Mb{i}/hold']
            self.assertEqual(opt['swapoff'], f'ao29YK6Drop{i}')
            for suffix in ('', 'Buff'):
                on = panels[key + suffix]['skill']['D']
                off = panels[opt['swapoff'] + suffix]['skill']['D']
                def hit(panel, shock):
                    return panel['h'] * sum(discharge(panel, shock, 3))
                with self.subTest(key=key, suffix=suffix):
                    self.assertAlmostEqual(hit(on, False) / hit(off, False), 1, places=5)
                    self.assertGreater(hit(on, True), hit(off, True))
                    self.assertAlmostEqual(hit(on, True) - hit(off, True),
                                           on['h'] - off['h'], delta=5)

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
