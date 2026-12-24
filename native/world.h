/* Each page uses the selector's four native wooden buttons, original font,
 * mouse handling and sounds. The renderer masks everything outside them. */
#include <stdio.h>
#include <commctrl.h>
#define PLUS_DEFAULTS {1503, 24, 2, 1, 30000, 1, 1, 1, 0}
static WorldOptions world = PLUS_DEFAULTS;

typedef void (*Action)(unsigned char *);
typedef struct {
    uintptr_t reserved, value;
} Property;
typedef int (*SetProperty)(void *, unsigned, Property *);
typedef int (*Bind)(void *, unsigned char *, Action);
static unsigned page;
static DWORD humans, last, sea;
static int typing;
static void *method(void *item, unsigned offset) { return (*(void ***)item)[offset / sizeof(void *)]; }
static void **widgets(unsigned char *s) {
    unsigned char *f = (unsigned char *)GetModuleHandleW(L"AnnoFrame.dll");
    if (!s || !f || *(void **)s != f + 0xa4810)
        return NULL;
    void **first = *(void ***)(s + 0x21c8);
    void **end = *(void ***)(s + 0x21d0);
    if (!first || end < first + 8)
        return NULL;
    for (unsigned i = 0; i < 8; i++) {
        if (!first[i] || *(void **)first[i] != f + (i % 2 ? 0xab510 : 0xab3a0))
            return NULL;
    }
    return first;
}
static void caption(void **w, int i, const char *text) {
    Property p = {0, (uintptr_t)text};
    void *label = w[i + 1];
    ((SetProperty)method(label, 0xa0))(label, 0x1c4, &p);
}
static void describe(unsigned char *s) {
    void **w = widgets(s);
    if (!w)
        return;
    char a[48], b[48];
    const char *layout[] = {"Classic Plus", "Even spread", "Archipelago", "Open sea"};
    const char *climate[] = {"Mixed climates", "Cool climates", "Warm climates"};
    const char *rank[] = {"AI Standard", "AI Hard", "AI Admiral"};
    const char *food[] = {"Food Rich", "Food Regional", "Food Scarce"};
    const char *events[] = {"All disasters", "Fire and plague", "No disasters"};
    caption(w, 6, "Back");
    switch (page) {
    case 1:
        snprintf(a, sizeof a, "Seed %lu", world.seed);
        snprintf(b, sizeof b, "%lu islands", world.islands);
        caption(w, 0, a);
        caption(w, 2, b);
        caption(w, 4, "Next - Layout");
        break;
    case 2:
        caption(w, 0, layout[world.layout]);
        caption(w, 2, world.layout ? climate[world.climate] : "Fixed climates");
        caption(w, 4, "Next - Rivals");
        break;
    case 3:
        snprintf(a, sizeof a, "%lu opponents", world.ai);
        caption(w, 0, world.ai == 0 ? "No opponents" : world.ai == 1 ? "1 opponent" : a);
        caption(w, 2, world.ai ? rank[world.rank] : "AI Off");
        caption(w, 4, "Next - Supplies");
        break;
    case 4:
        snprintf(a, sizeof a, "%lu gold", world.gold);
        caption(w, 0, a);
        caption(w, 2, food[world.food]);
        caption(w, 4, "Next - Events");
        break;
    case 5:
        caption(w, 0, events[world.events]);
        caption(w, 2, sea & 4 ? "Armed escort" : "One ship");
        caption(w, 4, "Next - Sea");
        break;
    case 6:
        caption(w, 0, sea & 1 ? "Pirates" : "No pirates");
        caption(w, 2, sea & 2 ? "No trader" : "Free trader");
        caption(w, 4, "Next - LAN");
        break;
    case 7:
        snprintf(a, sizeof a, "%lu humans", humans);
        caption(w, 0, humans ? a : "Auto players");
        caption(w, 2, last ? "Use last world" : "Use settings");
        caption(w, 4, "Next - Solo");
        break;
    case 8:
        caption(w, 0, "Create solo");
        caption(w, 2, "Recall solo");
        caption(w, 4, "Done");
        break;
    default:
        caption(w, 0, "Host LAN");
        caption(w, 2, "Join LAN");
        caption(w, 4, "World settings");
    }
}
static void page_back(unsigned char *s) {
    if (poll_timer) return;
    if (page) {
        page--;
        typing = 0;
        describe(s);
    } else {
        ((Action)method(s, 0x188))(s);
    }
}
// The selector can lose WM_CHAR after returning from the lobby. Read
// numeric controls from the game thread only while its Map page is active.
static UINT_PTR edit_timer;
static HWND edit_owner;
static unsigned char *editor;
static unsigned held;
static void stop_edit(void) {
    if (edit_timer)
        KillTimer(NULL, edit_timer);
    edit_timer = 0;
    editor = NULL;
    held = 0;
}
static void CALLBACK seed_input(HWND unused, UINT msg, UINT_PTR id, DWORD tick) {
    (void)unused;
    (void)msg;
    (void)tick;
    if (!edit_timer || edit_timer != id)
        return;
    if (!page || !IsWindow(edit_owner) ||
        (void *)GetWindowLongPtrW(edit_owner, GWLP_USERDATA) != editor) {
        stop_edit();
        page = 0;
        return;
    }
    DWORD pid = 0;
    GetWindowThreadProcessId(GetForegroundWindow(), &pid);
    if (page != 1 || pid != GetCurrentProcessId() ||
        (GetKeyState(VK_CONTROL) & 0x8000) || (GetKeyState(VK_MENU) & 0x8000)) {
        held = 0;
        return;
    }
    unsigned keys = (GetKeyState(VK_BACK) & 0x8000) ? (1u << 10) : 0;
    for (unsigned i = 0; i < 10; ++i)
        if ((GetKeyState('0' + i) | GetKeyState(VK_NUMPAD0 + i)) & 0x8000)
            keys |= 1u << i;
    unsigned pressed = keys & ~held;
    held = keys;
    if (!pressed)
        return;
    if (pressed & (1u << 10))
        world.seed /= 10;
    for (unsigned i = 0; i < 10; ++i) {
        if (!(pressed & (1u << i)))
            continue;
        ULONGLONG v = (typing ? 10ULL * world.seed : 0) + i;
        if (v <= 0xffffffffu)
            world.seed = (DWORD)v;
        typing = 1;
    }
    last = 0;
    typing = 1;
    describe(editor);
}
static void advance(unsigned char *s) {
    void **w = widgets(s);
    if (!w)
        return;
    if (!page) {

        stop_edit();
        edit_owner = *(HWND *)(s + 0x2220);
        editor = s;
        edit_timer = SetTimer(NULL, 0, 15, seed_input);
    }
    page = (page + 1) % 9;
    if (!page)
        stop_edit();
    typing = 0;
    describe(s);
}
static void adjust(unsigned char *s, int second) {
    typing = 0;
    if (page != 7) last = 0;
    switch (page) {
    case 1:
        if (second)
            world.islands = world.islands == 32 ? 16 : world.islands + 8;
        else
            world.seed = (DWORD)(GetTickCount64() % 1000000);
        break;
    case 2:
        if (!second) {
            world.layout = (world.layout + 1) % 4;
            if (!world.layout)
                world.climate = 0;
        } else if (world.layout)
            world.climate = (world.climate + 1) % 3;
        break;
    case 3:
        if (!second)
            world.ai = (world.ai + 1) % 4;
        else if (world.ai)
            world.rank = (world.rank + 1) % 3;
        break;
    case 4:
        if (second)
            world.food = (world.food + 1) % 3;
        else
            world.gold = world.gold == 15000 ? 30000 : world.gold == 30000 ? 50000 : 15000;
        break;
    case 5:
        if (second)
            sea ^= 4;
        else
            world.events = (world.events + 1) % 3;
        break;
    case 6:
        sea ^= second ? 2 : 1;
        break;
    case 7:
        if (second)
            last = !last;
        else
            humans = !humans ? 2 : humans == 4 ? 0 : humans + 1;
        break;
    }
    describe(s);
}
