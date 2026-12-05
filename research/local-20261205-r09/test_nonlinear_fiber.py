import unittest, random
from nonlinear_fiber import *

class Tests(unittest.TestCase):
    def test_basis(self):
        b=Basis(); self.assertTrue(b.add(3)); self.assertTrue(b.add(6)); self.assertFalse(b.add(5)); self.assertEqual(b.reduce(5),0)
    def test_invertible(self):
        self.assertEqual(len({apply(invertible(7,random.Random(7)),x) for x in range(128)}),128)
    def test_kernel(self):
        cols=[1,2,3,0]; x,k=solve_columns(cols,3)
        self.assertEqual(apply(cols,x),3); self.assertEqual(len(k),2); self.assertTrue(all(apply(cols,z)==0 for z in k))
    def test_bad_target(self):
        with self.assertRaises(ValueError): solve_columns([1,1],2)
    def test_permutation(self):
        for twist in (False,True):
            f=Candidate(8,3,4,random.Random(5),twist); self.assertEqual(len({f(x) for x in range(256)}),256)
    def test_exact_span_and_degree(self):
        for twist in (False,True):
            f=Candidate(8,3,4,random.Random(7),twist); b,d=exact_anf_span(f,8)
            self.assertEqual(len(b),3); self.assertEqual(d,4); self.assertTrue(all(b.reduce(x)==0 for x in f.A[:3]))
    def test_affine_quotient_exhaustive(self):
        f=Candidate(8,3,4,random.Random(8),True); b,c,cols=learn(f,8,random.Random(9))
        for x in range(256): self.assertEqual(b.reduce(f(x)^c),apply(cols,x))
    def test_all_preimages(self):
        f=Candidate(8,3,4,random.Random(10),True); b,c,cols=learn(f,8,random.Random(11))
        for x in range(256):
            got,checks,k=recover(f,b,c,cols,f(x)); self.assertEqual(got,x); self.assertEqual(k,3); self.assertLessEqual(checks,8)
    def test_gray(self):
        x=0; seen={x}; k=[3,6,8]
        for i in range(1,8): x^=k[(i&-i).bit_length()-1]; seen.add(x)
        self.assertEqual(len(seen),8)
    def test_full_rank_control(self):
        rng=random.Random(12); t=list(range(256)); rng.shuffle(t); b,c,cols=learn(t.__getitem__,8,rng)
        self.assertEqual(len(b),8); self.assertEqual(cols,[0]*8)

if __name__=='__main__': unittest.main()
