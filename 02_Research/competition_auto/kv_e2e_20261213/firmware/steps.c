/* Late observations are binary per axis; the code/mask order is NS, EW.
   Only 8 base features from second 29 are passed to preparation. */
#include "occ.h"
unsigned single(const unsigned v[10],unsigned code,unsigned mask){
    occ_state st={.bits=(uint8_t)((mask>>1)|((mask&1)<<1))};
    unsigned x[8];
    for(unsigned j=0;j<4;j++) x[j]=v[j]+((code>>(1-j%2))&1);
    for(unsigned j=4;j<8;j++) x[j]=v[8]?x[2+j%2]:v[j];
    return occ_choose(OCC_H,&st,x);
}
unsigned repair(const unsigned v[10],unsigned init,unsigned oldcode,unsigned oldmask,unsigned code,unsigned mask){
    if(oldcode==code && oldmask==mask)return init;
    return single(v,code,mask);
}
