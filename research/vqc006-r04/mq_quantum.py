"""Reversible MQ preimage predicate for the toy coupled model. No hardware."""
import sys,random,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'vqc006-r02'))
from quantum_oracle import Circuit
from coupled_mq import keygen,eval_map,SEED

def build(pk,target,o):
    n=len(pk[0]);out=list(range(n,n+o));flag=n+o;scratch=list(range(flag+1,flag+1+max(o-2,n-3)));c=Circuit(flag+1+len(scratch),scratch)
    for i,v in enumerate(pk[0]):
        for j,b in enumerate(out):
            if v>>j&1:c.x(b,[i])
    for (i,k),v in pk[1].items():
        for j,b in enumerate(out):
            if v>>j&1:c.x(b,[i,k])
    compute=c.g.copy();zeros=[w for j,w in enumerate(out) if not target>>j&1]
    for w in zeros:c.x(w)
    c.mcx(out,flag)
    for w in reversed(zeros):c.x(w)
    c.g.extend(reversed(compute));return c,flag

def experiment():
    rng=random.Random(SEED+99);rows=[]
    for o in (4,6,8):
        pk,_=keygen(o,rng);n=2*o;t=rng.randrange(1<<o);c,flag=build(pk,t,o)
        marked=[x for x in range(1<<n) if eval_map(pk,x)==t];assert marked
        xs=list(range(1<<n)) if n<=12 else sorted(set(rng.sample(range(1<<n),512)+marked));checks=0
        for x in xs:
            for f in (0,1):
                a=x|(f<<flag);assert c.run(a)==a^((eval_map(pk,x)==t)<<flag);checks+=1
        d=Circuit(c.q,c.scratch)
        for j in range(n):d.x(j)
        d.mcx(list(range(n-1)),n-1)
        for j in range(n):d.x(j)
        oc,dc=c.counts(),d.counts();t_iter=7*(oc.get('CCX',0)+dc.get('CCX',0));theta=math.asin(math.sqrt(len(marked)/(1<<n)));it=max(0,round(math.pi/(4*theta)-0.5))
        rows.append(dict(n=n,o=o,target=t,marked=len(marked),basis_checks=checks,exhaustive_basis=n<=12,qubits=c.q,oracle_counts=oc,oracle_abstract_depth=c.depth(),diffuser_counts=dc,diffuser_h=2*n+2,T_per_iteration=t_iter,ideal_known_m_iterations=it,ideal_success=math.sin((2*it+1)*theta)**2,T_total=t_iter*it,random_order_classical_mean=((1<<n)+1)/(len(marked)+1)))
    return dict(seed=SEED+99,rows=rows)
if __name__=='__main__':print(json.dumps(experiment(),sort_keys=True,indent=2))
