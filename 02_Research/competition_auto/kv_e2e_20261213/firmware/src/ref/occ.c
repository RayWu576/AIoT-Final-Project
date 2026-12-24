#include "occ.h"
#include "model/fine_model.h"

int occ_push(occ_state *s,const uint32_t u[4]){
    if(!s || !u) return -1;
    unsigned mask=0;
    for(unsigned j=0;j<4;j++){
        if(u[j]>100000000u) return -1;
        if(u[j]>=50000000u) mask|=1u<<(j/2);
    }
    s->bits=(uint8_t)(((s->bits<<2)|mask)&63u);
    return (int)mask;
}
unsigned occ_window(const occ_state *s){
    unsigned b=s->bits;
    return (b | (b>>2) | (b>>4)) & 3u;
}
unsigned occ_choose(occ_mode mode,const occ_state *s,const unsigned x[8]){
    if(!s || mode<OCC_S || mode>OCC_O12) return 0;
    if(mode!=OCC_S){
        unsigned m=(mode==OCC_H || mode==OCC_H12) ? occ_window(s):(s->bits&3u);
        if(m==1u) return 16;
        if(m==2u) return 8;
        if(m==3u || mode==OCC_H12 || mode==OCC_O12) return 12;
    }
    if(!x) return 0;
    for(unsigned j=2;j<8;j++) if(x[j]>30u) return 0;
    /* Caps match the largest theoretical observed queue in the study. */
    if(x[0]>600u || x[1]>600u) return 0;
    int a=(int)fine_model_select(x);
    if(mode==OCC_O) return (unsigned)a;
    unsigned swapped[8];
    for(unsigned j=0;j<8;j++) swapped[j]=x[j^1u];
    int b=(int)fine_model_select(swapped);
    /* C99 signed division truncates toward zero. Half-second ties go to 12. */
    return (unsigned)(12+(a-b)/2);
}
