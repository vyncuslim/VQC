import unittest, random
from collections import Counter
from fractions import Fraction
from bent_lift import *

class TestBentLift(unittest.TestCase):
    def test_pair_lift_exhaustive(self):
        for n in (1,2,3,4):
            for s in range(1<<n):
                for a in range(1<<n):
                    for b in range(1<<n):
                        self.assertEqual(parity(pair_coeff(a,b,n)&lift(s,n)),parity(a&s)*parity(b&s))
    def test_dual_expectation_exhaustive(self):
        n=3
        for v in range(1<<dim(n)):
            total=sum((-1)**parity(pair_coeff(a,b,n)&v) for a in range(1<<n) for b in range(1<<n))
            self.assertEqual(Fraction(total,1<<(2*n)),Fraction(1,1<<dual_matrix_rank(v,n)))
    def test_alt_rank_even(self):
        for n in (3,4,5):
            for v in range(1<<(n*(n-1)//2)):
                self.assertEqual(alt_rank(v,n)%2,0)
    def test_walsh_bent(self):
        for k in range(1,6):
            self.assertEqual(set(map(abs,walsh_bent(k))),{1<<k})
    def test_uniform_diagonal_exact(self):
        n=3
        for v in range(1<<dim(n)):
            t=sum((-1)**parity((pair_coeff(a,b,n)^c)&v) for a in range(1<<n) for b in range(1<<n) for c in range(1<<n))
            expected=Fraction(0) if v&((1<<n)-1) else Fraction(1,1<<dual_matrix_rank(v,n))
            self.assertEqual(Fraction(t,1<<(3*n)),expected)
    def test_rank_support(self):
        rng=random.Random(7)
        for n in (8,16,32):
            for k in (1,2,4):
                for _ in range(20):
                    a,_=sample(rng,n,k,1)
                    self.assertLessEqual(alt_rank(a>>n,n),2*k)
    def test_exact_tv_against_enum(self):
        n=4; N=1<<(n*(n-1)//2)
        counts=Counter(pair_coeff(a,b,n)>>n for a in range(1<<n) for b in range(1<<n)); denom=1<<(2*n)
        for k in (1,2,3):
            d={0:1}
            for _ in range(k):
                nxt=Counter()
                for x,w in d.items():
                    for y,f in counts.items(): nxt[x^y]+=w*f
                d=nxt
            tv=sum(abs(Fraction(d.get(x,0),denom**k)-Fraction(1,N)) for x in range(N))/2
            self.assertEqual(tv,exact_offdiag_tv(n,k))
    def test_basis_correctness(self):
        rng=random.Random(8)
        for n in (3,6,10):
            for k in (1,4,8): self.assertTrue(noiseless(rng,n,k)['correct'])
    def test_basis_error_equivalence(self):
        rng=random.Random(9)
        for n in (4,7):
            for _ in range(20):
                for a,b in ((0,1),(1,10),(1,2)):
                    r=noisy_basis(rng,n,2,a,b)
                    self.assertEqual(r['exact_lift'],r['basis_errors']==0)
                    if r['exact_lift']: self.assertTrue(r['valid_lift'])
    def test_noisy_basis_rejects_inconsistent_rows(self):
        b=Basis(); b.insert(1,0)
        with self.assertRaises(ValueError): b.insert(1,1)

if __name__=='__main__': unittest.main(verbosity=2)
