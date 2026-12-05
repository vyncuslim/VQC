"""R10: deterministic scheduling and hypothetical fault-tolerance sensitivity, not hardware."""
import collections, json, math, pathlib, sys
from decimal import Decimal, localcontext
PRIOR=pathlib.Path(__file__).resolve().parent.parent/'local-20261205-r05'
sys.path.insert(0,str(PRIOR))
import mq_oracle as mq
# Same exact decomposition as R05 test_toffoli_decomp (T/Td both consume a state).
def expand(g):
    for op,*w in g:
        if op!='CCX':
            yield (op,*w); continue
        a,b,c=w
        yield from [('H',c),('CX',b,c),('Td',c),('CX',a,c),('T',c),('CX',b,c),('Td',c),('CX',a,c),('T',b),('T',c),('H',c),('CX',a,b),('T',a),('Td',b),('CX',a,b)]

def schedule(g,q):
    last=[0]*q; ts=collections.Counter(); counts=collections.Counter()
    for op,*w in expand(g):
        layer=1+max(last[i] for i in w)
        for i in w:last[i]=layer
        counts[op]+=1
        if op in ('T','Td'):ts[layer]+=1
    depth=max(last,default=0)
    return dict(depth=depth,T_layers=len(ts),T_total=sum(ts.values()),peak_T=max(ts.values(),default=0),elementary_count=sum(counts.values()),T_width_hist=dict(sorted(collections.Counter(ts.values()).items())))

def slots(s,f,latency=5):
    # Layer barriers, no storage/pipelining across layers, ideal synchronized supply.
    return s['depth']-s['T_layers']+sum(c*max(1,latency*((int(w)+f-1)//f)) for w,c in s['T_width_hist'].items())

def grover(n,M):
    if not 1<=M<=1<<n:raise ValueError('M')
    theta=math.asin(math.sqrt(M/(1<<n)))
    return max(0,round(math.pi/(4*theta)-.5))

def estimate(s,q,n,M,p,f,latency=5,patches_per_factory=20):
    # Model-only: all logical patches (including hypothetical factory patches)
    # exposed for all cycles. 0.05 budget for patch faults + 0.05 for residual
    # magic-state errors; latter is a requirement, NOT an achieved factory fidelity.
    with localcontext() as ctx:
        ctx.prec=50
        p=Decimal(p)
        if not 0<p<Decimal('.01') or f<1:raise ValueError('domain')
        R=grover(n,M); L=R*slots(s,f,latency)+2; Q=q+patches_per_factory*f
        for d in range(3,202,2):
            cycles=L*d
            pl=Decimal('.1')*(100*p)**((d+1)//2)
            risk=Q*cycles*pl
            if risk<=Decimal('.05'):break
        else:raise ValueError('distance not found')
        T=R*s['T_total']
        return dict(M=M,iterations=R,p=str(p),factories=f,slots_per_iteration=slots(s,f,latency),logical_patches=Q,distance=d,cycles=cycles,physical_patch_qubits=Q*(2*d*d-1),patch_cycle_exposure=Q*cycles,patch_failure_proxy=str(risk),required_magic_error_per_state=str(Decimal('.05')/T) if T else None,total_T=T,seconds_at_1us=str(Decimal(cycles)/1000000),qubit_cycles=Q*(2*d*d-1)*cycles,classical_expected_queries=str(Decimal((1<<n)+1)/Decimal(M+1)))

def run():
    rows=[]
    for old in json.loads((PRIOR/'raw.json').read_text()):
        n,m,seed=old['n'],old['m'],old['seed']; eq,b,_=mq.instance(n,m,seed)
        for kind in ('direct','shared'):
            g,q,flag,a=mq.compile_oracle(n,eq,b,kind=='shared'); g+=mq.diffuser(n,flag,a)
            s=schedule(g,q); prev=old['variants'][kind]
            assert q==prev['qubits'] and s['T_total']==prev['iteration']['T_count_7T'] and s['elementary_count']==prev['iteration']['serial_15gate_upper_bound']
            assert sum(s['T_width_hist'].values())==s['T_layers']
            ms=[old['solutions']] if 'solutions' in old else [1,4,16]
            models=[estimate(s,q,n,M,p,f) for M in ms for p in ('0.0001','0.001','0.003') for f in (1,4,16,64,256,1024)]
            rows.append(dict(n=n,m=m,seed=seed,kind=kind,qubits=q,solution_count_basis='R05 exhaustive record' if 'solutions' in old else 'hypothetical',schedule=s,models=models))
    return rows
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
