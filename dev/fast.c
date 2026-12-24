/* Accelerated, isolated Plus rules. No Anno executable, map or save data. */
#define _POSIX_C_SOURCE 200809L
#include <time.h>
#define main existing_suite
#include "../native/test_household.c"
#undef main

enum { HOMES = 400, SECONDS = 3600 };
static _Alignas(8) u8 houses[HOMES][sizeof house], towns[3][sizeof city];

static unsigned long long mix(unsigned long long h, u32 v) {
    return (h ^ v) * 1099511628211ULL;
}

/* A cart departs every minute. Travel takes one simulation second. Stop
   charcoal twice, allowing both consumers to restart from local inputs. */
static unsigned long long simulate(u32 batch) {
    _Alignas(8) u8 pit[72] = {0}, jobs[2][72] = {{0}};
    *(void **)(pit + 0x18) = city;
    pit[0x34] = 1;
    const u16 costs[2][2] = {{12, 3}, {6, 3}};
    const u32 raw[] = {512, 256}, product[] = {1024, 256};
    u32 transit[2] = {0}, consumed[2] = {0}, delivered[2] = {0}, running[2] = {0};
    unsigned long long h = 14695981039346656037ULL;
    home(0);
    give(FISH, 3072);
    for (u32 j = 0; j < HOMES; j++)
        memcpy(houses[j], house, sizeof house);
    for (u32 j = 0; j < 3; j++) {
        memcpy(towns[j], city, sizeof city);
        *stock(towns[j], WOOD) = (10 + 15 * j) * 256;
    }
    for (u32 base = 0; base < SECONDS; base += batch) {
        for (u32 s = base + 1; s <= smaller(base + batch, SECONDS); s++) {
            excavate(pit, 1054, (u16)(s * 500));
            for (u32 i = 0; i < 2; i++) {
                u8 *job = jobs[i];
                u32 bin = i ? 0x2e : 0x28;
                if (transit[i]) {
                    set16(job, 0x2c, word(job, 0x2c) + transit[i]);
                    transit[i] = 0;
                    if (s != 601 && s != 2401)
                        set16(job, 0x2e, 128);
                }
                u32 before = word(job, 0x2c);
                run_recipe(job, product[i], i ? 6 : 24, 2, costs[i]);
                consumed[i] += before - word(job, 0x2c);
                running[i] += before != word(job, 0x2c);
                if (!(s % 60)) {
                    assert(word(pit, bin) == raw[i]);
                    transit[i] = word(pit, bin);
                    set16(pit, bin, 0);
                    delivered[i] += word(job, 0x28);
                    set16(job, 0x28, 0);
                    set16(job, 0x30, 0);
                    assert(!word(job, 0x2e));
                }
                assert(raw[i] * s / 60 == word(pit, bin) + transit[i] + word(job, 0x2c) +
                                           consumed[i]);
                assert(consumed[i] == raw[i] * running[i] / 60);
                assert(delivered[i] + word(job, 0x28) == product[i] * running[i] / 60);
                h = mix(mix(mix(h, consumed[i]), delivered[i]), word(job, 0x28));
            }
            if (s % 5 == 0) {
                for (u32 j = 0; j < HOMES; j++) {
                    u8 *home = houses[j];
                    set16(home, 14, (u16)(s * 500));
                    if ((s / 5 + j) % 12 == 0 && (s < 600 || s >= 1800 || j % 2))
                        set16(home, 0x54 + 2 * needs[3 + FISH], 3072);
                    h = mix(h, household_tick(home, 31));
                    h = mix(h, measure(home, 31).rating);
                }
            }
            if (s % 15 == 0) {
                for (u32 j = 0; j < 3; j++) {
                    u8 *town = towns[j];
                    *stock(town, GAME) = ((j + s / 60) % 3) * 2048;
                    u32 next = next_industry(town, BIT(5), 0);
                    if (next)
                        defer_workshop(town, next);
                    h = mix(mix(h, next), relief_bid(town, 0xffff, 0));
                }
            }
        }
    }
    for (u32 i = 0; i < 2; i++) {
        assert(running[i] == SECONDS - 180);
        assert(delivered[i] == 57 * product[i]);
    }
    return h;
}

int main(void) {
    const u32 batches[] = {1, 4, 16, 32, 64};
    unsigned long long expected = 0;
    for (u32 i = 0; i < 5; i++) {
        struct timespec begin, end;
        clock_gettime(CLOCK_MONOTONIC, &begin);
        unsigned long long h = simulate(batches[i]);
        clock_gettime(CLOCK_MONOTONIC, &end);
        double wall = end.tv_sec - begin.tv_sec + (end.tv_nsec - begin.tv_nsec) / 1e9;
        printf("Batch %2u | %d simulated seconds in %.4f s | %.0f sim s/s | %016llx\n",
               batches[i], SECONDS, wall, SECONDS / wall, h);
        if (!i)
            expected = h;
        assert(expected == h);
    }
    puts("400 homes, 3 rival planners, 2 fuel outages, 228 t bricks and 57 t glass per run");
    return 0;
}
