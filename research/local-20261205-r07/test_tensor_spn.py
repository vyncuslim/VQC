import unittest, json, random
from pathlib import Path
import numpy as np
from tensor_spn import *

class Screening(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=json.loads(Path(__file__).with_name('raw.json').read_text())
    def test_box_selection(self):
        self.assertEqual(choose(),(CANDIDATE,55))
        for s in BOXES.values():
            self.assertEqual(sorted(s),list(range(16)))
            self.assertEqual(max(max(row) for row in ddt(s)[1:]),4)
            self.assertEqual(max(abs(v) for row in lat(s)[1:] for v in row[1:]),8)
    def test_single_transition(self):
        self.assertEqual(ddt(CANDIDATE)[1][8],4)
        self.assertTrue(all(ddt(PRESENT)[a][b]==0 for a in (1,2,4,8) for b in (1,2,4,8)))
    def test_groups_partition(self):
        for n in (16,256,512,1024):
            for axis in axes(n):
                self.assertEqual(sorted(p for g in groups(n,axis) for p in g),list(range(n)))
    def test_support(self):
        for n in (16,256,512,1024):
            for b in (0,n//2,n-1):
                for r in range(1,len(axes(n))+1):
                    self.assertEqual(support(n,b,r).bit_count(),min(n,4**r))
    def test_inverse(self):
        rng=random.Random(SEED)
        for n in (16,256,512,1024):
            for mode in BOXES:
                for r in (1,2,5,12):
                    x=rng.getrandbits(n)
                    self.assertEqual(transform(transform(x,n,mode,r),n,mode,r,True),x)
    def test_exact_table(self):
        for mode in BOXES:
            y=table16(mode,2)
            self.assertEqual(len(np.unique(y)),65536)
            for x in (0,1,100,65535): self.assertEqual(y[x],transform(x,16,mode,2))
    def test_exact_path_probability(self):
        x=np.arange(65536,dtype=np.uint32)
        for mode,count in (('candidate',4096),('present_control',0)):
            y=table16(mode,2)
            self.assertEqual(np.count_nonzero((y^y[x^1])==(1<<15)),count)
    def test_walsh(self):
        a=[1,-1,1,-1,1,1,-1,-1]
        self.assertEqual(fwht(a).tolist(),[sum(a[x]*(-1)**((x&m).bit_count()%2) for x in range(8)) for m in range(8)])
    def test_collision_counts(self):
        for r in self.raw['exact16']:
            self.assertTrue(r['permutation']); t=r['truncation']; c=t['counts']
            self.assertEqual(sum(c),256); self.assertEqual(sum(v*(v-1)//2 for v in c),t['collision_pairs'])
    def test_wide_records(self):
        self.assertEqual(len(self.raw['wide']),42)
        for r in self.raw['wide']:
            self.assertEqual(r['inverse_ok'],64); self.assertEqual(r['violations'],0)
            self.assertTrue(all(0<w<=s for w,s in zip(r['weights'],r['support_sizes'])))
    def test_path_records(self):
        for r in self.raw['path_trials']:
            counts=r['exact_target_prefix_counts']; self.assertEqual(r['trials'],16384)
            self.assertTrue(all(a>=b for a,b in zip(counts,counts[1:])))
            self.assertTrue(all(a<=b for a,b in zip(counts,r['single_difference_counts'])))
            if r['mode']=='present_control': self.assertFalse(any(r['single_difference_counts']))

if __name__=='__main__': unittest.main()
