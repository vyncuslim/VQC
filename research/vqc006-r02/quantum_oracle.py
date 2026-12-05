"""Exact reversible gate construction for the toy BCH syndrome predicate.
Classical basis-state evaluation, no real quantum hardware or fault-tolerant compilation.
"""
import json,math,random
from collections import Counter
from code_kem import keygen,errors,syndrome,N,R,T,SEED

class Circuit:
    def __init__(self,q,scratch):self.q=q;self.scratch=scratch;self.g=[]
    def x(self,t,controls=()):
        assert len(controls)<=2 and t not in controls and len(set(controls))==len(controls)
        self.g.append((sum(1<<c for c in controls),1<<t))
    def mcx(self,ctrl,t):
        assert len(ctrl)==len(set(ctrl)) and t not in ctrl
        if len(ctrl)<=2:self.x(t,ctrl);return
        a=self.scratch[:len(ctrl)-2];assert len(a)==len(ctrl)-2 and not set(a)&(set(ctrl)|{t})
        i=len(self.g);self.x(a[0],ctrl[:2])
        for j in range(1,len(a)):self.x(a[j],(a[j-1],ctrl[j+1]))
        setup=self.g[i:].copy();self.x(t,(a[-1],ctrl[-1]));self.g.extend(reversed(setup))
    def run(self,state):
        for c,t in self.g:
            if state&c==c:state^=t
        return state
    def counts(self):return dict(sorted(Counter(['X','CX','CCX'][c.bit_count()] for c,t in self.g).items()))
    def depth(self):
        levels=[0]*self.q
        for c,t in self.g:
            mask=c|t;inds=[]
            while mask:
                b=mask&-mask;inds.append(b.bit_length()-1);mask^=b
            layer=1+max(levels[i] for i in inds)
            for i in inds:levels[i]=layer
        return max(levels,default=0)
def build(pk,ct):
    weight=(N+1).bit_length()-1 if (N+1)&N==0 else (N+1).bit_length()
    assert weight==4
    sb=list(range(N,N+R));wb=list(range(N+R,N+R+weight));flag=N+R+weight
    # 12 scratch wires suffice also for a 14-control diffuser MCX.
    scratch=list(range(flag+1,flag+1+max(R+weight-2,N-3)));q=flag+1+len(scratch)
    c=Circuit(q,scratch)
    for i,col in enumerate(pk):
        for j,w in enumerate(sb):
            if col>>j&1:c.x(w,(i,))
        # controlled increment of the weight register; descending order preserves carry inputs
        for j in reversed(range(1,weight)):c.mcx([i]+wb[:j],wb[j])
        c.x(wb[0],(i,))
    compute=c.g.copy();value=ct|(T<<R);zeros=[w for i,w in enumerate(sb+wb) if not value>>i&1]
    for w in zeros:c.x(w)
    c.mcx(sb+wb,flag)
    for w in reversed(zeros):c.x(w)
    c.g.extend(reversed(compute))
    return c,flag

def experiment():
    rng=random.Random(SEED+606);pk,_=keygen(rng);target=errors()[37];ct=syndrome(pk,target);c,flag=build(pk,ct)
    solutions=[];checks=0
    for e in range(1<<N):
        marked=e.bit_count()==T and syndrome(pk,e)==ct
        if marked:solutions.append(e)
        for f in (0,1):
            inp=e|(f<<flag);out=c.run(inp);assert out==inp^(int(marked)<<flag);checks+=1
    assert solutions==[target]
    # Logical diffuser: H^n X^n, H on last wire, C^(n-1)X, H, X^n H^n.
    d=Circuit(c.q,c.scratch)
    for i in range(N):d.x(i)
    d.mcx(list(range(N-1)),N-1)
    for i in range(N):d.x(i)
    counts=c.counts();diff=d.counts();total={k:counts.get(k,0)+diff.get(k,0) for k in ('X','CX','CCX')};total['H']=2*N+2
    space=1<<N;theta=math.asin(math.sqrt(len(solutions)/space));iterations=round(math.pi/(4*theta)-0.5)
    # 7 T/Tdag per exact CCX; excludes H/X/CX (Clifford), state preparation/routing/EC.
    return {'public_key':pk.hex(),'ciphertext':ct,'marked_solutions':len(solutions),'basis_checks':checks,'qubits':c.q,'oracle':counts,'oracle_abstract_depth':c.depth(),'diffuser':{**diff,'H':2*N+2},'iteration_gates':total,'T_per_iteration':7*total['CCX'],'search_space':space,'grover_iterations':iterations,'ideal_success':math.sin((2*iterations+1)*theta)**2,'T_total':7*total['CCX']*iterations,'classical_weight_two_candidates':len(errors()),'ideal_weight_two_grover_queries':round(math.pi/(4*math.asin(math.sqrt(1/len(errors()))))-0.5)}
if __name__=='__main__':print(json.dumps(experiment(),sort_keys=True,indent=2))
