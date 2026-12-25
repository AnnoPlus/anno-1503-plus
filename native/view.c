/* Native controls and property calls for the English History Edition. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef __UINTPTR_TYPE__ uptr;
typedef __INTPTR_TYPE__ iptr;
typedef iptr (*Method)(void *,uptr,uptr,uptr);
typedef struct { uptr state, value; u8 rest[256]; } Value;
#define EXPORT __declspec(dllexport)
int _DllMainCRTStartup(void *m, u32 why, void *reserved) {
    (void)m; (void)why; (void)reserved;
    return 1;
}
static void *ptr(const void *p, u32 at) { return *(void *const *)((const u8 *)p+at); }
static u16 word(const void *p, u32 at) { return *(const u16 *)((const u8 *)p+at); }
static void clear(void *p, u32 len) {
    volatile u8 *bytes = p;
    while(len--) *bytes++=0;
}
static iptr call(void *o,u32 offset,uptr a,uptr b,uptr c) {
    if (!o) return 0;
    return ((Method)ptr(ptr(o,0),offset))(o,a,b,c);
}
static void *widget(void *panel,u32 i) {
    uptr first=(uptr)ptr(panel,0x750), tail=(uptr)ptr(panel,0x758);
    if (!first || tail<first || i>=(tail-first)/8) return 0;
    return ((void **)first)[i];
}
static int origin(void *panel,u32 at) { return (int)*(float *)((u8 *)panel+at); }
static void number(void *w,u32 key,uptr value) {
    Value field;
    clear(&field,sizeof(field));
    field.value=value;
    call(w,0xa0,key,(uptr)&field,0);
}
static void text(void *w,u32 key,const char *s) { number(w,key,(uptr)s); }
static char *append(char *out,const char *s) {
    while(*s) *out++=*s++;
    *out=0;
    return out;
}
static char *decimal(char *out,u32 n) {
    char tmp[11];
    char *end=tmp;
    do { *end++='0'+n%10; n/=10; } while(n);
    while(end!=tmp) *out++=*--end;
    *out=0;
    return out;
}
static u32 resource(void *panel,const char *key) {
    Value prop;
    clear(&prop,sizeof(prop));
    char *s=(char *)&prop.value;
    for (u32 i=0; key[i] && i<sizeof(prop.rest); ++i) s[i]=key[i];
    call(ptr(panel,0x710),0x98,10,(uptr)&prop,0);
    return (u32)prop.value;
}
static u32 unlocks(void *job) {
    void *owner=ptr(job,0x18);
    void *profile=(void *)call(owner,0x40,0,0,0);
    Value prop;
    clear(&prop,sizeof(prop));
    call(profile,0x98,0x21,(uptr)&prop,0);
    return (u32)prop.value;
}
#include "household.h"
#include "production.h"
#include "residence.h"
#include "construction_view.h"

EXPORT iptr food_layout(void *v,uptr a,uptr b,uptr c) {
    iptr result=original(v,0x80be0,a,b,c);
    if ((int)result>=0) food_position(v);
    return result;
}
