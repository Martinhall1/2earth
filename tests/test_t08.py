import unittest
from config.load import load
from edit.clock import samples
from sim.contact import solve
from tools.timeline import R, elapsed

class ClockTests(unittest.TestCase):
    def test_default(self):
        rows=samples(load(),'A'); self.assertEqual(len(rows),1152)
        for i,d in ((143,100),(287,20),(575,5)):
            self.assertAlmostEqual(rows[i]['t_s'],elapsed(d*R)-solve(),delta=0.001)
        self.assertAlmostEqual(rows[863]["t_s"],-10)
        self.assertEqual(rows[-1]['t_s'],0)
        self.assertTrue(all(a['t_s'] < b['t_s'] for a,b in zip(rows,rows[1:])))
        self.assertGreaterEqual(sum(r["t_s"]>=-18 for r in rows),13)
    def test_30fps_and_invalid(self):
        cfg=load(); cfg['fps']=30; rows=samples(cfg,'A')
        self.assertEqual(len(rows),1440)
        for i,d in ((179,100),(359,20),(719,5)):
            self.assertAlmostEqual(rows[i]['t_s'],elapsed(d*R)-solve(),delta=0.001)
        self.assertTrue(all(a['t_s'] < b['t_s'] for a,b in zip(rows,rows[1:])))
        self.assertEqual(rows[-1]['t_s'],0)
        with self.assertRaises(ValueError): samples(cfg,'B')
