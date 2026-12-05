import itertools
import unittest
from fractions import Fraction
from dense_fourier import parity, walsh, exact_lpn_counts, project, bitwords, trial
import random

class TestDenseFourier(unittest.TestCase):
    def test_parseval_all_3_bit_functions(self):
        for bits in range(256):
            f = [(bits >> i) & 1 for i in range(8)]
            w = walsh(f, 3)
            self.assertEqual(sum(v*v for v in w), 64)
            self.assertGreaterEqual(max(map(abs,w)), 3)

    def test_exact_marginal_all_2bit_functions(self):
        # 16 predicates * 3 nonzero secrets * 4 masks * 3 noise probabilities.
        for bits,s,mask,noise in itertools.product(range(16),range(1,4),range(4),(0,1,2)):
            f = [(bits >> i) & 1 for i in range(4)]
            coeff = walsh(f, 2)[mask]
            counts = exact_lpn_counts(2, 2, f, s, mask, noise, 4)
            eta = (1 - (1-2*Fraction(noise,4))*Fraction(abs(coeff),4))/2
            for cp in range(4):
                self.assertEqual(counts[cp,0]+counts[cp,1],64)
                self.assertEqual(Fraction(counts[cp,1],64),eta)

    def test_exact_marginal_selected_3bit_functions(self):
        for f in ([0,1,1,0,1,0,0,1], [0,1,0,1,0,1,1,0], [1,0,1,1,0,0,1,0]):
            for s,mask in itertools.product(range(1,4),range(8)):
                coeff = walsh(f,3)[mask]
                counts = exact_lpn_counts(2,3,f,s,mask,1,4)
                eta = (1-Fraction(abs(coeff),16))/2
                for cp in range(4):
                    self.assertEqual(counts[cp,0]+counts[cp,1],256)
                    self.assertEqual(Fraction(counts[cp,1],256),eta)

    def test_null_projection(self):
        for mask in range(4):
            for negate in range(2):
                counts = {}
                for a,b,c,y in itertools.product(range(4),range(4),range(4),range(2)):
                    t = project(((a,b),c,y),mask,negate)
                    counts[t] = counts.get(t,0)+1
                self.assertEqual(set(counts.values()),{16})
                self.assertEqual(len(counts),8)

    def test_wrong_candidates_fair(self):
        # Full predictions for independent nonzero secrets are pairwise fair
        # conditional on the dense projections, because c is uniform.
        for a,b,s,t in itertools.product(range(4),range(4),range(1,4),range(1,4)):
            if s == t: continue
            pairs = [( (parity(a&s)&parity(b&s))^parity(c&s),
                       (parity(a&t)&parity(b&t))^parity(c&t)) for c in range(4)]
            self.assertEqual(set(pairs),{(0,0),(0,1),(1,0),(1,1)})

    def test_bitword_scores(self):
        vectors = [0,3,7,1,2,4,5,6]
        for s,p in enumerate(bitwords(vectors,3)):
            self.assertEqual(p,sum(parity(v&s)<<i for i,v in enumerate(vectors)))

    def test_balanced_no_dc(self):
        f = [(z&1)^(((z>>1)&1)&((z>>2)&1)) for z in range(8)]
        co = walsh(f,3)
        self.assertEqual(co[0],0)
        self.assertEqual(co[1],4)
        self.assertEqual(max(map(abs,co)),4)

    def test_noiseless_recovery(self):
        for kind in ('BDPP','BALANCED3'):
            r=trial(8,128,0,kind,random.Random(12))
            self.assertTrue(r['results']['full']['unique_correct'])
            self.assertTrue(r['results']['best_fourier']['unique_correct'])

if __name__=='__main__': unittest.main()
