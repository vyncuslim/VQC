import json,unittest,random
from pathlib import Path
from fractions import Fraction as F
from bias_projection import spectrum,channel,verify_channel,experiment as math_experiment
from integral_column import scalar_crosscheck, family

HERE=Path(__file__).resolve().parent
MATH=json.loads((HERE/'math-raw.json').read_text())
HASH=json.loads((HERE/'integral-raw.json').read_text())

class MathTests(unittest.TestCase):
    def test_and_example(self):
        table=sum(int((z&3)==3)<<z for z in range(8)); w=spectrum(table,3)
        self.assertEqual((w[0],w[1]),(F(1,2),F(1,2)))
        self.assertEqual(channel(w[0],w[1],F(4,5)),(F(-2,7),F(5,7),F(2,7)))
    def test_balanced(self):
        for table in range(256):
            w=spectrum(table,3)
            if not w[0]:
                for t in range(1,8):self.assertEqual(verify_channel(table,3,t,F(4,5)),F(4,5)*abs(w[t]))
    def test_constant_and_full_noise(self):
        for t in range(1,8):
            for table in (0,255): self.assertEqual(verify_channel(table,3,t,F(4,5)),0)
            self.assertEqual(verify_channel(128,3,t,F(0)),0)
    def test_negative_coefficient(self):
        a,b,lam=channel(F(-1,2),F(-1,2),F(4,5))
        self.assertEqual((a,b,lam),(F(-2,7),F(-5,7),F(2,7)))
    def test_parseval(self):
        for table in range(256):
            w=spectrum(table,3); self.assertEqual(sum(x*x for x in w),1)
            self.assertEqual(max(abs(x) for x in w[1:])>0,abs(w[0])<1)
    def test_exhaustive_reproduce(self): self.assertEqual(math_experiment(),MATH)

class IntegralTests(unittest.TestCase):
    def test_scalar(self): self.assertEqual(scalar_crosscheck(),150)
    def test_fresh_complete_column(self):
        r=family(2,2,202612050699,1,[0,1],4)
        self.assertEqual(r['rows'][2]['columns_full_bijection'],2)
        self.assertEqual(r['rows'][3]['balanced_bytes'],4)
    def test_archived_families(self):
        cases=HASH['cases']; self.assertEqual(len(cases),5)
        self.assertEqual(HASH['input_states'],327680)
        self.assertEqual(HASH['round_evaluations'],2359296)
        for c in cases[:4]:
            self.assertTrue(c['complete_column']); h,w=c['h'],c['w']
            self.assertEqual(c['rows'][2]['columns_full_bijection'],w)
            self.assertEqual(c['rows'][3]['xor_hex'],'00'*(h*w))
    def test_fullwidth_negative_control(self):
        c=HASH['cases'][-1]; self.assertEqual((c['h'],c['w']),(8,16))
        self.assertFalse(c['complete_column'])
        self.assertEqual(c['rows'][3]['balanced_bytes'],0)

if __name__=='__main__': unittest.main(verbosity=2)
