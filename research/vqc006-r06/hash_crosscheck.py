"""Compile C11 with local OpenSSL, compare independent code against frozen Python R01."""
import ctypes as ct, hashlib, json, os, random, subprocess, sys, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'vqc006-r01'))
from research import perm,sponge
SEED=202612050606

def build(d):
    path=Path(d)/'libvqc.so'
    subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fPIC','-shared',str(ROOT/'hash_ref.c'),'-lcrypto','-o',str(path)],check=True)
    lib=ct.CDLL(str(path));B=ct.POINTER(ct.c_uint8)
    lib.vqc_init.argtypes=[];lib.vqc_init.restype=ct.c_int
    lib.vqc_perm.argtypes=[B,ct.c_uint];lib.vqc_perm.restype=ct.c_int
    lib.vqc_hash.argtypes=[B,ct.c_size_t,B,ct.c_size_t];lib.vqc_hash.restype=ct.c_int
    assert lib.vqc_init()==1
    return lib

def cperm(lib,x,r):
    arr=(ct.c_uint8*128).from_buffer_copy(x);assert lib.vqc_perm(arr,r)==1;return bytes(arr)
def chash(lib,x,n):
    arr=(ct.c_uint8*len(x)).from_buffer_copy(x);out=(ct.c_uint8*n)();assert lib.vqc_hash(arr,len(x),out,n)==1;return bytes(out)

def experiment():
    rng=random.Random(SEED);perms=[];hashes=[]
    with tempfile.TemporaryDirectory() as d:
        lib=build(d)
        states=[bytes(128),bytes([255])*128,bytes(range(128))]+[rng.randbytes(128) for _ in range(29)]
        for i,x in enumerate(states):
            for r in range(1,9):
                c=cperm(lib,x,r);p=perm(x,rounds=r);assert c==p and perm(c,rounds=r,invert=True)==x
                perms.append({'state':i,'rounds':r,'input_sha256':hashlib.sha256(x).hexdigest(),'output_sha256':hashlib.sha256(c).hexdigest()})
        # Frame overhead computed from domain and fields: choose padding boundaries around rate multiples, plus long messages.
        overhead=4+len(b'VQC006-HASH-experimental-v1')+4+2+4
        lengths=sorted(set([0,1,2,63,64,65,127,128,129,255,256,257,1024,4096]+[64*k-overhead+j for k in range(1,5) for j in (-1,0,1)]))
        for l in lengths:
            x=rng.randbytes(l)
            for n in (1,16,32,48,64):
                c=chash(lib,x,n);assert c==sponge(x,n)
                hashes.append({'length':l,'outlen':n,'input_sha256':hashlib.sha256(x).hexdigest(),'digest':c.hex()})
        state=(ct.c_uint8*128)();out=(ct.c_uint8*64)()
        invalid=[lib.vqc_perm(state,0),lib.vqc_perm(state,9),lib.vqc_perm(None,8),lib.vqc_hash(None,1,out,32),lib.vqc_hash(state,1,out,0),lib.vqc_hash(state,1,out,65),lib.vqc_hash(state,1,None,32),lib.vqc_hash(state,2**32,out,32)]
        assert invalid==[0]*len(invalid)
    return {'seed':SEED,'permutations':perms,'hashes':hashes,'invalid_inputs_rejected':len(invalid),'framing_overhead':overhead}

def benchmark():
    rng=random.Random(SEED);x=rng.randbytes(1024);s=rng.randbytes(128)
    with tempfile.TemporaryDirectory() as d:
        lib=build(d);out={}
        for name,fn,count,bytes_per in [('C-permutation',lambda:cperm(lib,s,8),10000,128),('Python-permutation',lambda:perm(s),100,128),('C-hash-1024',lambda:chash(lib,x,32),3000,1024),('Python-hash-1024',lambda:sponge(x,32),50,1024)]:
            t=time.perf_counter();a=None
            for _ in range(count):a=fn()
            dt=time.perf_counter()-t;out[name]={'iterations':count,'seconds':dt,'bytes_per_second':count*bytes_per/dt,'digest_check':hashlib.sha256(a).hexdigest()}
    return out
if __name__=='__main__':print(json.dumps(benchmark() if '--benchmark' in sys.argv else experiment(),indent=2,sort_keys=True))
