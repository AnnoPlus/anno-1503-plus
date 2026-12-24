/* Anno 1503 Plus. The existing game selector owns every transition.
 * Pairing runs outside the game loop and never opens a window. */
typedef struct {
    DWORD seed, islands, ai, rank, gold, food, events, layout, climate;
} WorldOptions;
typedef struct {
    uintptr_t response;
    DWORD role;
    WorldOptions options;
    DWORD humans, last;
} MenuRequest;
_Static_assert(sizeof(MenuRequest) == 56, "LAN options");
typedef struct {
    TrialSettings plan;
} MenuResponse;
typedef struct {
    HANDLE worker, results;
} MenuDialog;
#include "pipes.h"

static MenuDialog pending;
static UINT_PTR poll_timer;
static HWND owner;
static unsigned char *selection;
static DWORD desired;
static ULONGLONG until;
#include "world.h"

static void stop_search(void) {
    if (poll_timer)
        KillTimer(NULL, poll_timer);
    poll_timer = 0;
    close_menu_worker(&pending);
    selection = NULL;
}
static void menu_clear_world(void) {
    stop_edit();
    page = 0;
    typing = 0;
    stop_search();
}

static bool selected(unsigned char *frame) {
    return frame && selection && owner && IsWindow(owner) &&
           (void *)GetWindowLongPtrW(owner, GWLP_USERDATA) == selection &&
           *(void **)selection == frame + 0xa4810 && *(HWND *)(selection + 0x2220) == owner &&
           !*(void **)(frame + CLIENT_GLOBAL) && !*(void **)(frame + SERVER_GLOBAL) && direct_mode();
}
static void search_failed(unsigned char *s, DWORD code) {
    describe(s);
    void **w = widgets(s);
    if (w)
        caption(w, desired == TRIAL_HOST ? 0 : 2, code == 2 ? "Files differ" :
                code == 3 ? "Room incomplete" :
                desired == TRIAL_HOST ? "Retry hosting" : "Retry joining");
    stop_search();
}
static void CALLBACK poll_search(HWND unused, UINT message, UINT_PTR timer, DWORD now) {
    (void)unused;
    (void)message;
    (void)now;
    if (!poll_timer || timer != poll_timer)
        return;
    unsigned char *frame = (unsigned char *)GetModuleHandleW(L"AnnoFrame.dll");
    if (!selected(frame)) {
        stop_search();
        return;
    }
    if (GetTickCount64() > until) {
        search_failed(selection, 1);
        return;
    }
    // Proton can keep the worker alive until the game consumes the
    // response. A partial write is not a failed search. Never block the UI.
    unsigned char *selector = selection;
    TrialSettings plan = {0};
    DWORD available = 0, total = 0;
    if (!PeekNamedPipe(pending.results, NULL, 0, NULL, &available, NULL)) {
        search_failed(selector, 1);
        return;
    }
    if (available < sizeof(plan)) {
        if (WaitForSingleObject(pending.worker, 0) != WAIT_TIMEOUT)
            search_failed(selector, 1);
        return;
    }
    if (!ReadFile(pending.results, &plan, sizeof(plan), &total, NULL))
        total = 0;
    if (desired == 3 || desired == 4) {
        DWORD mode = desired;
        stop_search();
        void **w = widgets(selector);
        if (!w) return;
        describe(selector);
        if (total != sizeof(plan) || memcmp(plan.signature, "APSOLO01", 8)) {
            caption(w, mode == 3 ? 0 : 2, "Try again");
            return;
        }
        memcpy(&world, (unsigned char *)&plan + 8, sizeof(world));
        sea = world.climate >> 8;
        world.climate &= 255;
        last = 0;
        typing = 0;
        if (mode == 3) {
            caption(w, 0, "Solo ready");
        } else {
            page = 1;
            describe(selector);
        }
        return;
    }
    if (total != sizeof(plan) || plan.role != desired || plan.player_count > 4 ||
        memcmp(plan.signature, plan.player_count == 2 ? "ANNOLAB1" : "ANNOROOM", 8) ||
        !menu_room_valid_plan(&plan)) {
        DWORD reason = total == sizeof(plan) && !memcmp(plan.signature, "APERR003", 8)
                         ? plan.role : 1;
        search_failed(selector, reason);
        return;
    }
    describe(selector);
    stop_search();
    menu_set_plan(&plan);
    unsigned callback = plan.role == TRIAL_HOST ? 0x50330 : 0x50490;
    ((void (*)(unsigned char *))(frame + callback))(selector);
    ZeroMemory(&session, sizeof(session));
}
static void search(unsigned char *selector, DWORD role) {
    unsigned char *frame = (unsigned char *)GetModuleHandleW(L"AnnoFrame.dll");
    if (!frame || !selector || *(void **)selector != frame + 0xa4810)
        return;
    stop_search();
    owner = *(HWND *)(selector + 0x2220);
    selection = selector;
    desired = role;
    MenuRequest req = {0, role, world, humans, last};
    req.options.climate |= sea << 8;
    if (!selected(frame) || !start_menu_worker(&pending, &req)) {
        search_failed(selector, 1);
        return;
    }
    describe(selector);
    void **w = widgets(selector);
    if (w) {
        caption(w, role == TRIAL_HOST ? 0 : 2, role >= 3 ? "Preparing..." : role == TRIAL_HOST ? "Hosting..." : "Searching...");
        caption(w, 4, "Stop search");
    }
    until = GetTickCount64() + 145000;
    poll_timer = SetTimer(NULL, 0, 100, poll_search);
    if (!poll_timer) {
        describe(selector);
        stop_search();
    }
}
__declspec(dllexport) void AnnoMenuLanServer(unsigned char *s) {
    if (poll_timer) return;
    if (page == 8) search(s, 3);
    else if (page)
        adjust(s, 0);
    else if (!poll_timer)
        search(s, TRIAL_HOST);
}
__declspec(dllexport) void AnnoMenuLanClient(unsigned char *s) {
    if (poll_timer) return;
    if (page == 8) search(s, 4);
    else if (page)
        adjust(s, 1);
    else if (!poll_timer)
        search(s, TRIAL_GUEST);
}
__declspec(dllexport) void PlusWorldSettings(unsigned char *s) {
    if (poll_timer) {
        stop_search();
        describe(s);
    } else
        advance(s);
}

/* Select the local transport through the Steam display's exported options.
 * Allow the renderer to finish constructing before selecting LAN mode. */
static DWORD WINAPI choose_lan(void *unused) {
    (void)unused;
    for (unsigned i = 0; i < 1200; ++i) {
        Sleep(50);
        HMODULE display = GetModuleHandleW(L"AnnoDisplay.dll");
        if (!display)
            continue;
        void **instance = (void **)GetProcAddress(display, "?m_instance@tDisplay@@1PEAV1@EA");
        unsigned char *(*options)(void *) =
            (void *)GetProcAddress(display, "?GetAdditionalOptions@tDisplay@@UEAAPEAUAdditionalOptions@@XZ");
        if (!instance || !options || (unsigned char *)instance != (unsigned char *)display + DISPLAY_INSTANCE)
            break;
        if (!*instance)
            continue;
        unsigned char *p = options(*instance);
        if (!p || p[0] != 1 || p[1] != 1 || p[2] != 1)
            continue;
        if (p[3] == 0)
            p[3] = 1;
        break;
    }
    return 0;
}
BOOL WINAPI DllMain(HINSTANCE dll, DWORD reason, LPVOID reserved) {
    (void)dll;
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        HANDLE thread = CreateThread(NULL, 0, choose_lan, NULL, 0, NULL);
        if (thread)
            CloseHandle(thread);
    }
    return TRUE;
}
