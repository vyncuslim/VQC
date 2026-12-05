import unittest,random,itertools,json
from pathlib import Path
from block_decode import *
class TestBlockDecode(unittest.TestCase):
    def test_basis(self):
        c=[3,6,5,8,0,14]; b=Basis(c)
        self.assertEqual(len(b.indices),3)
        for v in c:self.assertEqual(syndrome([c[i] for i in b.indices],b.coords(v)),v)
    def test_outside_span(self):
        with self.assertRaises(ValueError):decode([1,1],2)
    def test_loops_and_coloops(self):
        _,_,g=components([0,1,2,3,4,0]); self.assertEqual(g,[[0],[1,2,3],[4],[5]])
    def test_minimum_counts(self):
        self.assertEqual(decode([1,1,2,2],3)[:2],(2,4))
    def test_zero_syndrome(self):self.assertEqual(decode([0,1,1],0)[:3],(0,1,0))
    def test_exact_exhaustive(self):
        rng=random.Random(8)
        for _ in range(12):
            c=[rng.randrange(16) for i in range(8)]
            sols={}
            for x in range(256):
                s=syndrome(c,x); sols.setdefault(s,[]).append(x.bit_count())
            for s,ws in sols.items():
                w=min(ws); self.assertEqual(decode(c,s)[:2],(w,ws.count(w)))
    def test_scrambled_partition(self):
        for k in [2,4,8]:
            c,l=block_instance(k,random.Random(k));self.assertTrue(same_partition(components(c)[2],l))
    def test_rank_cap(self):
        with self.assertRaises(ValueError):decode([1,2,3],1,max_rank=1)
    def test_permutation_and_row_mix(self):
        c=[1,2,3,4,8,12]; p,o=scramble(c,4,random.Random(88)); self.assertTrue(same_partition(components(p)[2],[i//3 for i in o]))
    def test_recorded_results(self):
        d=json.loads(Path(__file__).with_name('raw.json').read_text()); self.assertEqual(len(d['instances']),20)
        for row in d['instances']:
            self.assertTrue(row['partition_exact']);self.assertTrue(row['cases'][1]['planted_recovered']);self.assertEqual(row['cases'][1]['min_count'],1)
            self.assertTrue(all(c['global_dp_agrees'] is not False for c in row['cases']))
if __name__=='__main__':unittest.main()
