#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0601
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { TRIAL_HOST=1, TRIAL_GUEST=2, DISPLAY_INSTANCE=0x13468a0,
       CLIENT_GLOBAL=0xc6c10, SERVER_GLOBAL=0xc6c18, GAME_PORT=41503 };
typedef struct { DWORD ip; char name[32]; } Member;
typedef struct {
    char signature[8];
    DWORD role, local, peer, seat;
    char host[32], guest[32];
    DWORD player_count, additional;
    Member members[10];
    BYTE padding[24];
} TrialSettings;
_Static_assert(sizeof(TrialSettings)==480,"plus-pair response");
static TrialSettings session;
static bool menu_room_valid_plan(const TrialSettings *s) {
    if (s->role!=TRIAL_HOST && s->role!=TRIAL_GUEST) return false;
    if (s->player_count<2 || s->player_count>4 || s->seat>=s->player_count ||
        (s->role==TRIAL_HOST)!=(s->seat==0) ||
        s->additional!=(s->role==TRIAL_HOST?s->player_count-2:0) ||
        !s->local || !s->peer || s->peer==s->local ||
        !s->host[0] || !s->guest[0] || s->host[31] || s->guest[31]) return false;
    for (DWORD i=0;i<s->additional;i++) {
        const Member *m=&s->members[i];
        if (!m->ip || m->ip==s->local || m->ip==s->peer || !m->name[0] || m->name[31]) return false;
        for (DWORD j=0;j<i;j++) if (s->members[j].ip==m->ip) return false;
    }
    return true;
}
static void menu_set_plan(const TrialSettings *plan) { session=*plan; }
static bool direct_mode(void) {
    BYTE *display=(BYTE *)GetModuleHandleW(L"AnnoDisplay.dll");
    if (!display) return false;
    void *obj=*(void **)(display+DISPLAY_INSTANCE);
    if (!obj) return false;
    BYTE *(*options)(void *)=(void *)GetProcAddress((HMODULE)display,
        "?GetAdditionalOptions@tDisplay@@UEAAPEAUAdditionalOptions@@XZ");
    BYTE *flags=options?options(obj):NULL;
    return flags && flags[3]==1;
}
#include "plus.h"

static BYTE *active_selector;
__declspec(dllexport) intptr_t PlusSelector(BYTE *s, unsigned flags) {
    BYTE *frame=(BYTE*)GetModuleHandleW(L"AnnoFrame.dll");
    typedef intptr_t (*Render)(BYTE *, unsigned);
    frame[0xc7c28]=0;
    if (active_selector!=s && widgets(s)) {
        active_selector=s;
        describe(s);
    }
    return ((Render)(frame+0x3cb80))(s,flags);
}

__declspec(dllexport) void PlusBack(unsigned char *s) {
    if (page) { page_back(s); return; }
    active_selector=NULL;
    menu_clear_world();
    ((Action)((BYTE*)GetModuleHandleW(L"AnnoFrame.dll")+0x44bd0))(s);
}
typedef int (*JoinRoom)(void *,void *,const WCHAR *,const char *,DWORD,const char *);
typedef int (*StartRoom)(void *,void *,DWORD,const WCHAR *,DWORD,DWORD);
static void seat(WCHAR *name,const char *label) {
    unsigned i=0;
    for (;i<31 && label[i];++i) name[i]=(unsigned char)label[i];
    name[i]=0;
}
static void address(char *ip, DWORD raw) {
    const BYTE *v=(BYTE*)&raw;
    snprintf(ip,16,"%u.%u.%u.%u",v[0],v[1],v[2],v[3]);
}
static void *game_key(void) { return (BYTE*)GetModuleHandleW(L"AnnoFrame.dll")+0xc5048; }
__declspec(dllexport) int PlusHost(void *self,void *key,DWORD flags,const WCHAR *name,
                                  DWORD slots,DWORD port) {
    StartRoom start=(StartRoom)method(self,0xb8);
    if(session.role!=TRIAL_HOST) return start(self,key,flags,name,slots,port);
    WCHAR local[32];
    seat(local,session.host);
    int status=start(self,key,flags,local,slots,GAME_PORT);
    if (status<0) return status;
    // Register the paired room in seat order. One client per LAN address.
    // The History Edition server stores eight 24-byte endpoint records.
    BYTE *server=self;
    for (DWORD i=0;i<session.player_count;i++) {
        BYTE *record=server+0xdbc+24*i;
        struct sockaddr_in endpoint={0};
        endpoint.sin_family=AF_INET;
        endpoint.sin_port=htons(GAME_PORT+1);
        endpoint.sin_addr.s_addr=i==0?session.local:i==1?session.peer:session.members[i-2].ip;
        memcpy(record,&endpoint,sizeof(endpoint));
        WORD client_port=GAME_PORT+1, marker=(WORD)(i+1);
        memcpy(record+16,&client_port,2);
        memcpy(record+20,&i,4);
        memcpy(server+0xe7c+2*i,&marker,2);
    }
    return status;
}
__declspec(dllexport) int PlusJoin(void *self,void *unused,const WCHAR *name,
                                  const char *server,DWORD port,const char *local) {
    (void)unused;
    JoinRoom join=(JoinRoom)method(self,0x30);
    if(!session.role) return join(self,game_key(),name,server,port,local);
    WCHAR label[32];
    char target[16];
    bool host=session.role==TRIAL_HOST;
    seat(label,host?session.host:session.guest);
    address(target,host?session.local:session.peer);
    /* The final address selects a relay on UDP 61504. Direct LAN has none. */
    int status=join(self,game_key(),label,target,GAME_PORT,NULL);
    if (status>=0) {
        WORD marker=(WORD)(session.seat+1);
        memcpy((BYTE*)self+0x94,&marker,2);
        // The direct socket has already joined a matching room. Notify
        // the selector as the native room-ready callback does.
        BYTE *frame=(BYTE*)GetModuleHandleW(L"AnnoFrame.dll");
        frame[0xc6c82]=1;
    }
    return status;
}
/* Stock sends its keepalive with a null destination. Connect UDP to the
   negotiated server and restrict reception to that endpoint. */
__declspec(dllexport) SOCKET WSAAPI PlusSocket(int family,int kind,int proto) {
    SOCKET s=socket(family,kind,proto);
    if (s==INVALID_SOCKET || !session.role) return s;
    struct sockaddr_in local={0};
    local.sin_family=AF_INET;
    local.sin_addr.s_addr=session.local;
    local.sin_port=htons(GAME_PORT+1);
    struct sockaddr_in remote=local;
    remote.sin_port=htons(GAME_PORT);
    if(session.role==TRIAL_GUEST) remote.sin_addr.s_addr=session.peer;
    if (bind(s,(const struct sockaddr *)&local,sizeof(local))==SOCKET_ERROR ||
        connect(s,(const struct sockaddr *)&remote,sizeof(remote))==SOCKET_ERROR) {
        int error=WSAGetLastError();
        closesocket(s);
        WSASetLastError(error);
        return INVALID_SOCKET;
    }
    return s;
}
