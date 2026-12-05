/* R06 independent C11 interoperability reference for R01 VQC006-HASH.
 * Research only. Lookup tables are NOT constant time. No security certification.
 */
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <limits.h>
#include <openssl/evp.h>

static uint8_t mul(uint8_t a, uint8_t b) {
    uint8_t c=0;
    for(unsigned i=0;i<8;i++) {
        if(b&1) c ^= a;
        a=(uint8_t)((a<<1)^((a&128)?0x1b:0)); b>>=1;
    }
    return c;
}
static uint8_t inverse(uint8_t a) {
    if(!a) return 0;
    uint8_t v=1; unsigned e=254;
    while(e) { if(e&1) v=mul(v,a); a=mul(a,a);e>>=1; }
    return v;
}
struct ctx {uint8_t s[256], matrix[2][16][16][256], rc[8][128];};
static struct ctx tab;
/* Explicit initialization by caller; single-threaded test reference. */
int vqc_init(void) {
    for(unsigned a=0;a<256;a++) { uint8_t v=inverse((uint8_t)a);tab.s[a]=(uint8_t)((v<<3)|(v>>5))^0xa7; }
    for(unsigned k=0;k<2;k++) {
        unsigned n=k?16:8;
        for(unsigned i=0;i<n;i++) for(unsigned j=0;j<n;j++) {
            uint8_t v=inverse((uint8_t)(i^(n+j)));
            for(unsigned x=0;x<256;x++) tab.matrix[k][i][j][x]=mul(v,(uint8_t)x);
        }
    }
    for(unsigned r=0;r<8;r++) {
        char name[64];int len=snprintf(name,sizeof name,"VQC006/experimental/8/16/%u",r);
        EVP_MD_CTX *ctx=EVP_MD_CTX_new();if(!ctx) return 0;
        int ok=len>0&&(size_t)len<sizeof name&&EVP_DigestInit_ex(ctx,EVP_shake256(),NULL)==1&&EVP_DigestUpdate(ctx,name,(size_t)len)==1&&EVP_DigestFinalXOF(ctx,tab.rc[r],128)==1;
        EVP_MD_CTX_free(ctx);if(!ok)return 0;
    }
    return 1;
}
int vqc_perm(uint8_t *state,unsigned rounds) {
    if(!state||rounds<1||rounds>8)return 0;
    uint8_t tmp[128];
    for(unsigned r=0;r<rounds;r++) {
        for(unsigned i=0;i<128;i++) state[i]=tab.s[state[i]^tab.rc[r][i]];
        if(r&1) {
            for(unsigned g=0;g<8;g++) for(unsigned i=0;i<16;i++) {
                uint8_t v=0;for(unsigned j=0;j<16;j++)v^=tab.matrix[1][i][j][state[g*16+j]];tmp[g*16+i]=v;
            }
        } else {
            for(unsigned g=0;g<16;g++) for(unsigned i=0;i<8;i++) {
                uint8_t v=0;for(unsigned j=0;j<8;j++)v^=tab.matrix[0][i][j][state[j*16+g]];tmp[i*16+g]=v;
            }
        }
        memcpy(state,tmp,128);
    }
    return 1;
}
struct sponge {uint8_t state[128];size_t pos;};
static void absorb(struct sponge *s,const uint8_t *p,size_t n) {
    while(n--) { s->state[s->pos++]^=*p++;if(s->pos==64){vqc_perm(s->state,8);s->pos=0;} }
}
static void frame(struct sponge *s,const uint8_t *p,uint32_t n) {
    uint8_t hdr[4]={(uint8_t)(n>>24),(uint8_t)(n>>16),(uint8_t)(n>>8),(uint8_t)n};
    absorb(s,hdr,4);absorb(s,p,n);
}
int vqc_hash(const uint8_t *data,size_t len,uint8_t *out,size_t outlen) {
    if((!data&&len)||!out||outlen<1||outlen>64||len>UINT32_MAX)return 0;
    static const uint8_t domain[]="VQC006-HASH-experimental-v1";
    struct sponge s={{0},0};uint8_t o[2]={0,(uint8_t)outlen};
    frame(&s,domain,(uint32_t)(sizeof domain-1));frame(&s,o,2);frame(&s,data,(uint32_t)len);
    s.state[s.pos]^=1;s.state[63]^=128;vqc_perm(s.state,8);memcpy(out,s.state,outlen);return 1;
}
