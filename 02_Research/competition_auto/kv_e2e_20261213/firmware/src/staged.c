/* Trace microbenchmark for one intersection, causal prefix only, no MMIO.
 * v[0..14] = epoch, first, prior2, x[8], covered_us[4] at this snapshot.
 * v[15]=number of entries precomputed; v[16]=0 (prefix) or 1 (29 s).
 * Output v[0..2] = word, number of scoring calls, certificate.
 * On the second call we derive the offset from the UPDATED observed
 * counts. No final sample is ever passed to this ARM function. */
#include "occ.h"
#include "fine_model.h"
#include <stdint.h>
void boot(void) { fine_model_enable_fpu(); }
static const uint8_t ids[9]={2,8,4,6,0,5,3,7,1};
struct saved {
    unsigned epoch, mode, first, prior, x[8], cert, us[4];
    uint8_t plan[16];
};
static struct saved cache;
static unsigned score(const unsigned *x, unsigned first, unsigned n,unsigned e) {
    unsigned v[8]={x[0]+n,x[1]+e,x[2]+n,x[3]+e,x[4],x[5],x[6],x[7]};
    if (first) {v[4]=v[6]=v[2];v[5]=v[7]=v[3];}
    const occ_state state={0};
    unsigned g=occ_choose(OCC_S,&state,v);
    return (g<8 || g>16)?255u:ids[g-8u];
}
static unsigned use(unsigned k,unsigned i,unsigned j) {
    if(k==1) return i==1 && j==1;
    if(k==3) return i==1;
    if(k==5) return i==1 || j==1;
    return 1;
}
unsigned entry(unsigned *v) {
    unsigned epoch=v[0],first=v[1],prior=v[2],k=v[15],end=v[16],cert=prior;
    unsigned d=(k==16)?3u:2u, len=end?1u:d;
    const unsigned *x=v+3;
    unsigned mode=cache.mode;
    cache.mode=0;  /* consume once, even on a malformed attempt */
    if(epoch>65535 || first>1 || prior>3 || (first && prior) || end>1 ||
        (k!=1&&k!=3&&k!=5&&k!=9&&k!=16))return 9;
    if(x[0]>600-len||x[1]>600-len||x[2]>30-len||x[3]>30-len)return 9;
    for(unsigned i=4;i<8;i++) if(x[i]>30)return 9;
    for(unsigned j=0;j<4;j++){
        if(v[j+11]>(30-len)*1000000u)return 9;
        if(v[j+11]>=15000000u) cert |= j<2 ? 2u:1u;
    }
    unsigned evaluations=0,word=0;
    if(!end){
        cache.epoch=epoch;cache.first=first;cache.prior=prior;cache.cert=cert;
        for(unsigned i=0;i<8;i++)cache.x[i]=x[i];
        for(unsigned j=0;j<4;j++)cache.us[j]=v[j+11];
        if(!cert)for(unsigned i=0;i<=d;i++)for(unsigned j=0;j<=d;j++){
            if(!use(k,i,j))continue;
            unsigned id=score(x,first,i,j);
            if(id>8)return 9;
            cache.plan[4*i+j]=(uint8_t)id;
            evaluations++;
        }
        cache.mode=k;
    } else {


        if(mode!=k||cache.epoch!=epoch||cache.first!=first||cache.prior!=prior||
            (cache.cert&cert)!=cache.cert)return 9;
        for(unsigned j=0;j<4;j++)if(v[j+11]<cache.us[j])return 9;
        unsigned a=x[2]-cache.x[2],b=x[3]-cache.x[3];
        if(a>=d||b>=d||x[0]!=cache.x[0]+a||x[1]!=cache.x[1]+b)return 9;
        for(unsigned i=4;i<8;i++)
            if(x[i]!=(first?x[2+(i&1)]:cache.x[i]))return 9;
        if(!cert){
            word=epoch<<16;
            for(unsigned j=0;j<4;j++){
                unsigned n=j>>1,e=j&1, id;
                if(use(k,a+n,b+e)) id=cache.plan[4*(a+n)+(b+e)];
                else {id=score(x,first,n,e);evaluations++;}
                if(id>8)return 9;
                word|=id<<(4*j);
            }
        }
    }
    v[0]=word;v[1]=evaluations;v[2]=cert;
    return cert?0:1;
}


