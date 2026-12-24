#include "fine_model.h"
#include <stdint.h>

struct fine_node {
    uint16_t left, right;
    uint8_t feature, threshold, prediction;
};
#include "fine_parameters.h"

void fine_model_enable_fpu(void) {
#if defined(__arm__)
    unsigned control;
    __asm__ volatile ("mrc p15, 0, %0, c1, c0, 2" : "=r"(control));
    control |= 15u << 20;
    __asm__ volatile ("mcr p15, 0, %0, c1, c0, 2\n\tisb" :: "r"(control) : "memory");
    control = 1u << 30;
    __asm__ volatile ("vmsr fpexc, %0\n\tisb" :: "r"(control) : "memory");
#endif
}

/* Original fallback rule for queue counts outside the CART training domain.
 * Multiplication by 30 makes each per-second arrival rate exact. */
static unsigned extrapolate_generic(const unsigned f[8]) {
    uint64_t best_cost = UINT64_MAX;
    unsigned best = 0;
    for (unsigned action = 0; action < 9; ++action) {
        unsigned g = greens[action];
        uint64_t ns = (uint64_t)f[0] * 30, ew = (uint64_t)f[1] * 30, area = 0;
        for (unsigned t = 0; t < 30; ++t) {
            ns += f[2];
            ew += f[3];
            if (t < g) ns = ns > 30 ? ns - 30 : 0;
            else if (t >= g + 3 && t < 27) ew = ew > 30 ? ew - 30 : 0;
            area += ns + ew;
        }
        if (area < best_cost) {
            best = action;
            best_cost = area;
        }
    }
    return best;
}

/* Replace repeated per-second additions by exact integer segment sums.
 * Steps are counted after the arrival and any service. No integer divide. */
static unsigned tri(unsigned n) { return (n*(n+1)) >> 1; }

static unsigned red(unsigned *q, unsigned a, unsigned n) {
    unsigned area = n*(*q) + a*tri(n);
    *q += n*a;
    return area;
}
static unsigned green(unsigned *q, unsigned a, unsigned n) {
    unsigned s=30-a, count=n;
    if (*q < n*s) {
        /* Here s>0 and floor(q/s) < n <= 16. */
        count=0;
        if (8*s<=*q) count=8;
        if ((count+4)*s<=*q) count+=4;
        if ((count+2)*s<=*q) count+=2;
        if ((count+1)*s<=*q) count+=1;
    }
    unsigned area=count*(*q)-s*tri(count);
    *q = count==n ? *q-n*s : 0;
    return area;
}
static unsigned axis_ns(unsigned q, unsigned a, unsigned g) {
    q*=30;
    unsigned area=green(&q,a,g);
    return area+red(&q,a,30-g);
}
static unsigned axis_ew(unsigned q, unsigned a, unsigned g) {
    q*=30;
    unsigned area=red(&q,a,g+3);
    area+=green(&q,a,24-g);
    return area+red(&q,a,3);
}
static unsigned extrapolate(const unsigned f[8]) {
    /* Keep the generic model API valid above occ_choose's input cap. */
    if (f[0]>600 || f[1]>600) return extrapolate_generic(f);
    unsigned best_cost=UINT32_MAX, best=0;
    for (unsigned action=0;action<9;action++) {
        unsigned g=greens[action];
        unsigned area=axis_ns(f[0],f[2],g)+axis_ew(f[1],f[3],g);
        if(area<best_cost) { best=action; best_cost=area; }
    }
    return best;
}

static unsigned tree_action(const unsigned f[8]) {
    if (f[0] > 120 || f[1] > 120) return extrapolate(f);
    unsigned n = 0;
    while (nodes[n].feature != 255) {
        const struct fine_node *node = &nodes[n];
        n = f[node->feature] <= node->threshold ? node->left : node->right;
    }
    return nodes[n].prediction;
}

/* Tiled output rows. Add nonzero input products in the original order. */
static void layer32(const double *x,const double *w,const double *b,double *y) {
    for(unsigned k=0;k<32;k+=8) {
        double t0=0.0, t1=0.0, t2=0.0, t3=0.0, t4=0.0, t5=0.0, t6=0.0, t7=0.0;
        for(unsigned i=0;i<8;i++) {
            double v=x[i];
            if(v==0.0) continue;
            const double *p=w+i*32+k;
            t0 += v*p[0];
            t1 += v*p[1];
            t2 += v*p[2];
            t3 += v*p[3];
            t4 += v*p[4];
            t5 += v*p[5];
            t6 += v*p[6];
            t7 += v*p[7];
        }
        t0 += b[k+0]; y[k+0]=t0<0.0 ? 0.0 : t0;
        t1 += b[k+1]; y[k+1]=t1<0.0 ? 0.0 : t1;
        t2 += b[k+2]; y[k+2]=t2<0.0 ? 0.0 : t2;
        t3 += b[k+3]; y[k+3]=t3<0.0 ? 0.0 : t3;
        t4 += b[k+4]; y[k+4]=t4<0.0 ? 0.0 : t4;
        t5 += b[k+5]; y[k+5]=t5<0.0 ? 0.0 : t5;
        t6 += b[k+6]; y[k+6]=t6<0.0 ? 0.0 : t6;
        t7 += b[k+7]; y[k+7]=t7<0.0 ? 0.0 : t7;
    }
}

static void layer16(const double *x,const double *w,const double *b,double *y) {
    for(unsigned k=0;k<16;k+=8) {
        double t0=0.0, t1=0.0, t2=0.0, t3=0.0, t4=0.0, t5=0.0, t6=0.0, t7=0.0;
        for(unsigned i=0;i<32;i++) {
            double v=x[i];
            if(v==0.0) continue;
            const double *p=w+i*16+k;
            t0 += v*p[0];
            t1 += v*p[1];
            t2 += v*p[2];
            t3 += v*p[3];
            t4 += v*p[4];
            t5 += v*p[5];
            t6 += v*p[6];
            t7 += v*p[7];
        }
        t0 += b[k+0]; y[k+0]=t0<0.0 ? 0.0 : t0;
        t1 += b[k+1]; y[k+1]=t1<0.0 ? 0.0 : t1;
        t2 += b[k+2]; y[k+2]=t2<0.0 ? 0.0 : t2;
        t3 += b[k+3]; y[k+3]=t3<0.0 ? 0.0 : t3;
        t4 += b[k+4]; y[k+4]=t4<0.0 ? 0.0 : t4;
        t5 += b[k+5]; y[k+5]=t5<0.0 ? 0.0 : t5;
        t6 += b[k+6]; y[k+6]=t6<0.0 ? 0.0 : t6;
        t7 += b[k+7]; y[k+7]=t7<0.0 ? 0.0 : t7;
    }
}

/* Specialize the exact local mask. Each logit retains input order. */
static void head(const double *x,const double *w,const double *b,double *y,unsigned tree) {
    switch(tree) {
    case 0: {
        double t0=0.0, t3=0.0, t4=0.0, t5=0.0, t6=0.0;
        for(unsigned i=0;i<16;i++) {
            double v=x[i];
            if(v==0.0) continue;
            t0 += v*w[9*i+0];
            t3 += v*w[9*i+3];
            t4 += v*w[9*i+4];
            t5 += v*w[9*i+5];
            t6 += v*w[9*i+6];
        }
        y[0]=t0+b[0];
        y[3]=t3+b[3];
        y[4]=t4+b[4];
        y[5]=t5+b[5];
        y[6]=t6+b[6];
        break;
    }
    case 1: {
        double t1=0.0, t3=0.0, t7=0.0;
        for(unsigned i=0;i<16;i++) {
            double v=x[i];
            if(v==0.0) continue;
            t1 += v*w[9*i+1];
            t3 += v*w[9*i+3];
            t7 += v*w[9*i+7];
        }
        y[1]=t1+b[1];
        y[3]=t3+b[3];
        y[7]=t7+b[7];
        break;
    }
    case 2: {
        double t2=0.0, t4=0.0, t8=0.0;
        for(unsigned i=0;i<16;i++) {
            double v=x[i];
            if(v==0.0) continue;
            t2 += v*w[9*i+2];
            t4 += v*w[9*i+4];
            t8 += v*w[9*i+8];
        }
        y[2]=t2+b[2];
        y[4]=t4+b[4];
        y[8]=t8+b[8];
        break;
    }
    case 3: {
        double t0=0.0, t1=0.0, t3=0.0, t5=0.0, t7=0.0;
        for(unsigned i=0;i<16;i++) {
            double v=x[i];
            if(v==0.0) continue;
            t0 += v*w[9*i+0];
            t1 += v*w[9*i+1];
            t3 += v*w[9*i+3];
            t5 += v*w[9*i+5];
            t7 += v*w[9*i+7];
        }
        y[0]=t0+b[0];
        y[1]=t1+b[1];
        y[3]=t3+b[3];
        y[5]=t5+b[5];
        y[7]=t7+b[7];
        break;
    }
    case 4: {
        double t0=0.0, t2=0.0, t4=0.0, t6=0.0, t8=0.0;
        for(unsigned i=0;i<16;i++) {
            double v=x[i];
            if(v==0.0) continue;
            t0 += v*w[9*i+0];
            t2 += v*w[9*i+2];
            t4 += v*w[9*i+4];
            t6 += v*w[9*i+6];
            t8 += v*w[9*i+8];
        }
        y[0]=t0+b[0];
        y[2]=t2+b[2];
        y[4]=t4+b[4];
        y[6]=t6+b[6];
        y[8]=t8+b[8];
        break;
    }
    case 5: {
        double t0=0.0, t3=0.0, t5=0.0, t6=0.0, t7=0.0;
        for(unsigned i=0;i<16;i++) {
            double v=x[i];
            if(v==0.0) continue;
            t0 += v*w[9*i+0];
            t3 += v*w[9*i+3];
            t5 += v*w[9*i+5];
            t6 += v*w[9*i+6];
            t7 += v*w[9*i+7];
        }
        y[0]=t0+b[0];
        y[3]=t3+b[3];
        y[5]=t5+b[5];
        y[6]=t6+b[6];
        y[7]=t7+b[7];
        break;
    }
    case 6: {
        double t0=0.0, t4=0.0, t5=0.0, t6=0.0, t8=0.0;
        for(unsigned i=0;i<16;i++) {
            double v=x[i];
            if(v==0.0) continue;
            t0 += v*w[9*i+0];
            t4 += v*w[9*i+4];
            t5 += v*w[9*i+5];
            t6 += v*w[9*i+6];
            t8 += v*w[9*i+8];
        }
        y[0]=t0+b[0];
        y[4]=t4+b[4];
        y[5]=t5+b[5];
        y[6]=t6+b[6];
        y[8]=t8+b[8];
        break;
    }
    case 7: {
        double t1=0.0, t3=0.0, t5=0.0, t7=0.0;
        for(unsigned i=0;i<16;i++) {
            double v=x[i];
            if(v==0.0) continue;
            t1 += v*w[9*i+1];
            t3 += v*w[9*i+3];
            t5 += v*w[9*i+5];
            t7 += v*w[9*i+7];
        }
        y[1]=t1+b[1];
        y[3]=t3+b[3];
        y[5]=t5+b[5];
        y[7]=t7+b[7];
        break;
    }
    case 8: {
        double t2=0.0, t4=0.0, t6=0.0, t8=0.0;
        for(unsigned i=0;i<16;i++) {
            double v=x[i];
            if(v==0.0) continue;
            t2 += v*w[9*i+2];
            t4 += v*w[9*i+4];
            t6 += v*w[9*i+6];
            t8 += v*w[9*i+8];
        }
        y[2]=t2+b[2];
        y[4]=t4+b[4];
        y[6]=t6+b[6];
        y[8]=t8+b[8];
        break;
    }
    }
}

/* 1: persistent demand, 2: guarded CART (incl. out-of-domain F1),
   3: local ensemble evaluated. Logged only, never used in selection. */
unsigned fine_route;
#ifndef FINE_LOCAL_RADIUS2
#error W1x24x0 requires FINE_LOCAL_RADIUS2
#endif
unsigned fine_model_select(const unsigned f[8]) {
    fine_route = 0;
    if (!f) return 12;
    for (unsigned i = 2; i < 8; ++i) if (f[i] > 30) return 12;
    int b0=(int)f[2]-(int)f[3], b1=(int)f[4]-(int)f[5], b2=(int)f[6]-(int)f[7];
    int sum=b0+b1+b2;
    if (b0*b1>0 && b0*b2>0 && (sum>=24 || sum<=-24)) {
        fine_route=1;
        return greens[extrapolate(f)];
    }
    fine_route=2;
    unsigned tree = tree_action(f);
    int d0 = (int)f[2] - (int)f[3], d1 = (int)f[4] - (int)f[5];
    if (f[0] >= 10 || f[1] >= 10 || (d0*d1 > 0 &&
        (f[2]+f[4]+f[6] >= 39 || f[3]+f[5]+f[7] >= 39))) return greens[tree];
    fine_route=3;
    double x[8], a[32], b[16], q[3][9], total[9];
    for (unsigned i = 0; i < 8; ++i) x[i] = (double)f[i] / (i < 2 ? 16.0 : 15.0);
    for (unsigned n = 0; n < 3; ++n) {
        layer32(x,params0[n],params1[n],a);
        layer16(a,params2[n],params3[n],b);
        head(b,params4[n],params5[n],q[n],tree);
    }
    unsigned best = 9;
    for (unsigned k = 0; k < 9; ++k) {
#if defined(FINE_LOCAL_RADIUS2)
        int difference = (int)greens[k] - (int)greens[tree];
        if (difference < -2 || difference > 2) continue;
#endif
        total[k] = q[0][k] + q[1][k] + q[2][k];
        if (best == 9 || total[k] > total[best]) best = k;
    }
    if (best == tree) return greens[tree];
    double d[3], mean, variance = 0;
    for (unsigned n = 0; n < 3; ++n) d[n] = q[n][best] - q[n][tree];
    mean = (d[0] + d[1] + d[2]) / 3.0;
    if (mean <= 0) return greens[tree];
    for (unsigned n = 0; n < 3; ++n) variance += (d[n] - mean) * (d[n] - mean);
    /* Population SD over the three networks. Original uses k=3; the
       independently confirmed local policy uses k=1 on its admissible action. */
#if defined(FINE_LOCAL_RADIUS2)
    return greens[3.0 * mean * mean > variance ? best : tree];
#else
    return greens[mean * mean > 3.0 * variance ? best : tree];
#endif
}
