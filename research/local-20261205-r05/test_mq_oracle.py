import itertools, math, unittest
import numpy as np
from mq_oracle import *
class TestOracle(unittest.TestCase):
    def test_mcx(self):
        for k in range(7):
            g=mcx(list(range(k)),k,list(range(k+1,2*k+1)))
            for x in range(1<<k):
                for y in (0,1):self.assertEqual(apply(g,x|(y<<k)),x|((y^(x==(1<<k)-1))<<k))
    def test_planted(self):
        for seed in range(12):
            e,b,s=instance(7,9,seed); self.assertTrue(match(e,b,s))
    def test_clean_both_targets(self):
        for n,m in [(3,1),(4,2),(5,7),(6,6)]:
            e,b,s=instance(n,m,56)
            for shared in (False,True):
                g,q,f,a=compile_oracle(n,e,b,shared)
                for x in range(1<<n):
                    for y in (0,1): self.assertEqual(apply(g,x|(y<<f)),x|((y^match(e,b,x))<<f))
    def test_inverse(self):
        e,b,s=instance(4,4,1);g,q,f,a=compile_oracle(4,e,b,True)
        for x in range(1<<min(q,12)):self.assertEqual(apply(g[::-1],apply(g,x)),x)
    def test_cost_formula(self):
        for n,m in [(4,1),(5,2),(6,7)]:
            e,b,s=instance(n,m,12);P=sum(len(i[2]) for i in e);U=len(set(p for i in e for p in i[2]));conj=max(0,2*m-3)
            for shared in (False,True):
                g,q,f,a=compile_oracle(n,e,b,shared); self.assertEqual(stats(g)['CCX'],2*(U if shared else P)+conj);self.assertEqual(q,n+m+1+max(n-2,m-2,0)+(U if shared else 0))
    def test_grover(self):
        for n in (3,4,5):
            for M in (1,2,3,1<<n):
                marked=[i<M for i in range(1<<n)];theta=math.asin(math.sqrt(M/(1<<n)))
                for t in range(8):
                    p,norm=simulate(marked,t);self.assertAlmostEqual(p,math.sin((2*t+1)*theta)**2);self.assertAlmostEqual(norm,1)
    def test_toffoli_decomp(self):
        # Standard exact 7-T decomposition, explicitly compare full 8x8 unitary.
        H=np.array([[1,1],[1,-1]],complex)/math.sqrt(2);T=np.diag([1,np.exp(1j*math.pi/4)]);U=np.eye(8,dtype=complex)
        def single(mat,q):return np.kron(np.kron(mat if q==2 else np.eye(2),mat if q==1 else np.eye(2)),mat if q==0 else np.eye(2))
        def cx(a,b):return np.eye(8)[:,[x^(((x>>a)&1)<<b) for x in range(8)]]
        for gate in [single(H,2),cx(1,2),single(T.conj(),2),cx(0,2),single(T,2),cx(1,2),single(T.conj(),2),cx(0,2),single(T,1),single(T,2),single(H,2),cx(0,1),single(T,0),single(T.conj(),1),cx(0,1)]:U=gate@U
        expected=np.eye(8)[:,[x^(((x&1)&((x>>1)&1))<<2) for x in range(8)]];np.testing.assert_allclose(U,expected,atol=1e-12)
    def test_empty_quadratic(self):
        e=[(0,(),()),(1,(),())];b=(0,1)
        for shared in (False,True):
            g,q,f,a=compile_oracle(3,e,b,shared)
            for x in range(8):self.assertEqual(apply(g,x),x|(1<<f))
if __name__=='__main__':unittest.main(verbosity=2)
