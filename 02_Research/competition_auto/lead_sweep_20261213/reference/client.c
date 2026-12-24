/* MicroBlaze traffic benchmark. The controller publishes only the prefix
 * before BEGIN and a tagged final sample after release. The software has
 * no address for reference outcomes. See the accompanying register map. */
#include <stdint.h>
unsigned single(const unsigned *,unsigned,unsigned);
unsigned repair(const unsigned *,unsigned,unsigned,unsigned,unsigned,unsigned);
unsigned prepare(const unsigned *);

#ifndef TEST_HOST
static inline uint32_t load(uint32_t byte) {
    return *(volatile uint32_t *)(uintptr_t)(0x40000000U + byte);
}
static inline void store(uint32_t byte,uint32_t x) {
    *(volatile uint32_t *)(uintptr_t)(0x40000000U + byte)=x;
}
#else
uint32_t load(uint32_t byte);
void store(uint32_t byte,uint32_t x);
#endif

int main(void) {
    static const uint8_t ids[9]={2,8,4,6,0,5,3,7,1};
    for (;;) {
        unsigned status=load(0);
        if(status & (1U<<31))return 0;
        if((status & 0x60000000U)!=0x20000000U)continue;
        unsigned method=status&3U;
        unsigned a=load(4),b=load(8),c=load(12),trial=load(16)&0xffff;
        if(!trial || method>2)break;
        unsigned v[10]={a&0xffff,a>>16,b&255,(b>>8)&255,(b>>16)&255,b>>24,
            c&255,(c>>8)&255,(c>>16)&1,(c>>17)&3};
        unsigned oldcode=(c>>19)&3,oldmask=(c>>21)&3;
        unsigned tag=trial<<16;
        unsigned cached=0;
        store(20,tag|1);
        if(method==1){
            cached=single(v,oldcode,oldmask);
            if(cached<8 || cached>16)break;
            store(24,tag);
        }else if(method==2){
            unsigned table=prepare(v);
            if((table>>16)!=(v[9]?0U:4U))break;
            store(24,tag|(table&0xffffU));
        }
        unsigned sample;
        do { sample=load(28); } while((sample>>16)!=trial);
        if(method!=2){
            unsigned code=sample&3,mask=(sample>>2)&3;
            unsigned g=method==0?single(v,code,mask):repair(v,cached,oldcode,oldmask,code,mask);
            if(g<8 || g>16)break;
            store(32,tag|ids[g-8]);
        }
        while((load(36)&0xffff)!=trial){}
        store(40,tag|2);
    }
    store(44,1);
    return 1;
}
