import json, math, unittest
from decimal import Decimal
from fault_cost import *
class Tests(unittest.TestCase):
    def test_toffoli(self):
        s=schedule([('CCX',0,1,2)],3)
        self.assertEqual((s['T_total'],s['elementary_count']),(7,15))
    def test_disjoint_parallel(self):
        s=schedule([('T',0),('T',1),('Td',0),('CX',0,1)],2)
        self.assertEqual((s['depth'],s['T_width_hist'],s['T_total']),(3,{1:1,2:1},3))
    def test_wire_dependencies(self):
        s=schedule([('H',0),('CX',0,1),('T',1),('H',0)],2)
        self.assertEqual(s['depth'],3)
    def test_slots(self):
        s=schedule([('T',0),('T',1),('Td',0),('CX',0,1)],2)
        self.assertEqual((slots(s,1),slots(s,2)),(16,11))
    def test_grover(self):
        self.assertEqual(grover(64,1),3373259426)
        self.assertEqual(grover(4,16),0)
    def test_distance_minimal(self):
        s=schedule([('T',0),('T',1),('CX',0,1)],2)
        x=estimate(s,2,64,1,'0.001',4); d=x['distance']
        self.assertLessEqual(Decimal(x['patch_failure_proxy']),Decimal('.05'))
        self.assertGreater(Decimal('.1')*Decimal('.1')**((d-1)//2)*x['logical_patches']*(x['cycles']//d)*(d-2),Decimal('.05'))
    def test_magic_budget(self):
        s=schedule([('T',0),('Td',1)],2);x=estimate(s,2,64,1,'0.001',4)
        self.assertAlmostEqual(float(Decimal(x['required_magic_error_per_state'])*x['total_T']),.05)
    def test_monotonic_error(self):
        s=schedule([('CCX',0,1,2)],3)
        ds=[estimate(s,3,32,1,p,4)['distance'] for p in ('0.0001','0.001','0.003')]
        self.assertEqual(ds,sorted(ds));self.assertGreater(ds[-1],ds[0])
    def test_invalid(self):
        with self.assertRaises(ValueError):estimate(schedule([],1),1,4,1,'0.01',1)
        with self.assertRaises(ValueError):grover(4,17)
    def test_prior_counts_and_all_models(self):
        rows=json.loads((pathlib.Path(__file__).parent/'raw.json').read_text());self.assertEqual(len(rows),42)
        self.assertEqual(sum(len(r['models']) for r in rows),1404)
        for r in rows:
            self.assertEqual(sum(int(k)*v for k,v in r['schedule']['T_width_hist'].items()),r['schedule']['T_total'])
            for x in r['models']:
                self.assertLessEqual(Decimal(x['patch_failure_proxy']),Decimal('.05'))
                self.assertEqual(x['physical_patch_qubits'],x['logical_patches']*(2*x['distance']**2-1))
if __name__=='__main__':unittest.main(verbosity=2)
