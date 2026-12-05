function research(){
  "use strict";
  const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  const pop=x=>{let n=0;while(x){x&=x-1;n++}return n};
  const parity=x=>pop(x)&1;
  function rng(seed){let x=seed>>>0;return ()=>{x^=x<<13;x^=x>>>17;x^=x<<5;return x>>>0}}
  function rank(a,n){const basis=new Array(n).fill(0);let r=0;for(let i=0;i<n;i++){let v=(a>>>(i*n))&((1<<n)-1);while(v){let j=31-Math.clz32(v);if(basis[j])v^=basis[j];else{basis[j]=v;r++;break}}}return r}
  function comb(n,k){const ans=[];function rec(a,i){if(a.length===k){ans.push(a);return}for(let j=i;j<=n-(k-a.length);j++)rec([...a,j],j+1)}rec([],0);return ans}
  function togg(s,x){if(s.has(x))s.delete(x);else s.add(x)}
  function mul(a,b){const out=new Set;for(const i of a)for(const j of b)togg(out,i|j);return out}
  function determinant(M,rows,cols){if(!rows.length)return new Set([0]);const out=new Set;for(let j=0;j<cols.length;j++){const p=mul(M[rows[0]][cols[j]],determinant(M,rows.slice(1),cols.filter((_,i)=>i!==j)));for(const q of p)togg(out,q)}return out}
  function evalPoly(p,x){let y=0;for(const z of p)y^=Number((z&x)===z);return y}
  function affine(A,B,n,m){return Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>{const q=i*n+j,p=new Set;if((B>>>q)&1)p.add(0);for(let t=0;t<m;t++)if((A[t]>>>q)&1)p.add(1<<t);return p}))}
  function value(A,B,x){let y=B;while(x){const b=x&-x;y^=A[31-Math.clz32(b)];x^=b}return y}
  function minorOf(a,n,rows,cols){let z=0;for(let i=0;i<rows.length;i++)for(let j=0;j<cols.length;j++)z|=((a>>>(rows[i]*n+cols[j]))&1)<<(i*cols.length+j);return z}
  function instance(n,r,m,seed,planted){
    const next=rng(seed),mask=(1<<(n*n))-1,A=Array.from({length:2},()=>Array.from({length:m},()=>next()&mask)),x0=planted?next()&((1<<m)-1):null,B=[];
    for(let t=0;t<2;t++){let e=next()&mask;if(planted){while(rank(e,n)>r)e=next()&mask;e=value(A[t],e,x0)}B.push(e)}
    const candidates=[];let evals=0;
    for(let x=0;x<1<<m;x++){const s=rank(value(A[0],B[0],x),n);evals++;if(s<=r){evals++;if(rank(value(A[1],B[1],x),n)<=r)candidates.push(x)}}
    if(planted)assert(candidates.includes(x0),"lost planted witness");
    const k=r+1,subsets=comb(n,k),polys=[];let checks=0;
    for(let t=0;t<2;t++){
      const M=affine(A[t],B[t],n,m);
      for(const rows of subsets)for(const cols of subsets){
        const p=determinant(M,rows,cols);polys.push(p);
        for(const x of [0,(1<<m)-1,next()&((1<<m)-1)]){
          const d=Number(rank(minorOf(value(A[t],B[t],x),n,rows,cols),k)===k);
          assert(evalPoly(p,x)===d,"minor polynomial mismatch");checks++;
        }
        for(const x of candidates){assert(evalPoly(p,x)===0,"valid root rejected");checks++}
      }
    }
    function eliminate(D){
      const mons=Array.from({length:1<<m},(_,i)=>i).filter(i=>pop(i)<=D).sort((a,b)=>pop(a)-pop(b)||a-b),index=new Map(mons.map((x,i)=>[x,i])),bits=mons.map((_,i)=>1n<<BigInt(i)),basis=Array(mons.length).fill(0n);
      let xor=0,rows=0,dim=0;
      function insert(p){let z=0n;for(const x of p){assert(index.has(x),"degree overflow");z^=bits[index.get(x)]}rows++;
        while(z){const h=z.toString(2).length-1;if(basis[h]){z^=basis[h];xor++}else{basis[h]=z;dim++;break}}
      }
      for(const p of polys){insert(p);if(D>k)for(let j=0;j<m;j++)insert(mul(p,new Set([1<<j])))}
      const inconsistent=basis[0]!==0n;
      const forced={};if(!inconsistent)for(let j=0;j<m;j++){let z=bits[index.get(1<<j)];for(let i=basis.length-1;i>=1;i--)if(basis[i]&&(z&bits[i]))z^=basis[i];if(z===0n||z===1n)forced[j]=Number(z)}
      if(inconsistent)assert(candidates.length===0,"false contradiction");
      for(const c of candidates)for(const [j,v] of Object.entries(forced))assert(((c>>>Number(j))&1)===v,"incorrect forced bit");
      let recovered=null;if(!inconsistent&&Object.keys(forced).length===m){recovered=Object.entries(forced).reduce((s,[j,v])=>s|(v<<Number(j)),0);assert(candidates.length<=1,"uniqueness mismatch");assert(candidates.includes(recovered),"forced root not valid")}
      return {degree:D,monomials:mons.length,rows,rank:dim,row_xors:xor,inconsistent,forced_bits:Object.keys(forced).length,recovered};
    }
    return {n,r,m,seed,planted,witness:x0,A,B,rank_evaluations:evals,minor_checks:checks,minor_count:polys.length,candidates,linearizations:[eliminate(k),eliminate(k+1)],ideal_known_M_grover:candidates.length?Math.max(0,Math.round(Math.PI/(4*Math.asin(Math.sqrt(candidates.length/(1<<m))))-.5)):null};
  }
  const math=[];for(const [i,[n,r,m]] of [[4,1,10],[4,2,10],[5,2,12]].entries())for(let s=0;s<4;s++)math.push(instance(n,r,m,0x6a090100+i*100+s,Boolean(s&1)));
  function gf(a,b){let z=0;for(let j=0;j<4;j++){if(b&1)z^=a;b>>>=1;a=((a<<1)^((a&8)?19:0))&15}return z}
  const inv=Array.from({length:16},(_,a)=>a===0?0:Array.from({length:16},(_,b)=>b).find(b=>gf(a,b)===1));
  const ddt=Array.from({length:16},(_,a)=>{const row=Array(16).fill(0);for(let x=0;x<16;x++)row[inv[x]^inv[x^a]]++;return row});
  const walsh=Array.from({length:16},(_,a)=>Array.from({length:16},(_,b)=>Array.from({length:16},(_,x)=>1-2*(parity(a&x)^parity(b&inv[x]))).reduce((s,v)=>s+v,0)));
  const maxD=Math.max(...ddt.slice(1).flat()),maxW=Math.max(...walsh.slice(1).flat().map(Math.abs));
  assert(maxD===4&&maxW===8,"local nonlinear bounds");
  for(let a=0;a<16;a++){assert(ddt[a].reduce((s,x)=>s+x,0)===16&&ddt.reduce((s,row)=>s+row[a],0)===16,"DDT stochastic");assert(walsh[a].reduce((s,x)=>s+x*x,0)===256&&walsh.reduce((s,row)=>s+row[a]*row[a],0)===256,"Walsh stochastic")}
  const N=65536,M=[[inv[2],inv[3]],[inv[3],inv[2]]],maps=[],masks=[],branch=[];
  const weight=x=>Number((x&15)!==0)+Number((x&240)!==0)+Number((x&3840)!==0)+Number((x&61440)!==0);
  for(let layer=0;layer<2;layer++){
    const map=new Uint16Array(N),back=new Uint16Array(N),mask=new Uint16Array(N);
    for(let x=0;x<N;x++){let y=0;for(const g of layer===0?[[0,2],[1,3]]:[[0,1],[2,3]])for(let i=0;i<2;i++){let v=0;for(let j=0;j<2;j++)v^=gf(M[i][j],(x>>>(4*g[j]))&15);y|=v<<(4*g[i])}map[x]=y;back[y]=x}
    for(let x=0;x<N;x++)assert(back[map[x]]===x,"linear inverse");
    let db=8,lb=8;for(let x=0;x<N;x++){let y=0;for(let j=0;j<16;j++)y|=parity(x&back[1<<j])<<j;mask[x]=y;if(x){db=Math.min(db,weight(x)+weight(map[x]));lb=Math.min(lb,weight(x)+weight(y))}}
    assert(db===3&&lb===3,"MDS branch");maps.push(map);masks.push(mask);branch.push({layer,difference:db,mask:lb});
  }
  const hull=[];
  for(const kind of ["differential_exact_integer","linear_squared_numerical"]){
    const isD=kind.startsWith("diff"),rows=(isD?ddt:walsh).map(r=>r.map((v,y)=>[y,isD?v/2:v*v/256]).filter(z=>z[1]!==0));
    for(const a of [1,0x1234]){
      let p=new Float64Array(N);p[a]=1;const stages=[];
      for(let r=0;r<4;r++){
        for(let b=0;b<4;b++){
          const q=new Float64Array(N),s=4*b,clear=~(15<<s);
          for(let x=0;x<N;x++)if(p[x]!==0)for(const [y,w] of rows[(x>>>s)&15])q[(x&clear)|(y<<s)]+=p[x]*w;
          p=q;
        }
        const q=new Float64Array(N),map=(isD?maps:masks)[r%2];for(let x=0;x<N;x++)q[map[x]]=p[x];p=q;
        let total=0,max=0,argmax=0,support=0;for(let x=0;x<N;x++){total+=p[x];if(p[x]>0)support++;if(p[x]>max){max=p[x];argmax=x}if(isD)assert(Number.isSafeInteger(p[x]),"nonexact integer")}
        const denom=isD?8**(4*(r+1)):1;
        assert(isD?total===denom:Math.abs(total-1)<1e-10,"mass conservation");
        assert(p[0]===0,"zero reached");
        if(r===3)assert(max/denom<=1/16,"4-round hull bound");
        stages.push({round:r+1,nonzero_bins:support,total_weight:total,denominator:denom,max_weight:max,max_probability:max/denom,argmax});
      }
      hull.push({kind,input:a,stages});
    }
  }
  function choose(n,k){if(k<0||k>n)return 0;k=Math.min(k,n-k);let p=1;for(let i=1;i<=k;i++)p=p*(n-k+i)/i;return p}
  function occupancy(t,k,q){let p=Array(t+1).fill(0);p[0]=1;const denom=choose(t,k);for(let z=0;z<q;z++){const out=Array(t+1).fill(0);for(let m=0;m<=t;m++)if(p[m])for(let j=0;j<=Math.min(k,t-m);j++)out[m+j]+=p[m]*choose(m,k-j)*choose(t-m,j)/denom;p=out}assert(Math.abs(p.reduce((s,v)=>s+v,0)-1)<1e-10,"occupancy mass");return p.reduce((s,v,m)=>s+v*choose(m,k)/denom,0)}
  const sigTiny=[];for(const q of [1,2,3]){const subs=comb(6,2).map(x=>x.reduce((s,i)=>s|(1<<i),0));let hits=0,all=0;function recurse(j,union){if(j===q){for(const s of subs){all++;if((s&union)===s)hits++}return}for(const s of subs)recurse(j+1,union|s)}recurse(0,0);const p=occupancy(6,2,q);assert(Math.abs(hits/all-p)<1e-12,"signature occupancy mismatch");sigTiny.push({q,hits,all,p})}
  const sig=[1,2,4,8,16,32].map(q=>{const p=occupancy(256,16,q);return {q,p,negative_log2:-Math.log2(p)}});
  const summary={instances:math.length,rank_evaluations:math.reduce((s,x)=>s+x.rank_evaluations,0),minor_checks:math.reduce((s,x)=>s+x.minor_checks,0),xl_unique:math.filter(x=>x.linearizations[1].recovered!==null).length,xl_contradictions:math.filter(x=>x.linearizations[1].inconsistent).length,xl_unresolved:math.filter(x=>!x.linearizations[1].inconsistent&&x.linearizations[1].recovered===null).length,toy_hulls:hull.length,signature_exact_assignments:sigTiny.reduce((s,x)=>s+x.all,0)};
  return {summary,math,toy_hash:{state_bits:16,field:"GF(16), x^4+x+1",ddt_max:maxD,walsh_abs_max:maxW,branch,hull},sig:{tiny:sigTiny,model_t256_k16:sig}};
}
console.log(JSON.stringify(research(),null,2));
