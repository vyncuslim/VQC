"""Research-only planted multivariate quadratic Boolean systems and clean reversible oracles."""
import collections, itertools, math, random
import numpy as np

def instance(n,m,seed):
    rng=random.Random(seed); secret=rng.randrange(1<<n)
    pairs=list(itertools.combinations(range(n),2))
    eqs=[(rng.randrange(2),tuple(i for i in range(n) if rng.randrange(2)),tuple(p for p in pairs if rng.randrange(2))) for _ in range(m)]
    return eqs, tuple(eval_eq(e,secret) for e in eqs), secret

def eval_eq(eq,x):
    c,lin,pairs=eq
    for i in lin: c^=(x>>i)&1
    for i,j in pairs: c^=((x>>i)&(x>>j)&1)
    return c

def match(eqs,target,x): return all(eval_eq(e,x)==b for e,b in zip(eqs,target))

def mcx(controls,flag,scratch):
    k=len(controls)
    if k==0:return [('X',flag)]
    if k==1:return [('CX',controls[0],flag)]
    if k==2:return [('CCX',*controls,flag)]
    if len(scratch)<k-2:raise ValueError('need clean scratch')
    g=[('CCX',controls[0],controls[1],scratch[0])]
    for i in range(2,k-1):g.append(('CCX',scratch[i-2],controls[i],scratch[i-1]))
    return g+[('CCX',scratch[k-3],controls[-1],flag)]+g[::-1]

def compile_oracle(n,eqs,target,shared=False):
    m=len(eqs); flag=n+m; scratch=list(range(flag+1,flag+1+max(n-2,m-2,0)))
    offset=flag+1+len(scratch)
    pairreg={p:offset+i for i,p in enumerate(sorted(set(p for e in eqs for p in e[2])))} if shared else {}
    g=[('CCX',*p,a) for p,a in pairreg.items()]
    for k,(c,lin,pairs) in enumerate(eqs):
        t=n+k
        # Set equality bit to 1 exactly when equation agrees with target.
        if 1^c^target[k]:g.append(('X',t))
        g.extend(('CX',i,t) for i in lin)
        g.extend(('CX',pairreg[p],t) if shared else ('CCX',*p,t) for p in pairs)
    middle=mcx(list(range(n,n+m)),flag,scratch)
    return g+middle+g[::-1],offset+len(pairreg),flag,scratch

def apply(g,x):
    for op,*w in g:
        if op=='X' or all((x>>i)&1 for i in w[:-1]):x^=1<<w[-1]
    return x

def stats(g):
    counts=collections.Counter(i[0] for i in g); last={}
    for op,*w in g:
        layer=1+max((last.get(i,0) for i in w),default=0)
        for i in w:last[i]=layer
    return {'X':counts['X'],'CX':counts['CX'],'CCX':counts['CCX'],'H':counts['H'],'T_count_7T':7*counts['CCX'],'abstract_gate_depth':max(last.values(),default=0),'serial_15gate_upper_bound':counts['X']+counts['CX']+counts['H']+15*counts['CCX']}

def diffuser(n,flag,scratch):
    h=[('H',i) for i in range(n)]; x=[('X',i) for i in range(n)]
    return h+x+mcx(list(range(n)),flag,scratch)+x+h

def simulate(marked,steps):
    # Exact search-register amplitudes, after proven clean phase kickback. Not full ancilla simulation.
    a=np.ones(len(marked))/math.sqrt(len(marked)); marked=np.asarray(marked,dtype=bool)
    for _ in range(steps):
        a[marked]*=-1;a=2*a.mean()-a
    return float(np.sum(a[marked]**2)),float(np.sum(a*a))

def run():
    rows=[]; seeds=[120505,120506,120507]
    for n in (4,6,8,10,16,32,64):
        for seed in seeds:
            eqs,b,s=instance(n,n,seed); row={'n':n,'m':n,'seed':seed,'planted':s,'terms':sum(len(e[2]) for e in eqs),'variants':{}}
            marked=None
            if n<=10:
                marked=[match(eqs,b,x) for x in range(1<<n)]; M=sum(marked); theta=math.asin(math.sqrt(M/(1<<n)))
                steps=max(0,round(math.pi/(4*theta)-.5)); p,norm=simulate(marked,steps)
                row.update(solutions=M,grover_iterations=steps,probability=p,theory=math.sin((2*steps+1)*theta)**2,norm=norm)
            for shared in (False,True):
                g,q,flag,scratch=compile_oracle(n,eqs,b,shared); d=diffuser(n,flag,scratch)
                r={'qubits':q,'oracle':stats(g),'iteration':stats(g+d)}
                samples=range(1<<n) if marked is not None else [s]+[random.Random(seed+i).getrandbits(n) for i in range(16)]
                checks=0
                for x in samples:
                    want=match(eqs,b,x)
                    for y in (0,1):
                        assert apply(g,x|(y<<flag))==x|((y^want)<<flag)
                        checks+=1
                r['basis_checks']=checks
                if marked is not None:r['total_T']=r['iteration']['T_count_7T']*steps
                row['variants']['shared' if shared else 'direct']=r
            rows.append(row)
    return rows
if __name__=='__main__':
    import json
    print(json.dumps(run(),indent=2,sort_keys=True))
