"""Reversible constant-add equality oracle for synthetic modular subset-sum.
Clean ancillary wires, abstract gates only; not quantum hardware or best attack.
"""
import json,math,random,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'vqc006-r02'))
from quantum_oracle import Circuit
from math_screen import mitm
SEED=202612050610

def build(a,b,target):
    n=len(a);acc=list(range(n,n+b));flag=n+b;scratch=list(range(flag+1,flag+1+max(b-2,n-3,0)));c=Circuit(flag+1+len(scratch),scratch)
    for i,w in enumerate(a):
        for j in range(b):
            if (w>>j)&1:
                for t in reversed(range(j+1,b)):c.mcx([i]+acc[j:t],acc[t])
                c.x(acc[j],(i,))
    compute=c.g.copy();zeros=[v for i,v in enumerate(acc) if not (target>>i)&1]
    for v in zeros:c.x(v)
    c.mcx(acc,flag)
    for v in reversed(zeros):c.x(v)
    c.g.extend(reversed(compute));return c,flag

def experiment():
    rng=random.Random(SEED);rows=[]
    for n,b in ((4,3),(6,5),(8,8),(10,12),(12,16)):
        q=1<<b;a=[rng.randrange(q) for _ in range(n)];s=rng.getrandbits(n);target=sum(v for i,v in enumerate(a) if s>>i&1)%q;c,flag=build(a,b,target)
        m=0;checks=0
        for x in range(1<<n):
            valid=sum(v for i,v in enumerate(a) if x>>i&1)%q==target;m+=valid
            for f in (0,1):
                inp=x|(f<<flag);assert c.run(inp)==inp^(int(valid)<<flag);checks+=1
        count,_,entries=mitm(a,q,target);assert count==m
        d=Circuit(c.q,c.scratch)
        for i in range(n):d.x(i)
        d.mcx(list(range(n-1)),n-1)
        for i in range(n):d.x(i)
        cc,dc=c.counts(),d.counts();T=7*(cc.get('CCX',0)+dc.get('CCX',0));theta=math.asin(math.sqrt(m/(1<<n)));it=max(0,round(math.pi/(4*theta)-.5));rows.append({'n':n,'b':b,'weights':a,'target':target,'solutions':m,'basis_checks':checks,'qubits':c.q,'oracle_gate_counts':cc,'oracle_abstract_depth':c.depth(),'diffuser_gate_counts':dc,'diffuser_H':2*n+2,'T_per_iteration':T,'grover_iterations':it,'ideal_known_M_success':math.sin((2*it+1)*theta)**2,'T_total':it*T,'classical_mitm_entries':entries})
    return {'seed':SEED,'rows':rows}
if __name__=='__main__':print(json.dumps(experiment(),indent=2,sort_keys=True))
