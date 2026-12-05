"""Clean reversible linear-kernel predicate; explicitly not a best quantum attack."""
import sys,json,math,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'vqc006-r02'))
from quantum_oracle import Circuit
from matrix_tensor import random_gl,inv,mul,equations,elim,null,SEED

def build(rows,n):
    basis=list(elim(rows)[0].values());r=len(basis);out=list(range(n,n+r));flag=n+r;scratch=list(range(flag+1,flag+1+max(r-2,n-2,0)));c=Circuit(flag+1+len(scratch),scratch)
    for row,t in zip(basis,out):
        for i in range(n):
            if row>>i&1:c.x(t,[i])
    compute=c.g.copy()
    for t in out:c.x(t)
    c.mcx(out,flag)
    for t in reversed(out):c.x(t)
    c.g.extend(reversed(compute))
    # Remove x=0, which always passes homogeneous linear equations.
    for i in range(n):c.x(i)
    c.mcx(list(range(n)),flag)
    for i in reversed(range(n)):c.x(i)
    return c,flag

def case(d,rng):
    n=d*d;s=random_gl(rng,d);si=inv(s,d);a=[random_gl(rng,d) for _ in range(3)];b=[mul(mul(s,x,d),si,d) for x in a];rows=sum([equations(x,y,d) for x,y in zip(a,b)],[]);ns,xors=null(rows,n)
    basis=list(elim(rows)[0].values());c,flag=build(rows,n);marked=[];checks=0
    for x in range(1<<n):
        valid=x!=0 and not any((v&x).bit_count()&1 for v in basis)
        if valid:marked.append(x)
        for f in (0,1):
            a=x|(f<<flag);assert c.run(a)==a^(int(valid)<<flag);checks+=1
    assert len(marked)==(1<<len(ns))-1 and s in marked
    diff=Circuit(c.q,c.scratch)
    for i in range(n):diff.x(i)
    diff.mcx(list(range(n-1)),n-1)
    for i in range(n):diff.x(i)
    oc,dc=c.counts(),diff.counts();t=7*(oc.get('CCX',0)+dc.get('CCX',0));theta=math.asin(math.sqrt(len(marked)/(1<<n)));it=max(0,round(math.pi/(4*theta)-0.5))
    return dict(d=d,unknown_bits=n,rank=len(basis),nullity=len(ns),marked=len(marked),basis_checks=checks,qubits=c.q,oracle_counts=oc,abstract_depth=c.depth(),diffuser_counts=dc,diffuser_H=2*n+2,T_per_iteration=t,ideal_known_M_iterations=it,T_total=t*it,ideal_success=math.sin((2*it+1)*theta)**2,classical_elimination_row_xors=xors)
def experiment():
    rng=random.Random(SEED+99);return dict(seed=SEED+99,rows=[case(d,rng) for d in (2,3,4)])
if __name__=='__main__':print(json.dumps(experiment(),indent=2,sort_keys=True))
