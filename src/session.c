// ADS-V06 USB display session. The linked sections replace part of a help string.
typedef unsigned int u32;
#define R(a) (*(volatile u32 *)(a##u))
#define RUN R(0x806ae5a8)
#define GATE R(0x806058c8)
#define COUNT R(0x806ae5f4)
#define IDE R(0xb0800000)
#define SESSION R(0x806c3800)
#define STOP R(0x806c3804)
#define FORMAT R(0x806c393c)
#define BLUE 0x081346aau
#define VISIBLE 0x081346a8u
#define UPDATE 0x10000000u
#define SYNC() __asm__ volatile ("sync" ::: "memory")
#define PRIOR R(0x805b1010)
#define PHASE R(0x805b1014)
// Four stable observations, then bounded wait for LCD progress behind O1.
// Upper byte distinguishes FHD even during admission. No borrowed driver bits.
enum { ARMED=4, LIVE=16, FAILED=64, FHD=256 };
typedef u32 (*fn)(void);

__attribute__((noinline)) void off(u32 next){
    u32 state=PHASE&255;
    if(state>=ARMED && state<FAILED){
        if((IDE&~UPDATE)==VISIBLE){ IDE=BLUE|UPDATE; SYNC(); }
        if(GATE==1){ GATE=0; SYNC(); }
        if(RUN==1){ RUN=3; SYNC(); }
    }
    PHASE=next;
}

static int valid(u32 w,u32 h){
    if(R(0x806ae584)!=0x807c80a8 || R(0x806ae58c)!=6 || R(0x806ae590)!=0x807c83c8) return 0;
    for(u32 fmt=3;fmt>=2;--fmt){
        volatile u32 *p=(volatile u32 *)(fmt==3?0x807c80a8u:0x807c83c8u);
        u32 y=fmt==3?0xa2bb9370u:0xa3d85770u;
        for(u32 i=0;i<6;i++,p+=20,y+=fmt==3?1920*1620:1920*2160){
            u32 mismatch=(p[0]^0x47495847u)|(p[1]^w)|(p[2]^h)|(p[3]^fmt);
            mismatch|=(p[4]^y)|(p[5]^(y+1920*1080))|p[6]|(p[7]^w)|(p[8]^w)|p[9];
            mismatch|=(p[10]^65536)|(p[11]^65536);
            for(u32 j=12;j<20;j++) mismatch|=p[j];
            if(mismatch) return 0;
        }
    }
    return 1;
}

u32 frame(const volatile u32 *task){
    u32 result=((fn)0x8007119c)();
    u32 w=task[12],h=task[13],mode=w==1920?FHD:0;
    u32 phase=PHASE,s=phase&255;
    if(result==2 || SESSION!=2 || (STOP&2)){ off(0); return result; }
    if(s==FAILED) return result;
    if((mode ? (h!=1080 || FORMAT || task[22]) : (w!=1280 || h!=720)) ||
       (phase && (phase&FHD)!=mode) || !valid(w,h)){
        off(s>=ARMED?FAILED:0);
        return result;
    }
    u32 n=COUNT, layer=IDE&~UPDATE;
    if(s<ARMED){
        if(!s) PRIOR=n;
        if(RUN!=3 || GATE || n!=PRIOR || layer!=BLUE){ PHASE=0; return result; }
        PHASE=mode+s+1;
        if(s==ARMED-1){
            if(SESSION!=2 || (STOP&2)){PHASE=0;return result;}
            RUN=1; SYNC();
            GATE=1; SYNC();
        }
    } else if(RUN!=1 || GATE!=1 || layer!=(s<LIVE?BLUE:VISIBLE)){
        off(FAILED);
    } else if(n==PRIOR){
        if(s==LIVE-1 || s==FAILED-1) off(FAILED);
        else PHASE=phase+1;
    } else {
        PRIOR=n;
        PHASE=mode+LIVE;
        if(s<LIVE){ IDE=VISIBLE|UPDATE; SYNC(); }
    }
    return result;
}
