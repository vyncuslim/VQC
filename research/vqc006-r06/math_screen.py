"""Synthetic mathematical screening only. Not an admitted cryptographic primitive."""
import itertools, json, random
from collections import Counter, deque
from fractions import Fraction
from math import comb
SEED=202612050606

def parity(x): return x.bit_count() & 1

def xor_solve(rows,n):
    basis={}; inconsistent=False; work=0
    for a,b in rows:
        while a:
            i=a.bit_length()-1
            if i not in basis: basis[i]=(a,b);break
            c,d=basis[i];a^=c;b^=d;work+=1
        else: inconsistent |= bool(b)
    if inconsistent:return len(basis),None,work
    s=0
    for i,(a,b) in sorted(basis.items()):
        if parity(a&s)^b:s|=1<<i
    assert all(parity(a&s)==b for a,b in rows)
    return len(basis),s,work

def clause_screen(rng):
    # Uniform odd parity truth patterns exclude all-false and have all proper marginals fair.
    balances=[]; runs=[]
    for k in range(3,7):
        support=[z for z in range(1<<k) if parity(z)]
        checked=0
        for mask in range(1,(1<<k)-1):
            c=Counter(z&mask for z in support)
            assert len(c)==1<<mask.bit_count() and len(set(c.values()))==1
            checked+=1
        balances.append({'arity':k,'support':len(support),'proper_marginals':checked})
        for n in (24,48,96):
            for trial in range(4):
                s=rng.getrandbits(n);rows=[];sign_counts=[[0,0] for _ in range(n)]
                for _ in range(8*n):
                    idx=rng.sample(range(n),k);z=rng.choice(support)
                    neg=sum((((s>>i)&1)^((z>>j)&1))<<j for j,i in enumerate(idx))
                    mask=sum(1<<i for i in idx);rhs=1^parity(neg);rows.append((mask,rhs))
                    assert parity(s&mask)==rhs
                rank,recovered,ops=xor_solve(rows,n)
                # even arity implies complement ambiguity; a known public anchor is a separate model.
                arank,anchored,aops=xor_solve(rows+[(1,s&1)],n)
                # Ordinary uniformly satisfied OR has explicit per-variable sign bias.
                for _ in range(8*n):
                    idx=rng.sample(range(n),k);z=rng.randrange(1,1<<k)
                    for j,i in enumerate(idx):sign_counts[i][((s>>i)&1)^((z>>j)&1)]+=1
                majority=sum((a>b)<<i for i,(a,b) in enumerate(sign_counts)) # truth bit =1 if sign 0 more likely
                runs.append({'k':k,'n':n,'trial':trial,'rank':rank,'secret':s,'solution':recovered,'row_xors':ops,'anchor_rank':arank,'anchor_solution':anchored,'anchor_row_xors':aops,'or_majority_correct_bits':n-(s^majority).bit_count()})
    return {'balance':balances,'runs':runs,'ordinary_or_expected_sign_bias':[{'k':k,'prob_truth_bit_inferred_from_one_literal':str(Fraction(1<<(k-1),(1<<k)-1))} for k in range(3,7)]}

def sums(a,q):
    out=[0]
    for v in a:out += [(x+v)%q for x in out]
    return out

def mitm(a,q,t):
    mid=len(a)//2;left=sums(a[:mid],q);right=sums(a[mid:],q)
    counts=Counter(left);first={}
    for i,x in enumerate(left):first.setdefault(x,i)
    total=0;solution=None
    for j,x in enumerate(right):
        wanted=(t-x)%q;total+=counts[wanted]
        if solution is None and wanted in first:solution=first[wanted]|(j<<mid)
    return total,solution,len(left)+len(right)

def subset_screen(rng):
    rows=[]
    for n in (10,16,22):
        for b in (n//2,n,n+4):
            q=1<<b
            for trial in range(12):
                a=[rng.randrange(q) for _ in range(n)];s=rng.getrandbits(n);t=sum(v for i,v in enumerate(a) if s>>i&1)%q
                count,found,entries=mitm(a,q,t)
                assert count>=1 and found is not None and sum(v for i,v in enumerate(a) if found>>i&1)%q==t
                if n==10:assert count==sums(a,q).count(t)
                rows.append({'n':n,'b':b,'trial':trial,'weights':a,'secret':s,'target':t,'preimages':count,'found':found,'entries':entries,'expected_other_preimages':str(Fraction((1<<n)-1,q))})
    # Exact pair collision check for all ordered unequal binary vectors, every weight vector mod 4 (n=3).
    n=3;q=4;checks=0
    ws=list(itertools.product(range(q),repeat=n))
    for x in range(1<<n):
        for y in range(1<<n):
            if x==y:continue
            c=sum(sum(v*(((x>>i)&1)-((y>>i)&1)) for i,v in enumerate(a))%q==0 for a in ws)
            assert c==q**(n-1);checks+=1
    return {'rows':rows,'exact_collision_pairs':checks,'weights_per_exact_pair':len(ws)}

def inverse(p):return tuple(p.index(i) for i in range(len(p)))
def graph_solve(n,q,edges):
    adj=[[] for _ in range(n)];operations=0
    for u,v,p in edges:adj[u].append((v,p));adj[v].append((u,inverse(p)))
    unseen=set(range(n));components=[];all_solution={};total=1
    while unseen:
        root=min(unseen);component={root};queue=deque([root])
        while queue:
            u=queue.popleft()
            for v,p in adj[u]:
                if v not in component:component.add(v);queue.append(v)
        unseen-=component;valid=[]
        for label in range(q):
            labels={root:label};queue=deque([root]);ok=True
            while queue and ok:
                u=queue.popleft()
                for v,p in adj[u]:
                    t=p[labels[u]];operations+=1
                    if v in labels:
                        if labels[v]!=t:ok=False;break
                    else:labels[v]=t;queue.append(v)
            if ok:valid.append(labels)
        total*=len(valid);components.append(len(valid))
        if valid:all_solution.update(valid[0])
    return total,tuple(all_solution[i] for i in range(n)) if total else None,operations,components

def graph_screen(rng):
    rows=[]
    for q in (4,8,16,32):
        for n in (16,64):
            for trial in range(6):
                secret=tuple(rng.randrange(q) for _ in range(n));edges=[]
                pairs=[(rng.randrange(v),v) for v in range(1,n)]+[tuple(rng.sample(range(n),2)) for _ in range(n)]
                for u,v in pairs:
                    p=list(range(q));rng.shuffle(p);i=p.index(secret[v]);p[i],p[secret[u]]=p[secret[u]],p[i];edges.append((u,v,tuple(p)))
                count,found,ops,comps=graph_solve(n,q,edges)
                assert count>=1 and all(p[found[u]]==found[v] for u,v,p in edges)
                u,v,p=edges[0];bad=edges+[(u,v,tuple((x+1)%q for x in p))]
                assert graph_solve(n,q,bad)[0]==0
                rows.append({'q':q,'n':n,'trial':trial,'edges':len(edges),'secret':secret,'count':count,'found':found,'operations':ops,'inconsistent_control_rejected':True})
    return rows

def experiment():
    rng=random.Random(SEED)
    return {'seed':SEED,'clause':clause_screen(rng),'subset':subset_screen(rng),'graph':graph_screen(rng)}
if __name__=='__main__': print(json.dumps(experiment(),indent=2,sort_keys=True))
