/* Test the actual client against a functional MMIO mock. No time measurements. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#ifdef IMAGE_CHECK
int client_main(void);
#else
#define TEST_HOST
#define main client_main
#include "client.c"
#undef main
#endif
#ifndef LIMIT
#define LIMIT 7296
#endif
enum { AWAIT, CONFIG, BEGIN, SAMPLE, RESPONSE, ACK };
typedef struct {uint32_t x[3],meta,table;} record;
static record cases[7296];
static uint32_t n,trial=1,step,retries,mode,processed[3],resamples,changes,table;
static record *r;
static void fail(int line) {
    fprintf(stderr,"mock mismatch line=%d trial=%u step=%u method=%u\n",line,trial,step,mode);
    exit(2);
}
#define REQUIRE(q) do{if(!(q))fail(__LINE__);}while(0)
uint32_t load(uint32_t reg) {
    switch(reg) {
    case 0:
        REQUIRE(step==AWAIT);
        if(trial>n*3)return 1u<<31;
        if(retries++<1)return 1u<<30;
        mode=((trial-1)%3+(trial-1)/3)%3;
        r=&cases[(trial-1)/3];
        retries=0;step=CONFIG;return (1u<<29)|mode;
    case 4: case 8: case 12:
        REQUIRE(step==CONFIG);
        return r->x[reg/4-1];
    case 16:REQUIRE(step==CONFIG);return trial;
    case 28:
        REQUIRE(step==SAMPLE);
        if(retries++<2)return ((trial-1)<<16)|15;
        retries=0;step=RESPONSE;
        if(mode==2){
            unsigned b=r->meta&3,m=(r->meta>>2)&3;
            unsigned id=m?(unsigned[]){0,2,1,0}[m]:(table>>(4*b))&15;
            REQUIRE(id==((r->meta>>4)&15));step=ACK;
        }
        return (trial<<16)|(r->meta&15);
    case 36:
        REQUIRE(step==ACK);
        if(retries++<3)return trial-1;
        return trial;
    default:fail(__LINE__);return 0;
    }
}
void store(uint32_t reg,uint32_t data) {
    REQUIRE((data>>16)==trial);
    switch(reg){
    case 20:REQUIRE(step==CONFIG && (data&65535)==1);
            step=mode?BEGIN:SAMPLE;break;
    case 24:REQUIRE(step==BEGIN&&mode!=0);
            if(mode==2){
                table=data&65535; REQUIRE(table==r->table);
            }else{
                REQUIRE(!(data&65535));
                resamples+=(r->meta>>8)&1;
                changes+=(r->meta>>9)&1;
            }
            step=SAMPLE;break;
    case 32:REQUIRE(step==RESPONSE&&mode!=2);
            REQUIRE((data&65535)==((r->meta>>4)&15));step=ACK;break;
    case 40:REQUIRE(step==ACK&&retries==4&&(data&65535)==2);
            processed[mode]++;retries=0;step=AWAIT;trial++;break;
    default:fail(__LINE__);
    }
}
int main(void) {
    for(n=0;n<LIMIT;n++){
        record *c=&cases[n];
        REQUIRE(scanf("%u%u%u%u%u",&c->x[0],&c->x[1],&c->x[2],&c->meta,&c->table)==5);
    }
    REQUIRE(!client_main());
    REQUIRE(trial==3*n+1); if(n>=256)REQUIRE(resamples==28&&changes==11);
    REQUIRE(processed[0]==n&&processed[1]==n&&processed[2]==n);
#ifdef IMAGE_CHECK
    printf("MB_SUBSET_MOCK_PASS direct=%u validate=%u four=%u changed_inputs=%u changed_plans=%u\n",
#else
    printf("HOST_MMIO_MOCK_PASS direct=%u validate=%u four=%u changed_inputs=%u changed_plans=%u\n",
#endif
        processed[0],processed[1],processed[2],resamples,changes);
    return 0;
}

