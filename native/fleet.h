#pragma once
#include "naval.h"
/* Last three bytes of the aligned word containing the route restore flag.
   SCHIFF's 16-byte header has spare bytes 2,3,11. A tagged zero matters:
   loading an empty magazine must never reissue the starting allowance. */
typedef struct { u8 shots, meals, repairs; } Magazine;
static inline Magazine *magazine(void *ship) { return (Magazine *)((u8 *)ship + 0x2b9); }
static int fleet_owner(void *owner) {
    if (!owner)
        return 0;
    u32 seat = *(u32 *)((u8 *)owner + 8);
    return seat <= 3 || manual_seat(seat);
}
/* Only the assignment travels with the hull. Reacquire targets from
   the current owner list, even after a load or a loss at sea. */
enum { INDEPENDENT, CONVOY, GUARD, WITHDRAW };
static u8 *assignment(void *ship) { return (u8 *)ship + 0x2bc; }
static void *nearby_port(void *ship, int leaving) {
    void *world = ptr(ship, 0x20), *owner = ptr(ship, 0x270);
    if (!world || !owner)
        return 0;
    u32 count = *(u32 *)((u8 *)world + 0x6e40);
    if (count > 255)
        return 0;
    int x = (int)*(float *)((u8 *)ship + 0x28), z = (int)*(float *)((u8 *)ship + 0x30);
    for (u32 j = 0; j < count; j++) {
        void *island = ptr(world, 0x6648 + j * 8);
        void *city = island ? ptr(island, 104) : 0;
        if (!city || (ptr(city, 0x28) != owner && (leaving || treaty(owner,ptr(city,0x28)) != 1)))
            continue;
        void **h = ptr(city, 0x310), **end = ptr(city, 0x318);
        if (!town_list(h, end, 1024))
            continue;
        for (; h != end; h++) {
            if (!*h || ptr(*h, 0x18) != city)
                continue;
            int dx = x - word(*h, 10), dz = z - word(*h, 12);
            if ((u32)(dx + 12) > 24 || (u32)(dz + 12) > 24 || dx*dx + dz*dz > 144)
                continue;
            if (leaving && dx * *(float *)((u8 *)ship + 0x34) +
                           dz * *(float *)((u8 *)ship + 0x3c) <= 0)
                continue;
            void *def = ptr(*h, 0x20);
            u32 id = def ? control(def, 0x88, 0) : 0;
            if (id == 1302 || id == 1304 || id == 1306)
                return city;
        }
    }
    return 0;
}
static int available(void *city, u32 good) {
    return *stock(city, good) >= 256 + port_limit(city, good, KEEP);
}
static int take_pair(void *city, u32 a, u32 b) {
    if (!city || !available(city, a) || !available(city, b))
        return 0;
    *stock(city, a) -= 256;
    *stock(city, b) -= 256;
    return 1;
}
static void victual(void *ship, u32 intervals, int moving) {
    if (!((u8 *)ship)[0xce] || !fleet_owner(ptr(ship, 0x270)))
        return;
    Magazine *m = magazine(ship);
    if (moving)
        m->meals -= smaller(m->meals, intervals);
    if (m->shots > 8 && m->meals > 8)
        return;
    void *city = nearby_port(ship, 0);
    if (!city)
        return;
    if (m->shots <= 8 && take_pair(city, IRON, CHARCOAL))
        m->shots += 24;
    if (m->meals <= 8) {
        const u8 food[] = {SALTED_FISH, SMOKED_MEAT, DRIED_FRUIT, BREAD};
        for (u32 j = 0; j < sizeof(food); j++)
            if (available(city, food[j])) {
                *stock(city, food[j]) -= 256;
                m->meals += 24;
                break;
            }
    }
}
int consume_salvo(void *ship) {
    if (!fleet_owner(ptr(ship, 0x270)))
        return 1;
    Magazine *m = magazine(ship);
    if (!m->meals || !m->shots)
        return 0;
    m->shots--;
    return 1;
}
int repair_hull(void *ship, u32 increment) {
    if (fleet_owner(ptr(ship, 0x270))) {
        Magazine *m = magazine(ship);
        if (!m->repairs) {
            if (!take_pair(nearby_port(ship, 0), PLANKS, NAILS))
                return 0;
            m->repairs = 5;
        }
        m->repairs--;
    }
    *(u16 *)((u8 *)ship + 0xc0) += (u16)increment;
    call(ship, 0x148, 0);
    return 1;
}
#ifdef _WIN32
/* No registers live across the native object factory except nonvolatiles.
   Branch out through Anno's original exit on shortage, leaving move orders legal. */
__asm__(".text\n"
        ".globl fleet_init,fleet_read,fleet_write,broadside,careen\n"
        "fleet_init:\nmovl $0x00101800,0x2b8(%rdi)\nmovb $0,0x2bc(%rdi)\nretq\n"
        "fleet_read:\nmovb %al,0x296(%rcx)\n"
        "movw $0x1018,0x2b9(%rcx)\nmovb $0,0x2bb(%rcx)\n"
        "movb $0,0x2bc(%rcx)\nmovzbl 11(%rdi),%eax\nsubb $0x70,%al\ncmpb $31,%al\nja 1f\n"
        "movl %eax,%r10d\nandb $7,%al\ncmpb $4,%al\nja 1f\n"
        "cmpb $32,2(%rdi)\nja 1f\ncmpb $32,3(%rdi)\nja 1f\n"
        "shrl $3,%r10d\nmovb %r10b,0x2bc(%rcx)\nmovb %al,0x2bb(%rcx)\nmovw 2(%rdi),%ax\nmovw %ax,0x2b9(%rcx)\n1:retq\n"
        "fleet_write:\nmovw 0x2b9(%rdi),%ax\nmovw %ax,2(%rbx)\n"
        "movb 0x2bc(%rdi),%al\nshlb $3,%al\norb 0x2bb(%rdi),%al\naddb $0x70,%al\nmovb %al,11(%rbx)\n"
        "movl 0x290(%rdi),%eax\nretq\n"
        ".seh_proc broadside\nbroadside:\nsubq $40,%rsp\n.seh_stackalloc 40\n.seh_endprologue\n"
        "movq 0x1c58(%rbp),%r13\nmovq %rdi,%rcx\ncallq consume_salvo\n"
        "addq $40,%rsp\nretq\n.seh_endproc\n"
        ".seh_proc careen\ncareen:\nsubq $40,%rsp\n.seh_stackalloc 40\n.seh_endprologue\n"
        "callq repair_hull\nmovq %rbx,%rcx\naddq $40,%rsp\nretq\n.seh_endproc\n"
        ".section .drectve,\"yn\"\n.ascii \" -export:fleet_init -export:fleet_read -export:fleet_write -export:broadside -export:careen\"\n.text\n");
#endif
