"""Run the actual planner body inside a local x86-64 ABI test wrapper."""

import ctypes as c
from pathlib import Path
import struct
import subprocess
import tempfile

source = Path(__file__).with_name("ai.S").read_text()
body = source[source.index("movzx eax") : source.index("ready:")]
with tempfile.TemporaryDirectory() as work:
    asm = Path(work) / "fixture.s"
    asm.write_text(
        """
.intel_syntax noprefix
.text
.global plan
plan:
push r12
push r13
push r15
mov r13,rsi
mov r12d,edx
lea r15d,[rdx+3]
mov edx,60
"""
        + body
        + """
jmp ready
missing:
mov ecx,-1
ready:
cmp edx,60
je good
ud2
good:
mov eax,ecx
pop r15
pop r13
pop r12
ret
.section .note.GNU-stack,"",@progbits
"""
    )
    so = Path(work) / "fixture.so"
    subprocess.run(["cc", "-shared", "-nostdlib", asm, "-o", so], check=True)
    plan = c.CDLL(str(so)).plan
    needs, city = c.create_string_buffer(0x120), c.create_string_buffer(0x780)
    needs[2] = 4
    for i, g in enumerate([26, 40, 28, 31]):
        needs[g + 3] = i
        struct.pack_into("<BxH", needs, 0x64 + 4 * i, g, 40)

    def targets():
        return plan(needs, city, 26), plan(needs, city, 40)

    def stock(good, tons):
        struct.pack_into("<I", city, 0x478 + 12 * good, 256 * tons)

    assert plan(needs, city, 28) == 40
    stock(54, 2)
    assert plan(needs, city, 28) == 60
    stock(55, 2)
    assert plan(needs, city, 28) == 40
    assert targets() == (20, 40)
    stock(24, 20)
    assert targets() == (10, 40)
    stock(29, 2)
    assert targets() == (10, 10)
    stock(24, 0)
    assert targets() == (20, 20)
    stock(29, 0)
    stock(40, 4)
    assert targets() == (30, 10)
    stock(40, 6)
    assert targets() == (30, 10)
    stock(26, 10)
    assert targets() == (10, 30)
    stock(24, 4)
    assert targets() == (5, 15)
    assert plan(needs, city, 28) == plan(needs, city, 31) == 60
    stock(28, 3)
    stock(31, 2)
    assert plan(needs, city, 28) == plan(needs, city, 31) == 40
    for index in (0, 3, 4, 255):
        needs[43] = index
        assert plan(needs, city, 40) == -1
    print("Both AI planners share the tested demand routine.")
