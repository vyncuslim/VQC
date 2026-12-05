"""Strict stateless AND reference using STANDARD algorithms, not a VQC primitive."""
import sys,pathlib,tempfile,json,random
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'vqc006-r01'))
from research import keypair, sign, verify, frame, flip
ALG=('ML-DSA-65','SLH-DSA-SHA2-128f'); SIZES=(3309,17088)
DOMAIN=b'VQC006-stateless-and-reference-v1'; MAX_MESSAGE=4096; MAX_CTX=256

def transcript(pks,epoch,ctx,msg):
    if not 0<=epoch<2**32 or len(pks)!=2 or len(ctx)>MAX_CTX or len(msg)>MAX_MESSAGE:raise ValueError('fields')
    return frame(DOMAIN,*[a.encode() for a in ALG],epoch.to_bytes(4,'big'),*(p.read_bytes() for p in pks),ctx,msg)
def pack(sigs):
    if tuple(map(len,sigs))!=SIZES:raise ValueError('signature sizes')
    return frame(DOMAIN,*sigs)
def parse(packet):
    lengths=(len(DOMAIN),*SIZES)
    if len(packet)!=sum(lengths)+12:raise ValueError('packet size')
    p=0;out=[]
    for n in lengths:
        if int.from_bytes(packet[p:p+4],'big')!=n:raise ValueError('field size')
        p+=4;out.append(packet[p:p+n]);p+=n
    if out[0]!=DOMAIN or p!=len(packet):raise ValueError('domain')
    return out[1:]
def issue(d,sks,pks,epoch,ctx,msg):
    m=transcript(pks,epoch,ctx,msg)
    return pack([sign(d,sk,m) for sk in sks])
def check(d,pks,epoch,ctx,msg,packet):
    try:sigs=parse(packet);m=transcript(pks,epoch,ctx,msg)
    except ValueError:return False
    # Evaluate both even when the first fails; not a constant-time guarantee.
    return all([verify(d,pk,m,s) for pk,s in zip(pks,sigs)])
def experiment():
    rng=random.Random(202612050604);rows=[]
    with tempfile.TemporaryDirectory() as p:
        d=pathlib.Path(p);pairs=[keypair(d,alg,f'key{i}') for i,alg in enumerate(ALG)];sks,pks=map(list,zip(*pairs));_,other=keypair(d,ALG[0],'other');ctx=b'vqc synthetic'
        for i in range(8):
            msg=rng.randbytes(17+i);packet=issue(d,sks,pks,1,ctx,msg);s1,s2=parse(packet)
            negatives={
                'message':(pks,1,ctx,msg+b'x',packet), 'context':(pks,1,b'wrong',msg,packet),
                'epoch':(pks,2,ctx,msg,packet), 'key':([other,pks[1]],1,ctx,msg,packet),
                'sig1':(pks,1,ctx,msg,pack([flip(s1),s2])), 'sig2':(pks,1,ctx,msg,pack([s1,flip(s2)])),
                'missing_component':(pks,1,ctx,msg,frame(DOMAIN,s1)), 'trailing':(pks,1,ctx,msg,packet+b'\0'),
                'length':(pks,1,ctx,msg,flip(packet,3)), 'domain':(pks,1,ctx,msg,flip(packet,4)),
                'reversed_keys':(pks[::-1],1,ctx,msg,packet), 'overlength_message':(pks,1,ctx,b'x'*(MAX_MESSAGE+1),packet)}
            rows.append({'case':i,'valid':check(d,pks,1,ctx,msg,packet),'signature_lengths':list(map(len,(s1,s2))),'envelope_length':len(packet),'negative':{name:not check(d,*args) for name,args in negatives.items()}})
    assert all(r['valid'] and all(r['negative'].values()) for r in rows)
    return {'algorithms':ALG,'rows':rows}
if __name__=='__main__':print(json.dumps(experiment(),sort_keys=True,indent=2))
