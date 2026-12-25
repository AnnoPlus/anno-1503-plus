typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;
typedef __UINTPTR_TYPE__ uptr;
typedef __INTPTR_TYPE__ iptr;
typedef iptr (*Method)(void *, uptr, uptr, uptr);
static void *ptr(const void *p, u32 at) { return *(void *const *)((const u8 *)p + at); }
static u16 word(const void *p, u32 at) { return *(const u16 *)((const u8 *)p + at); }
static iptr call(void *o, u32 slot, uptr a) { return ((Method)ptr(ptr(o, 0), slot))(o, a, 0, 0); }
#include "diet.h"
#include "advancement.h"
#include "campaign.h"

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
int _DllMainCRTStartup(void *m, u32 why, void *reserved) {
    (void)m;
    (void)why;
    (void)reserved;
    return 1;
}
/* Old stands wrote one flag byte. Only the workshop loader reads here.
   Its ten-byte scratch buffer is already cleared. Copy bit zero to the
   workshop's enable byte before the original decoder consumes it. */
__asm__(".text\n.globl load_coop\n"
        "load_coop:\nmovb $0,0x35(%rdi)\nmovw $0,0x36(%rdi)\ncmpl $10,%ebx\njne 3f\n"
        "movb 0x38(%rsp),%al\ntestb $128,%al\njz 4f\nandb $127,%al\n"
        "movzwl 0x3e(%rsp),%r10d\nshrl $13,%r10d\nshll $3,%r10d\n"
        "movzwl 0x3c(%rsp),%r11d\nshrl $13,%r11d\norl %r11d,%r10d\nshll $3,%r10d\n"
        "movzwl 0x3a(%rsp),%r11d\nshrl $13,%r11d\norl %r11d,%r10d\n"
        "andw $8191,0x3a(%rsp)\nandw $8191,0x3c(%rsp)\nandw $8191,0x3e(%rsp)\n"
        "movw %r10w,0x36(%rdi)\n4:movb %al,0x35(%rdi)\n3:\n"
        "cmpl $1,%ebx\njne 1f\nmovq 0x20(%rdi),%rcx\nmovq (%rcx),%rax\n"
        "subq $40,%rsp\ncallq *0x88(%rax)\naddq $40,%rsp\ncmpl $1040,%eax\nje 2f\ncmpl "
        "$1042,%eax\njne 1f\n2:\n"
        "movb 0x38(%rsp),%al\nmovb %al,0x39(%rsp)\n"
        "1:movzwl 0x3a(%rsp),%eax\nretq\n"
        ".section .drectve,\"yn\"\n.ascii \" -export:load_coop\"\n.text\n");
/* Growth has live saved registers in the caller's home area. Allocate a
   fresh Win64 home area before calling C. Both call sites are aligned. */
__asm__(".text\n.globl progression\n.seh_proc progression\nprogression:\n"
        "subq $40,%rsp\n.seh_stackalloc 40\n.seh_endprologue\n"
        "callq evaluate\naddq $40,%rsp\nretq\n.seh_endproc\n"
        ".section .drectve,\"yn\"\n.ascii \" -export:progression\"\n.text\n");
_Static_assert(STOCK_END == 96 && CLAY == 90 && PLANKS == 70, "Update order and city record bounds");
/* The order reader remaps retail IDs through WARETYPE. A Plus ID is
   stable and its only index is the order list itself. */
__asm__(
    ".text\n.globl load_route,load_order,clear_order,cache_sell,cache_buy\n"
    "load_route:\ncmpl $56,%eax\njae 5f\nmovzbl (%r14,%rax,2),%ecx\nretq\n"
    "5:xorl %ecx,%ecx\ncmpl $76,%eax\njb 6f\ncmpl $90,%eax\njb 7f\n6:cmpl $96,%eax\ncmovbl %eax,%ecx\n7:\nretq\n"
    "load_order:\ncmpl $56,%eax\njae 1f\nmovswq (%r15,%rax,2),%r15\nretq\n"
    "1:xorl %r15d,%r15d\ncmpl $76,%eax\njb 6f\ncmpl $90,%eax\njb 7f\n6:cmpl $96,%eax\ncmovbq %rax,%r15\n7:\nretq\n"
    "clear_order:\ncmpl $56,%eax\njae 2f\nleaq (%rax,%rax,2),%rcx\n"
    "movb $-1,0x483(%rbx,%rcx,4)\n2:retq\n"
    "cache_sell:\ncmpl $56,%r12d\njae 3f\nleaq (%r12,%r12,2),%rcx\n"
    "movb %r14b,0x483(%rsi,%rcx,4)\norb $1,0x482(%rsi,%rcx,4)\n3:retq\n"
    "cache_buy:\ncmpl $56,%r12d\njae 4f\nleaq (%r12,%r12,2),%rcx\n"
    "movb %r14b,0x483(%rsi,%rcx,4)\nandb $-2,0x482(%rsi,%rcx,4)\n4:retq\n"
    ".section .drectve,\"yn\"\n.ascii \" -export:load_route -export:load_order -export:clear_order "
    "-export:cache_sell -export:cache_buy\"\n.text\n");
/* Stackless continuations. CALL adds eight to all original RSP offsets.
   Each native stock save entry has a zero DWORD after the two WORDs.
   Store local stocks in its low 24 bits, the native stock fraction in
   its high byte. Whole-ton loads without the extension read zeroes. */
__asm__(".text\n.globl city_init,save_local,load_local,load_fraction\n"
        ".globl load_cargo\nload_cargo:\nmovzbl 0x50(%rsp),%ecx\n"
        "cmpl $56,%ecx\njae 3f\nmovswl (%rsi,%rcx,2),%edx\nretq\n"
        "3:xorl %edx,%edx\ncmpl $76,%ecx\njb 6f\ncmpl $90,%ecx\njb 7f\n6:cmpl $96,%ecx\ncmovbl %ecx,%edx\n7:\nretq\n"
        "city_init:\nxorl %esi,%esi\nmovq %rsi,0x60(%rdi)\n"
        "xorps %xmm0,%xmm0\nmovups %xmm0,0x3260(%rdi)\nmovups %xmm0,0x3270(%rdi)\n"
        "movups %xmm0,0x3280(%rdi)\nmovups %xmm0,0x3290(%rdi)\n"
        "movups %xmm0,0x32a0(%rdi)\nmovups %xmm0,0x32b0(%rdi)\nmovups %xmm0,0x32c0(%rdi)\nmovups %xmm0,0x32d0(%rdi)\nmovups %xmm0,0x32e0(%rdi)\nmovups %xmm0,0x32f0(%rdi)\nmovups %xmm0,0x3300(%rdi)\nmovups %xmm0,0x3310(%rdi)\n"
        "movups %xmm0,0x3320(%rdi)\nmovups %xmm0,0x3330(%rdi)\nmovups %xmm0,0x3340(%rdi)\nmovups %xmm0,0x3350(%rdi)\nmovups %xmm0,0x3360(%rdi)\nmovups %xmm0,0x3370(%rdi)\nmovups %xmm0,0x3380(%rdi)\nmovups %xmm0,0x3390(%rdi)\nmovups %xmm0,0x33a0(%rdi)\nretq\n"
        "save_local:\nmovq %rcx,0x58(%rsp)\ncmpl $29,%edi\njb 3f\nmovl 0x32ac(%r15,%rdi,4),%r10d\njmp 4f\n3:\n"
        "movl 0x3260(%r15,%rdi,4),%r10d\n"
        "cmpl $26,%edi\njae 4f\nmovl %edi,%r11d\ncmpl $14,%edi\njb 6f\n"
        "cmpl $16,%edi\njb 4f\nsubl $2,%r11d\n"
        "6:shrl $1,%r11d\nmovzbl 0x3390(%r15,%r11),%r11d\n"
        "testb $1,%dil\njz 7f\nshrl $4,%r11d\n"
        "7:andl $15,%r11d\nshll $20,%r11d\norl %r11d,%r10d\n"
        "4:movl %r10d,0x5c(%rsp)\n1:movb (%rsi),%r10b\nmovb "
        "%r10b,0x5f(%rsp)\nretq\n"
        "load_local:\nmovzwl 0x80(%rsp),%eax\ncmpl $56,%eax\njae 2f\n"
        "movl 0x84(%rsp),%r10d\nandl $0xffffff,%r10d\ncmpl $29,%eax\njb 5f\nmovl %r10d,0x32ac(%rsi,%rax,4)\nretq\n"
        "5:cmpl $26,%eax\njae 8f\nmovl %eax,%ecx\ncmpl $14,%eax\njb 6f\n"
        "cmpl $16,%eax\njb 8f\nsubl $2,%ecx\n"
        "6:shrl $1,%ecx\nmovl %r10d,%r11d\nshrl $20,%r11d\nandl $0xfffff,%r10d\n"
        "testb $1,%al\njz 7f\nshll $4,%r11d\nandb $15,0x3390(%rsi,%rcx)\njmp 9f\n"
        "7:andb $240,0x3390(%rsi,%rcx)\n"
        "9:orb %r11b,0x3390(%rsi,%rcx)\n"
        "8:movl %r10d,0x3260(%rsi,%rax,4)\n2:retq\n"
        "load_fraction:\nmovzbl 0x87(%rsp),%r10d\norl %r10d,%edx\n"
        "leaq (%rax,%rax,2),%rcx\nmovl %edx,0x478(%rsi,%rcx,4)\nretq\n"
        ".section .drectve,\"yn\"\n.ascii \" -export:load_cargo -export:load_fraction "
        "-export:city_init "
        "-export:save_local -export:load_local\"\n.text\n");
#else
#define EXPORT
#endif

u32 evaluate(const void *h, u32 mask, u32 promotion) {
    Diet d = measure(h, mask);
    u32 rating = score(d, promotion);
    if (!unmet(ptr(h, 0x18), d.tier)) return rating;
    return promotion ? 0 : smaller(rating, 104);
}
static u32 unlock_mask(void *h);
#include "growth.h"
static Method original(void *h, u32 rva) { return (Method)((uptr)ptr(h, 0) - 0xf9ee8 + rva); }
/* Stock scenarios initialize each alternative as a separate ration, but
   start the tavern, cloth and leather delivery histories empty. Give those
   full settler houses time for real shoppers to complete their first rounds.
   Deliveries can arrive in any order. Keep the grace period tied to
   the original surplus (at least 1.25 rations) instead of ending it
   on a single delivery. Normal orders target 1.11 across ALL staples. */
static int opening_growth(void *h, u32 mask, u32 now, int growth) {
    const u8 *n = ptr(h, 0x48);
    if (growth >= 0 || now >= 600 * 500 || !n || n[0] != 1 || !full_home(h, n) ||
        (((u8 *)h)[0x10] & 0x30))
        return growth;
    Diet d = measure(h, mask);
    if (!d.target || d.total * 48u < 5u * d.target || d.variety < 3)
        return growth;
    return 0;
}
EXPORT int growth_tick(void *h, u32 mask, u32 now) {
    int growth = assess_home(h, mask, 0);
    return opening_growth(h, mask, now, growth);
}
static u32 city_unlock_mask(void *owner) {
    if (!owner)
        return 0;
    void *profile = (void *)call(owner, 0x40, 0);
    if (!profile)
        return 0;
    u64 value[16] = {0};
    ((Method)ptr(ptr(profile, 0), 0x98))(profile, 0x21, (uptr)value, 0);
    return (u32)value[1];
}
static u32 unlock_mask(void *h) { return city_unlock_mask(ptr(h, 0x18)); }

/* Only the automatic tick uses this entry. The stock city check at the
   end of 881b0 includes pending costs and the construction reserve. */
static int framing(void *city, u32 tier) {
    if (!city || tier >= 4 || unmet(city, tier))
        return 0;
    for (u32 j = 0; j < EXTRA_COUNT; j++)
        if (*stock(city, extras[j]) < 256 * upgrade_extra(tier, extras[j]))
            return 0;
    return 1;
}
static int commit_home(void *home, u32 tier) {
    void *city = ptr(home, 0x18);
    if (!framing(city, tier) || !call(city, 0x138, (uptr)home))
        return 0;
    for (u32 j = 0; j < EXTRA_COUNT; j++)
        *stock(city, extras[j]) -= 256 * upgrade_extra(tier, extras[j]);
    return 1;
}
EXPORT int auto_promote(void *home) {
    const u8 *needs = ptr(home, 0x48);
    if (needs && !manual_home(home) && original(home, 0x881b0)(home, unlock_mask(home), 0, 0))
        commit_home(home, needs[0]);
    /* The original caller would otherwise enqueue the upgrade twice. */
    return 0;
}

/* Use the building command carried by Frame in solo and in LAN playback.
   These two slots are otherwise empty on residential buildings. Encode
   the source tier to make a duplicated or stale command harmless. */
EXPORT int can_promote(void *home, u32 action, u32 tier) {
    const u8 *needs = ptr(home, 0x48);
    if (action != UPGRADE_HOME || !full_home(home, needs) || needs[0] != tier || !manual_home(home))
        return 0;
    return framing(ptr(home, 0x18), tier) && (int)original(home, 0x881b0)(home, unlock_mask(home), 0, 0);
}
EXPORT int promote(void *home, u32 action, u32 tier) {
    if (!can_promote(home, action, tier))
        return 0;
    return commit_home(home, tier);
}

/* Persist the farm's two local lot counts in the unused input word of
   its ten-byte record. Older records always contain zero there. */
#ifdef _WIN32
__asm__(".text\n.globl load_farm,save_farm\n"
        "load_farm:\nmovzwl 0x3e(%rsp),%eax\nmovw %ax,0x34(%rdi)\n"
        "movzwl 0x3a(%rsp),%eax\nretq\n"
        "save_farm:\nmovzwl 0x34(%rcx),%eax\nmovw %ax,0x3e(%rsp)\n"
        "movzwl 0x28(%rcx),%eax\nmovw %ax,0x3a(%rsp)\nretq\n"
        ".section .drectve,\"yn\"\n.ascii \" -export:load_farm -export:save_farm\"\n.text\n");
#endif
static void produce_lots(void *job, u32 id, u32 amount) {
    Yields y = yields(id);
    if (!y.first || !amount)
        return;
    u16 *bin = lots(job, id);
    u32 n = (*bin & 127) + amount;
    u32 a = smaller(15, ((*bin >> 7) & 15) + n / 128);
    u32 b = y.second ? smaller(31, (*bin >> 11) + n / 128) : id == 820 ? *bin >> 11 : 0;
    *bin = (u16)((n & 127) | (a << 7) | (b << 11));
}
static u32 take_lots(void *job, u32 id, u32 good, u32 wanted) {
    u32 n = smaller(local_yield(job, id, good), wanted);
    if (!n)
        return 0;
    Yields y = yields(id);
    int first = good == y.first;
    u32 size = first ? y.size1 : y.size2;
    *lots(job, id) -= (u16)((n / size) << (first ? 7 : 11));
    return n / size * size;
}
static u32 producer_id(void *job) {
    void *def = ptr(job, 0x20);
    return def ? control(def, 0x88, 0) : 0;
}
static u16 *coop_bin(void *job, u32 good) {
    return good == FRESH_EGGS ? (u16 *)((u8 *)job + 0x28)
           : good == POULTRY  ? (u16 *)((u8 *)job + 0x2e)
                              : 0;
}
static u32 ready(void *job, u32 good, u32 amount) {
    void *city = ptr(job, 0x18);
    if (!amount || !city || word(job, 0x2a))
        return 0;
    u32 have = *stock(city, good), max = capacity(city);
    return have < max ? smaller(amount, max - have) : 0;
}
static u32 offer(void *job, u32 good) {
    u16 *bin = coop_bin(job, good);
    return bin ? ready(job, good, *bin) : 0;
}
static u32 collect_coop(void *job, u32 good, u32 qty) {
    u32 n = smaller(offer(job, good), qty);
    if (n)
        *coop_bin(job, good) -= n;
    return n;
}
static u32 offer_lots(void *job, u32 id, u32 good) {
    return ready(job, good, local_yield(job, id, good)) & ~255u;
}
/* Keep the pathfinder's travel order as the tie breaker. The native
   score of 128 ends the scan early. Only allow that for a full producer
   with less than one tonne in town. Leave raw inputs for local processors
   until the bin is three quarters full, except when the town runs short. */
static u32 pickup_rank(u32 good, u32 have, u32 qty, u32 size) {
    if (!good || qty < 256 || !size || size > 65535)
        return 0;
    u32 fill = smaller(size, qty);
    if (good <= BREAD && have >= 2 * 256) {
        u32 reserve = size * 3 / 4;
        if (fill <= reserve)
            return 0;
        fill -= reserve;
        size -= reserve;
    }
    u32 urgency = have < 256 ? 32 : have < 2 * 256 ? 24 : have < 5 * 256 ? 12 : 0;
    return 1 + 95 * fill / size + urgency;
}
EXPORT iptr cart_priority(void *def, u32 good, u32 have, u32 qty) {
    return pickup_rank(good, have, qty, control(def, 0x188, 0));
}
EXPORT iptr cart_good(void *def, void *job) {
    u32 id = control(def, 0x88, 0);
    if (id == 1054 && ready(job, SAND, word(job, 0x2e)) >= 256)
        return SAND;
    if (is_coop(id))
        return offer(job, POULTRY) >= 256 ? POULTRY : FRESH_EGGS;
    u32 food = prepared_good(id);
    if (food)
        return food;
    Yields y = yields(id);
    if (y.second && offer_lots(job, id, y.second))
        return y.second;
    if (y.first && offer_lots(job, id, y.first))
        return y.first;
    return control(def, 0x160, 0);
}
static int secondary(u32 id, u32 good) {
    Yields y = yields(id);
    return good && (good == y.first || good == y.second);
}
EXPORT iptr workshop_available(void *job, uptr good, uptr b, uptr c) {
    (void)b;
    (void)c;
    u32 id = producer_id(job);
    if (id == 1054 && good == SAND)
        return ready(job, SAND, word(job, 0x2e));
    if (is_coop(id))
        return offer(job, (u32)good);
    u32 food = prepared_good(id);
    if (food)
        return good == food ? ready(job, food, word(job, 0x28)) : 0;
    if (secondary(id, (u32)good))
        return offer_lots(job, id, (u32)good);
    if (yields(id).first && word(job, 0x2a))
        return 0;
    u32 n = word(job, 0x28);
    return n - smaller(n, word(job, 0x2a));
}
EXPORT iptr workshop_reserve(void *job, uptr good, uptr qty, uptr flags) {
    (void)flags;
    u32 n = smaller((u32)workshop_available(job, good, 0, 0), (u32)qty);
    if (n)
        *(u16 *)((u8 *)job + 0x2a) += (u16)n;
    return n;
}
EXPORT iptr farm_pickup(void *job, uptr good, uptr requested, uptr flags) {
    u32 id = producer_id(job);
    if (id == 1054 && good == SAND) {
        u32 n = smaller((u32)requested, word(job, 0x2e));
        *(u16 *)((u8 *)job + 0x2e) -= (u16)n;
        return n;
    }
    if (is_coop(id))
        return collect_coop(job, (u32)good, (u32)requested);
    if (secondary(id, (u32)good))
        return take_lots(job, id, (u32)good, ready(job, (u32)good, (u32)requested));
    if (prepared_good(id) && prepared_good(id) != good)
        return 0;
    void *table = ptr(job, 0);
    uptr base = (uptr)ptr(table, 0xf0) - 0xae30;
    return ((Method)(base + ((uptr)table - base == 0xf6df8 ? 0x77900 : 0x7f940)))(job, good,
                                                                                  requested, flags);
}
static void consume(void *city, u32 g, u32 amount) {
    *stock(city, g) -= amount;
    if (g < ONIONS)
        *(u16 *)((u8 *)city + 0x480 + 12 * g) += (u16)amount;
}
#include "livestock.h"
EXPORT iptr farm_tick(void *job, uptr now, uptr b, uptr c) {
    uptr base = (uptr)ptr(job, 0) - 0xf8428;
    u32 before = word(job, 0x28);
    iptr result = ((Method)(base + 0x7f580))(job, now, b, c);
    u32 after = word(job, 0x28);
    if (after > before) {
        u32 id = producer_id(job);
        u32 delta = after-before;
        if (id==820 || id==827) {
            u16 *bin=lots(job,id);
            u32 gathered=(*bin & 127) + delta;
            if (id==827)
                *bin=(u16)((*bin & ~127u) | (gathered & 127));
            else
                produce_lots(job,id,delta);
            if (gathered >= 128 && (*bin >> (id==827 ? 7 : 11)))
                herd_bonus(job,id,gathered/128,control(ptr(job,0x20),0x188,0));
        } else
            produce_lots(job,id,delta);
    }
    return result;
}
static u32 surplus(void *city, u32 g) {
    u32 n = *stock(city, g);
    return n - smaller(n, reserve(g));
}
static u32 room(void *city, u32 g) {
    u32 limit = capacity(city);
    return limit - smaller(limit, *stock(city, g));
}
/* The ship sends the product ID through the regular simulation command.
   Only the city endpoint knows where the extra bins live. Keep the original
   statistics updates for ordinary goods and never index them with a Plus ID. */
static Method city_method(void *city, u32 rva) {
    return (Method)((uptr)ptr(city, 0) - 0xfc678 + rva);
}
EXPORT iptr trade_set(void *city, u32 mode, u32 g, uptr value) {
    if (mode <= 1 && g >= ONIONS)
        return 0;
    return city_method(city, 0xb50c0)(city, mode, g, value);
}
EXPORT iptr trade_get(void *city, u32 mode, u32 g, uptr flags) {
    if (g < ONIONS || (mode > 1 && mode != 7))
        return city_method(city, 0xb5000)(city, mode, g, flags);
    if (mode == 7) /* No native production counter for an extra bin. */
        return 0;
    if (!valid_cargo_id(g))
        return -1;
    /* Warehouse upgrades extend both lists. Respect the current lengths
       and reject a partial or invalid list during a town change. */
    u32 count = ((u8 *)city)[mode ? 0x1a8 : 0x118];
    if (count > (mode ? SELL_SLOTS : BUY_SLOTS))
        return -1;
    for (u32 i = 0; i < count; ++i)
        if (word(city, (mode ? 0x120 : 0x50) + 8 + 16 * i + 10) == g)
            return i;
    return -1;
}
EXPORT iptr cargo_amount(void *city, u32 g, uptr a, uptr b) {
    if (g < ONIONS)
        return city_method(city, 0xb4f20)(city, g, a, b);
    return valid_cargo_id(g) ? *stock(city, g) : 0;
}
EXPORT iptr cargo_receive(void *city, u32 g, u32 quantity, uptr flags) {
    if (g < ONIONS)
        return city_method(city, 0xb4f30)(city, g, quantity, flags);
    if (!valid_cargo_id(g))
        return 0;
    u32 actual = smaller(quantity, room(city, g));
    *stock(city, g) += actual;
    return actual;
}
EXPORT iptr cargo_send(void *city, u32 g, u32 quantity, uptr flags) {
    if (g < ONIONS)
        return city_method(city, 0xb4f80)(city, g, quantity, flags);
    if (!valid_cargo_id(g))
        return 0;
    u32 actual = smaller(quantity, *stock(city, g));
    *stock(city, g) -= actual;
    return actual;
}

/* The six ship buttons (122..127) list three traders and three warships
   in increasing size. Leave repairs and existing queues alone. */
typedef struct { u8 planks, nails; } Hull;
static Hull hull_bill(u32 action) {
    switch (action) {
#define HULL(id, p, n) case id: return (Hull){p, n};
#include "hulls.def"
#undef HULL
    default: return (Hull){0};
    }
}
static int hull_ready(void *city, Hull b) {
    return city && *stock(city, PLANKS) >= 256u * b.planks &&
           *stock(city, NAILS) >= 256u * b.nails;
}
static Method yard_method(void *yard, u32 rva) {
    return (Method)((uptr)ptr(yard, 0) - 0xf97c8 + rva);
}
EXPORT iptr can_launch(void *yard, u32 action, u32 guns, uptr flags) {
    void *city = ptr(yard, 0x18);
    return hull_ready(city, hull_bill(action)) &&
           yard_method(yard, 0x87380)(yard, action, guns, flags);
}
EXPORT iptr commission(void *yard, u32 action, u32 guns, uptr flags) {
    void *city = ptr(yard, 0x18);
    Hull bill = hull_bill(action);
    if (!hull_ready(city, bill))
        return 0;
    iptr order = yard_method(yard, 0x874f0)(yard, action, guns, flags);
    if (order) {
        *stock(city, PLANKS) -= 256u * bill.planks;
        *stock(city, NAILS) -= 256u * bill.nails;
    }
    return order;
}

#include "freight.h"
#include "port.h"

/* Loose oil and wine are packaged only on sale to another player. Rum,
   beer and preserved foods have already consumed barrels at production. */
static int loose_export(u32 g) { return g == LAMP_FUEL || g == WINE; }
EXPORT u32 export_limit(void *city, u32 good, u32 reserve) {
    u32 amount = control(city, 0x100, good);
    /* Anno still subtracts the published reserve from this value. */
    if (amount > reserve && valid_cargo_id(good) && rival_owner(city)) {
        u32 keep = rival_floor(city, good);
        if (keep > reserve)
            amount = amount > keep ? amount - (keep - reserve) : reserve;
    }
    if (!loose_export(good) || amount <= reserve)
        return amount;
    return reserve + smaller(amount - reserve, 4 * *stock(city, BARRELS));
}
EXPORT u32 load_export(void *city, u32 good, u32 amount, int foreign) {
    u32 taken = (u32)((Method)ptr(ptr(city, 0), 0x110))(city, good, amount, 0);
    if (foreign && loose_export(good))
        *stock(city, BARRELS) -= taken / 4;
    return taken;
}

#include "logistics.h"
#include "agriculture.h"
static u32 feed_hens(void *job, u32 grain) {
    u16 *eggs = coop_bin(job, FRESH_EGGS), *birds = coop_bin(job, POULTRY);
    u32 a = (COOP_LIMIT - smaller(*eggs, COOP_LIMIT)) / 2;
    u32 b = COOP_LIMIT - smaller(*birds, COOP_LIMIT);
    u32 feed = smaller(grain / 4, a > b ? a : b);
    *eggs += smaller(feed, a) * 2;
    *birds += smaller(feed, b);
    return feed * 4;
}

/* Average actual egg and poultry yield against the recipe in effect for
   each batch. Weight a new minute by 1/4, with no startup penalty. */
static void coop_sample(u8 *job, u32 produced, u32 target) {
    u32 percent = smaller(100, 100 * produced / target);
    u32 old = coop_efficiency(job);
    if (job[0x35] && job[0x35] <= 101) {
        u32 delta = (percent > old ? percent - old : old - percent);
        u32 step = (delta + 3) / 4;
        percent = percent > old ? old + step : old - step;
    }
    job[0x35] = (u8)(percent + 1);
}

/* This workshop has one native input and two extended products. Keep the
   mill's 500-unit dispatch and native in-flight reservations, but never run
   its output step. Only the worker can fill +2c. Nothing is withdrawn
   from the city a second time when the hens eat. */
static int coop_step(u8 *job, u16 now) {
    u16 last = word(job, 0xe);
    if ((u16)(now - last) < 500)
        return 0;
    last = (u16)(last + 500);
    *(u16 *)(job + 0xe) = last;
    void *city = ptr(job, 0x18);
    if (!job[0x34] || (job[0x10] & 0x30) || !city ||
        (word(job, 0x28) > COOP_LIMIT - 2 && word(job, 0x2e) >= COOP_LIMIT)) {
        /* No batch runs while blocked. Decay one percentage point per
           missed work step without consuming any of the saved cycle. */
        if (job[0x35] > 1 && job[0x35] <= 101)
            job[0x35]--;
        return 0;
    }
    // A coop does not run the mill history filter. Use its saved word
    // for a 60-tick cycle, independent of wrapping world timestamps.
    u16 *cycle = (u16 *)(job + 0x30);
    if ((++*cycle & 63) >= 60) {
        *cycle &= ~63u;
        u16 *bin = (u16 *)(job + 0x2c);
        u32 before = word(job, 0x28) + word(job, 0x2e);
        int straw = straw_bin(job) >= 32;
        u32 used = feed_hens(job, smaller(*bin, 128));
        *bin -= used;
        if (used == 128 && straw && feed_hens(job, 32))
            *cycle -= 32 << 6;
        u32 after = word(job, 0x28) + word(job, 0x2e);
        coop_sample(job, after - before, straw ? 120 : 96);
    }
    return !ptr(job, 0x38) && !ptr(job, 0x40);
}

/* One simulation minute is 60 work steps. Production, both ingredient
   quantities and the history bar use the same phase. Stock is measured
   in 1/256 tonnes. Rounding each step separately would inflate small
   recipes. The phase lives in the spare first byte of the job record. */
static u32 portion_step(u32 total, u32 phase) {
    return (phase + 1) * total / 60 - phase * total / 60;
}
static void run_recipe(u8 *job, u32 total, u32 batch, u32 count, const u16 *costs) {
    if (!total || !batch || count > 2)
        return;
    u32 phase = job[0x35] % 60;
    u32 output = portion_step(total, phase);
    u32 used[2];
    for (u32 j = 0; j < count; j++) {
        used[j] = portion_step(total * costs[j] / batch, phase);
        if (used[j] > word(job, 0x2c + 2 * j))
            return;
    }
    for (u32 j = 0; j < count; j++)
        *(u16 *)(job + 0x2c + 2 * j) -= (u16)used[j];
    *(u16 *)(job + 0x28) += (u16)output;
    *(u16 *)(job + 0x30) += (u16)(output * 8);
    job[0x35] = (u8)((phase + 1) % 60);
}
/* Anno checks staffing, local input stock and available output space
   before this point. It handles worker dispatch and status afterwards. */
EXPORT void workshop_batch(void *job, u32 count, const u16 *costs) {
    void *def = ptr(job, 0x20);
    u32 total = control(def, 0x198, 0);
    u8 phase = ((u8 *)job)[0x35];
    u32 used = 0;
    if (third_input(producer_id(job))) {
        used = portion_step(total / 4, phase % 60);
        if (!word(job, 0x36) || word(job, 0x36) < used)
            return;
    }
    run_recipe(job, total, control(def, 0x1c8, 0), count, costs);
    if (used && phase != ((u8 *)job)[0x35])
        *(u16 *)((u8 *)job + 0x36) -= (u16)used;
}

/* Soil extraction uses the same clock, paid staff, pause flags and
   local output counters as the coop. Either fraction may be discarded
   at capacity, so a full sand store cannot halt brick production. */
static void excavate(u8 *job, u32 id, u16 now) {
    u16 last = word(job, 0xe);
    if ((u16)(now - last) < 500)
        return;
    *(u16 *)(job + 0xe) = last + 500;
    u32 phase = job[0x35] % 60, potential = id == 1054 ? 768 : 512;
    int active = job[0x34] && !(job[0x10] & 0x30) && ptr(job, 0x18);
    u32 made = 0;
    for (u32 k = 0; active && k < (id == 1054 ? 2u : 1u); k++) {
        u16 *bin = (u16 *)(job + (k ? 0x2e : 0x28));
        u32 n = smaller(portion_step(k ? 256 : 512, phase), 1280 - smaller(1280, *bin));
        *bin += (u16)n;
        made += n;
    }
    /* No raw input. The first input word accumulates accepted output
       for this minute. Both counters are in the native workshop record. */
    u32 accepted = word(job, 0x2c) + made;
    job[0x35] = (u8)((phase + 1) % 60);
    *(u16 *)(job + 0x2c) = phase == 59 ? 0 : (u16)accepted;
    if (phase == 59 || !word(job, 0x30))
        *(u16 *)(job + 0x30) = (u16)smaller(100, 6000 * accepted / ((phase + 1) * potential));
}
EXPORT iptr workshop_tick(void *job, uptr now, uptr b, uptr c) {
    uptr base = (uptr)ptr(job, 0) - 0xf6df8;
    void *def = ptr(job, 0x20);
    u32 id = producer_id(job);
    if (id == 1054 || id == 1056) {
        excavate(job, id, (u16)now);
        return 0;
    }
    if (!is_coop(id)) {
        u32 before = word(job, 0x28);
        int search = third_input(id) && (u16)(now - word(job, 0xe)) >= 500;
        iptr result = ((Method)(base + 0x774b0))(job, now, b, c);
        if (search && def && !word(job, 0x36) && ((u8 *)job)[0x34] &&
            !(((u8 *)job)[0x10] & 0x30) && !ptr(job, 0x38) && !ptr(job, 0x40) &&
            ptr(job, 0x18) && *stock(ptr(job, 0x18), third_input(id)) >= 256 && call(def, 0x178, 0))
            ((Method)(base + 0x84500))(job, 0x33, call(def, 0x170, 0), now);
        if (id == 1018 && word(job, 0x28) > before)
            produce_lots(job, id, word(job, 0x28) - before);
        return result;
    }
    if (coop_step(job, (u16)now) &&
        (check_straw(job) || (int)((Method)(base + 0x779c0))(job, GRAIN, 0, 0) > 0)) {
        uptr worker = (uptr)call(def, 0x170, 0);
        ((Method)(base + 0x84500))(job, 0x33, worker, now);
    }
    return 0;
}

#include "retail.h"
static int crosses(u16 stamp, u32 period, u32 interval) {
    return (stamp & (period - 1)) < interval;
}
EXPORT u32 household_tick(u8 *h, u32 mask) {
    const u8 *n = ptr(h, 0x48);
    u32 pop = word(h, 0x52), minimum = 160;
    if (!n || n[2] > 16 || !pop)
        return minimum;
    for (u32 i = 0; i < n[2]; i++) {
        if (!eligible(n, i, mask))
            continue;
        u32 amount = portion(h, i) * 127 / 128;
        *(u16 *)(h + 0x54 + 2 * i) = (u16)amount;
        if (!staple(supplied(n, i)))
            minimum = smaller(minimum, amount * 1536 / (pop * rate(n, i)));
    }
    age_meals(h);
    int shopping_day = crosses(word(h, 0xe), BATCH_PERIOD, 2500);
    if (shopping_day)
        age_deliveries(h);
    Diet d = measure(h, mask);
    /* Revisit the market for missing preparations even if the basic
       ration is full. Avoid a new route search on every simulation step. */
    void *city = ptr(h, 0x18);
    if (shopping_day && city && d.rating >= 90 && !ptr(h, 0x28)) {
        for (u32 j = 0; j < DISHES; j++)
            if (can_shop(d, j) && surplus(city, recipes[j].ingredient) >= servings(h))
                return smaller(minimum, 101);
    }
    /* This return is the dispatch trigger alone. The stock buyer waits
       for 102/128 before leaving. Dispatch sooner for staple orders so a
       nearby stocked stand can keep up with decay during the walk. */
    return d.target && d.rating < 132 ? smaller(minimum, 101) : minimum;
}
#include "roads.h"
#include "agriculture_ai.h"
#include "prosperity.h"
EXPORT u32 city_tick(void *city, const u8 *prices, u32 climate, u32 level) {
    static const u8 sales[] = {26, 27, 28, 29, 30, 31, 32, 33, 34,          35,
                               36, 37, 38, 39, 40, 24, 25, 45, CHEESE_WHEEL};
    Accounts *book = accounts(city);
    /* Anno credits only whole coins after each tick. Keep food fractions
       in the saved ledger so 256 small orders pay exactly one tonne. */
    u32 income = 128 + (book->revenue & ~255u);
    book->revenue &= 255;
    book->climate = climate;
    manage_imports(city);
    for (u32 j = 0; j < sizeof(sales); j++) {
        u32 g = sales[j];
        const u8 *p = prices + 26 * g;
        u16 *sold = (u16 *)((u8 *)city + 0x47c + 12 * g);
        income += *sold * (word(p, 4 + 2 * climate) + word(p, 18 + 2 * level));
        *sold = 0;
    }
    if (crosses(word(city, 0xe), BATCH_PERIOD, 2000)) {
        plan_agriculture(city);
        for (u32 j = 0; j < PERISHABLE; j++) {
            book->previous[j] = book->current[j];
            book->current[j] = 0;
        }
        Waste w = forecast(city, climate);
        if (w.salt)
            consume(city, SALT, w.salt);
        for (u32 j = 0; j < PERISHABLE; j++)
            if (w.lost[j])
                consume(city, perishable[j].good, w.lost[j]);
    }
    civic_tick(city, income >> 8);
    return income;
}

typedef struct {
    u32 foods, amount, salt, dishes;
} Transit;
static Transit carried(void *h) {
    Transit t = {0};
    for (u32 i = 0; i < 4; i++) {
        void *worker = ptr(h, 0x28 + 8 * i);
        if (!worker)
            continue;
        void *type = (void *)call(worker, 0xf8, 0);
        int slots = type ? (int)call(type, 0x118, 0) : 0;
        for (int j = 0; j < slots; j++) {
            void *cargo = (void *)call(worker, 0x110, j);
            if (!cargo)
                continue;
            int units = (int)call(cargo, 0x10, 0);
            if (units <= 0)
                continue;
            u32 g = (u32)call(cargo, 8, 0);
            u32 meal = dish_index(g);
            if (meal != DISHES) {
                t.dishes |= BIT(meal);
                t.amount += (u32)units / MEAL_UNIT * MEAL_UNIT;
            }
            if (g == SALT)
                t.salt = 1;
            if (staple(g)) {
                t.foods |= food_bit(g);
                t.amount += (u32)units;
            }
        }
    }
    return t;
}
static u32 demand(Diet d, Transit t) {
    /* Native order point is 1/172.8 times the smoothed population-rate
       product. Use that point once for the whole basket. */
    u32 target = d.target * 5 / 864;
    u32 have = (d.total >> 4) + t.amount;
    return target > have ? target - have : 0;
}
/* A meal fills the same shortfall as raw food, even on repeat visits.
   A small tasting is still available for variety when already fed. */
static u32 meal_order(void *h, Diet d, Transit t, u32 j, u32 available) {
    if (!d.target || d.tier < recipes[j].tier || !servings(h) || (t.dishes & BIT(j)))
        return 0;
    u32 space = (MAX_MEALS - meals(history(h))) * MEAL_UNIT;
    u32 units = smaller(smaller(available, space), demand(d, t));
    if (units >= MEAL_UNIT)
        return units / MEAL_UNIT * MEAL_UNIT;
    return can_shop(d, j) && available >= servings(h) ? servings(h) : 0;
}
EXPORT int order(void *h, u32 g) {
    u32 j = dish_index(g);
    if (j != DISHES) {
        Diet d = measure(h, unlock_mask(h));
        void *city = ptr(h, 0x18);
        return city ? (int)meal_order(h, d, carried(h), j, surplus(city, g)) : 0;
    }
    if (!staple(g))
        return (int)original(h, 0x88a60)(h, g, 0, 0);
    Diet d = measure(h, unlock_mask(h));
    if (!(d.active & food_bit(g)))
        return 0;
    return (int)demand(d, carried(h));
}
EXPORT int choose(void *h, void *market, u32 *out) {
    u32 first = control(market, 0x148, 0);
    if (first == GRAIN || (first == GAME && control(market, 0x148, 1) == BEEF))
        return -1; /* Processing orders never generate a second retail order. */
    u32 kind = market_kind(market);
    if (kind >= RETAIL_KINDS)
        return (int)original(h, 0x88b10)(h, (uptr)market, (uptr)out, 0);
    if (!control(market, 0x190, 142))
        return -1;
    const u8 *n = ptr(h, 0x48);
    u32 mask = unlock_mask(h);
    Diet d = measure(h, mask);
    if (!d.target)
        return -1;
    Transit t = carried(h);
    u32 wanted = demand(d, t);
    int best = -1;
    u32 merit = 0;
    for (u32 j = 0; j < offer_count(kind); j++) {
        u32 g = market_offer(kind, j).good;
        if ((blocked_sales(market) & BIT(j)) || (g != SALT && !staple(g)))
            continue;
        u32 i = n[3 + g];
        if (i >= n[2] || supplied(n, i) != g || !eligible(n, i, mask))
            continue;
        int available = (int)call(market, 0x150, g);
        if (available <= 0)
            continue;
        int urgency;
        u32 priority;
        if (g == SALT) {
            if (t.salt)
                continue;
            urgency = (int)original(h, 0x88120)(h, (uptr)n, i, 0);
            priority = 0;
        } else {
            if (!wanted || (t.foods & food_bit(g)))
                continue;
            /* Both shopper routes require urgency >= 12. Leave a small
               buffer for walking, without increasing the order quantity. */
            urgency = (int)smaller(128, 144 - smaller(144, d.rating));
            /* Give underrepresented sources first pick, favour full loads
               and use the smallest recent quantity as the tiebreaker. */
            priority = 65536 - portion(h, i);
            if (!(d.served & food_bit(g)))
                priority += 131072;
            if ((u32)available >= wanted)
                priority += 65536;
        }
        if (urgency > best || (urgency == best && priority > merit)) {
            best = urgency;
            merit = priority;
            if (out)
                *out = g;
        }
    }
    /* Prefer a missing food group, then the regular staples. A household
       with no raw food can order a full serving of an existing dish. */
    if (!servings(h))
        return best;
    u32 groups = d.groups;
    for (u32 j = 0; j < DISHES; j++)
        if (t.dishes & BIT(j))
            groups |= recipes[j].groups;
    u32 missing = group_goal[next_tier(d)] & ~groups;
    u32 offset = (word(h, 10) + word(h, 12) + (word(h, 14) >> 11)) % DISHES;
    for (u32 k = 0; k < DISHES; k++) {
        u32 j = (offset + k) % DISHES;
        if (d.tier < recipes[j].tier || (t.dishes & BIT(j)))
            continue;
        u32 g = recipes[j].ingredient;
        if (!listed(market, kind, g))
            continue;
        u32 amount = meal_order(h, d, t, j, control(market, 0x150, g));
        if (!amount)
            continue;
        int needed = (missing & recipes[j].groups) != 0;
        int urgency = needed ? 26 : 13;
        if (amount >= MEAL_UNIT) {
            urgency = (int)smaller(128, 144 - smaller(132, d.rating));
            if (needed && urgency < 128)
                urgency++;
        } else if (best >= 12 && merit)
            continue;
        if (urgency <= best)
            continue;
        best = urgency;
        if (out)
            *out = g;
    }
    return best;
}
