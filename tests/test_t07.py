import copy
import json
import unittest
from edit.schema import validate

class SchemaTests(unittest.TestCase):
    def setUp(self):
        with open('docs/frame.json') as f: self.row=json.load(f)
    def test_sample_and_future_phases(self):
        validate(self.row)
        for shot,phase in [('S5','impact'),('S7','remnant')]:
            row=copy.deepcopy(self.row); row.update(shot=shot,phase=phase,basis='illustration',t_s=1,d_m=None,v_rel_m_s=None,remaining_ref_s=None)
            if shot=='S7': row['bodies']=[row['bodies'][0]]; row['bodies'][0]['id']='C'
            validate(row)
    def test_bad_rows(self):
        mutations=[lambda r:r.update(frame=True),lambda r:r.pop('effects'),lambda r:r.update(t_s=float('nan')),lambda r:r['bodies'][1].update(id='A'),lambda r:r['bodies'][0].update(mass_kg=-1),lambda r:r['bodies'][0].update(axes_m=[1,-1,1]),lambda r:r['bodies'][0].update(xyz_m=[1,2]),lambda r:r['effects'].update(vapor=2),lambda r:r.update(t_s=1,shot='S5',phase='impact',basis='illustration')]
        for mutate in mutations:
            r=copy.deepcopy(self.row); mutate(r)
            with self.subTest(row=r), self.assertRaises(ValueError): validate(r)
