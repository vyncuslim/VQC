"""Synthetic unbalanced-predicate projections; never use as a cryptosystem."""
from fractions import Fraction as F
from itertools import product
from collections import Counter
import json


def parity(n): return n.bit_count() & 1

def spectrum(table,k):
    return tuple(F(sum((-1)**(((table>>z)&1)^parity(z&t)) for z in range(1<<k)),1<<k) for t in range(1<<k))

def channel(w0,wt,rho):
    """Output sign expectation given observed sign y, and resulting correlation."""
    mu=rho*w0
    b=F(1 if wt>=0 else -1)/(1+abs(mu))
    a=-b*mu
    return a,b,b*rho*wt

def verify_channel(table,k,t,rho):
    w=spectrum(table,k); mu=rho*w[0]; a,b,lam=channel(w[0],w[t],rho)
    assert max(abs(a+b),abs(a-b))<=1
    assert abs(b)==1/(1+abs(mu))
    for p in (0,1):
        zs=[z for z in range(1<<k) if parity(z&t)==p]
        bias=rho*F(sum((-1)**((table>>z)&1) for z in zs),len(zs))
        assert bias==mu+(-1)**p*rho*w[t]
        # Independent explicit two-outcome probability calculation.
        pplus=(1+bias)/2
        outplus=pplus*(1+a+b)/2+(1-pplus)*(1+a-b)/2
        assert 2*outplus-1==(-1)**p*lam
    # Null with the same marginal label bias, independent of mask.
    nullplus=(1+mu)/2
    assert nullplus*(1+a+b)/2+(1-nullplus)*(1+a-b)/2==F(1,2)
    return lam

def mask_check():
    k,n=3,2;count=0
    for s in range(1,1<<n):
        for t in range(1,1<<k):
            buckets=[Counter() for _ in range(1<<n)]
            for masks in product(range(1<<n),repeat=k):
                c=z=0
                for j,v in enumerate(masks):
                    z|=parity(v&s)<<j
                    if t>>j&1:c^=v
                buckets[c][z]+=1
            assert all(sum(b.values())==16 for b in buckets)
            for table in range(1<< (1<<k)):
                w=spectrum(table,k)
                for c,bucket in enumerate(buckets):
                    observed=F(sum(q*(-1)**((table>>z)&1) for z,q in bucket.items()),sum(bucket.values()))
                    assert observed==w[0]+(-1)**parity(c&s)*w[t]
                    count+=1
    return count

def experiment():
    k=3; rho_values=[F(1),F(4,5),F(3,5),F(2,5),F(1,5),F(0)];out=[]; checks=0
    for rho in rho_values:
        hist=Counter(); informative=0;nonconstant=0;balanced=0
        for table in range(1<<(1<<k)):
            w=spectrum(table,k); nonconstant+=int(abs(w[0])!=1);balanced+=int(w[0]==0)
            lams=[verify_channel(table,k,t,rho) for t in range(1,1<<k)];checks+=len(lams)
            best=max(lams);informative+=int(best>0);hist[str(best)]+=1
            assert best==rho*max(map(abs,w[1:]))/(1+rho*abs(w[0]))
        out.append({'rho':str(rho),'eta':str((1-rho)/2),'nonconstant':nonconstant,'balanced':balanced,'informative':informative,'best_correlation_histogram':dict(sorted(hist.items()))})
    # AND of two bits, represented on three input bits (third ignored).
    table=sum(int((z&3)==3)<<z for z in range(8));w=spectrum(table,3);rho=F(4,5)
    a,b,lam=channel(w[0],w[1],rho)
    return {'tables':256,'mask_channels_checked':checks,'conditional_mask_cells':mask_check(),'rows':out,'and_example':{'walsh0':str(w[0]),'walsh1':str(w[1]),'rho':str(rho),'a':str(a),'b':str(b),'lambda':str(lam),'eta_out':str((1-lam)/2)}}

if __name__=='__main__': print(json.dumps(experiment(),indent=2,sort_keys=True))
