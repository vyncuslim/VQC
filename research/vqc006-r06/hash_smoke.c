/* Local ASan/UBSan smoke test; NOT a proof of memory safety. */
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
int vqc_init(void);
int vqc_perm(uint8_t *,unsigned);
int vqc_hash(const uint8_t *,size_t,uint8_t *,size_t);
int main(void) {
    uint8_t x[4096],out[64],state[128];
    if(!vqc_init())return 1;
    for(size_t i=0;i<sizeof x;i++)x[i]=(uint8_t)i;
    const size_t lengths[]={0,1,22,23,24,63,64,65,86,87,88,255,256,257,4095,4096};
    unsigned count=0;
    for(size_t i=0;i<sizeof lengths/sizeof lengths[0];i++)for(size_t n=1;n<=64;n++){
        if(!vqc_hash(x,lengths[i],out,n))return 2;
        count++;
    }
    for(unsigned r=1;r<=8;r++){memcpy(state,x,128);if(!vqc_perm(state,r))return 3;count++;}
    if(vqc_perm(state,0)||vqc_perm(NULL,8)||vqc_hash(NULL,1,out,32)||vqc_hash(x,1,out,0)||vqc_hash(x,1,out,65))return 4;
    printf("%u valid calls, 5 invalid calls rejected\n",count);return 0;
}
