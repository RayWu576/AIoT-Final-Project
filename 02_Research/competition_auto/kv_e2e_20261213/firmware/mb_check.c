/* Functional model of just the integer instructions in this client image.
 * Used with mock.c. Instruction counts are neither timing nor hardware data.
 * No device access, boot, interrupts, virtual memory, or caches. */
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
uint32_t load(uint32_t byte);
void store(uint32_t byte,uint32_t data);
static uint32_t mem[32768],regs[32],pc,npc,ext,hasext,carry;
static uint64_t instructions,begin,partial,entire;
static uint32_t sp_min=0x20000;
static void fault(const char *why){
    fprintf(stderr,"MB functional check %s at %08x, instruction %llu\n",why,pc,(unsigned long long)instructions);
    exit(3);
}
static inline uint32_t accessmem(uint32_t a,uint32_t n,uint32_t wr,uint32_t value) {
    if(a&(n-1))fault("unaligned");
    if(a>=0x40000000u && a<=0x4000002cu && n==4){
        uint32_t addr=a-0x40000000u;
        if(wr){
            if(addr==20)begin=instructions;
            if(addr==24 || addr==32){
                if(addr==24 && partial<instructions-begin)partial=instructions-begin;
                if(entire<instructions-begin)entire=instructions-begin;
            }
            store(addr,value);return 0;
        }
        return load(addr);
    }
    if(a>=sizeof(mem))fault("address outside BRAM");
    uint32_t shift=(a&3)*8, mask=(n==1)?255:(n==2)?65535:0xffffffffu;
    if(wr){
        if(a<0x1c000 && !(a>=0xae68 && a<0xae6c))fault("unexpected global write");
        mem[a/4]=(mem[a/4]&~(mask<<shift))|((value&mask)<<shift);
        return 0;
    }
    return (mem[a/4]>>shift)&mask;
}
int client_main(void){
    FILE *f=fopen("firmware.mem","r");if(!f)fault("missing firmware.mem");
    for(unsigned i=0;i<32768;i++)if(fscanf(f,"%x",&mem[i])!=1)fault("bad image");
    fclose(f);
    npc=4;
    for(;;){
        if(pc==0x18)break;
        if((pc&3) || pc>=sizeof(mem))fault("bad PC");
        if(++instructions>500000000000ull)fault("timeout");
        if(regs[1] && regs[1]<sp_min)sp_min=regs[1];
        uint32_t w=mem[pc>>2],op=w>>26,d=(w>>21)&31,ra=(w>>16)&31,rb=(w>>11)&31;
        uint32_t a=regs[ra],b=regs[rb],old=regs[d];
        uint32_t i=hasext?(ext|(w&65535)):(uint32_t)(int32_t)(int16_t)w;
        uint32_t next=npc,after=npc+4,cond=0,dest=0,delay=0;
        uint64_t z;
        hasext=0;
        switch(op){
        case 0:case 2:case 8:case 10:
            z=(uint64_t)a+((op&8)?i:b)+((op&2)?carry:0);regs[d]=(uint32_t)z;carry=z>>32;break;
        case 1:case 3:
            z=(uint64_t)b+(~a)+((op==3)?carry:1);regs[d]=(uint32_t)z;carry=z>>32;break;
        case 4:regs[d]=a+b;break;
        case 5:
            regs[d]=b-a;
            if(w&1){
                uint32_t neg=(w&2)?(b<a):((int32_t)b<(int32_t)a);
                regs[d]=(regs[d]&0x7fffffffu)|(neg<<31);
            }
            break;
        case 12:regs[d]=a+i;break;
        case 16:regs[d]=a*b;break;
        case 17:regs[d]=(w&1024)?a<<(b&31):a>>(b&31);break;
        case 24:regs[d]=a*i;break;
        case 25:
            if(w&16384)regs[d]=(a>>(w&31))&((1u<<((w>>6)&31))-1);
            else regs[d]=(w&1024)?a<<(w&31):a>>(w&31);
            break;
        case 32:regs[d]=a|b;break;
        case 33:regs[d]=a&b;break;
        case 34:regs[d]=a^b;break;
        case 36:carry=a&1;regs[d]=(w&64)?a>>1:(uint32_t)((int32_t)a>>1);break;
        case 38:cond=1;dest=b;delay=1;break;
        case 40:regs[d]=a|i;break;
        case 41:regs[d]=a&i;break;
        case 42:regs[d]=a^i;break;
        case 44:ext=w<<16;hasext=1;break;
        case 45:cond=1;dest=a+i;delay=1;break;
        case 46:cond=1;dest=((ra&8)?0:pc)+i;delay=ra&16;
            if(ra&4)regs[d]=pc;
            break;
        case 47:
            dest=pc+i;delay=d&16;
            switch(d&15){
            case 0:cond=a==0;break;
            case 1:cond=a!=0;break;
            case 2:cond=(int32_t)a<0;break;
            case 3:cond=(int32_t)a<=0;break;
            case 4:cond=(int32_t)a>0;break;
            case 5:cond=(int32_t)a>=0;break;
            default:fault("unsupported condition");
            }
            break;
        case 50:regs[d]=accessmem(a+b,4,0,0);break;
        case 54:accessmem(a+b,4,1,old);break;
        case 56:case 57:case 58:regs[d]=accessmem(a+i,1u<<(op-56),0,0);break;
        case 60:case 62:accessmem(a+i,1u<<(op-60),1,old);break;
        default:fault("unsupported opcode");
        }
        if(cond){
            if(delay)after=dest;
            else{next=dest;after=dest+4;}
        }
        regs[0]=0;pc=next;npc=after;
    }
    printf("MB_SUBSET_FUNCTIONAL_ONLY instructions=%llu max_to_pre=%llu max_to_response_or_prep=%llu stack_bytes=%u\n",
        (unsigned long long)instructions,(unsigned long long)partial,(unsigned long long)entire,0x20000u-sp_min);
    return regs[3]!=0;
}

