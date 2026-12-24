# Rebuild only when a rule or test changes. Keep the two fixtures independent.
OUT := target/lab/bin
CFLAGS := -O2 -std=c11 -fno-strict-aliasing -MMD -MP
all: $(OUT)/fast $(OUT)/test_household
$(OUT)/fast: dev/fast.c
$(OUT)/test_household: native/test_household.c
$(OUT)/fast $(OUT)/test_household: dev/Makefile
	mkdir -p $(OUT)
	$(CC) $(CFLAGS) $(firstword $(filter %.c,$^)) -o $@
-include $(wildcard $(OUT)/*.d)
