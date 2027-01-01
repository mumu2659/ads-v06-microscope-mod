// USB setup only. No video task or OUT data hooks.
typedef unsigned int u32;
typedef unsigned char u8;
typedef struct { u32 out; u8 req,pad; unsigned short value,index,reserved; u32 *buf; u32 size; } packet;
_Static_assert(sizeof(packet)==20 && __builtin_offsetof(packet,buf)==12,"packet");
#define REG(a) (*(volatile u32 *)(a##u))
#define ARMED REG(0x805b0a00)
#define SAMPLE REG(0x805b0a04)
static inline int idle(void){
    return !REG(0x805b1014) && REG(0x806ae5a8)==3 &&
           !REG(0x806058c8) && !REG(0x806c3804);
}
void control(packet *p){
    u32 w[9],*r=(u32*)0x806c4e70;
    u32 req=p->req, a=p->value, b=p->index, previous=ARMED;
    ARMED=0;
    p->buf=r;
    r[0]=0x05534441;
    r[1]=0;
    r[2]=0xff000000;
    if(req==0xd0 && a==0x5341 && b==0x3606){
        ((void(*)(u32 *))0x80085dd8)(w);
        r[1]=w[5]|w[4]<<16|w[3]<<24;
        r[2]=w[2]|w[1]<<8|w[0]<<16|(idle()?3u:0u)<<24;
        return;
    }
    if(!idle()) return;
    if(req==0xd2 && a==0x534d && b==0x3544 && REG(0x805eeab8)!=0xffffffffu){
        r[2]=0x05000000;
        ((void(*)(void))0x801d2578)();
        return;
    }
    if(req<0xd4) return;
    u32 y=2000+(a>>9),m=a>>5&15,d=a&31;
    u32 h=(req&1)<<4 | b>>12,n=b>>6&63,s=b&63;
    if(y>2099 || m-1>=12 || !d || h>=24 || n>=60 || s>=60 ||
       d>(m==2?28+!(y&3):30+((m+(m>7))&1)))return;
    u32 sample=a|(b<<16);
    if(req<0xd6){
        SAMPLE=sample;
        ARMED=req;
        r[1]=y|m<<16|d<<24;
        r[2]=h|n<<8|s<<16|0x01000000;
        return;
    }
    if(previous!=req-2 || SAMPLE!=sample ||
       (REG(0xb006000c)&2) || (REG(0xb0060010)&4) || !idle())return;
    if(!((int(*)(u32,u32,u32,u32,u32,u32))0x80085d24)(s,n,h,d,m,y))
        r[2]=0x02000000;
}
