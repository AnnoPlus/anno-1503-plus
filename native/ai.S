/* AI demand loop. R13 = city, R12D = good, RDI = tier needs, R15 = good+3.
   EDX holds resident count throughout. Use only volatile scratch registers.
   The builder fixes the two continuation addresses before embedding. */
.intel_syntax noprefix
.text
movzx eax, byte ptr [r15+rdi]
movzx ecx, byte ptr [rdi+2]
cmp ecx, 16
ja missing
cmp eax, ecx
jae missing
cmp byte ptr [rdi+rax*4+0x64],r12b
jne missing
movzx ecx, word ptr [rdi+rax*4+0x66]
/* Allow for preservation and cooking beyond household salt/spice demand.
   Only raise an existing unlocked need. Never create demand for a locked good. */
cmp r12d,28
je salt
cmp r12d,31
je spices
cmp r12d,26
je planner
cmp r12d,40
je planner
jmp ready
salt:
cmp dword ptr [r13+0x478+12*28],768
jae ready
cmp dword ptr [r13+0x478+12*26],1024
jae batch
cmp dword ptr [r13+0x478+12*54],512
jb ready
cmp dword ptr [r13+0x478+12*55],512
jae ready
jmp batch
spices:
cmp dword ptr [r13+0x478+12*31],512
jae ready
mov r8d,[r13+0x478+12*24]
add r8d,[r13+0x478+12*45]
cmp r8d,1024
jb ready
batch:
mov eax,ecx
shr eax,1
add ecx,eax
jmp ready
planner:
/* A dry tavern needs the potato farms even when hunts cover the
   whole ration. Reserve the full farm target until either bin recovers.
   This changes planning only. No goods are consumed or created here. */
cmp r12d,40
jne staples
cmp dword ptr [r13+0x478+12*29],512
jae staples
cmp dword ptr [r13+0x478+12*40],1024
jb ready
staples:
/* The stock planner considers consumer IDs 26..40. Divide a single
   appetite between its fish and potato targets. Favour the scarce one.
   A surplus of game, beef or bread reduces both targets further. */
mov r8d,[r13+0x478+12*26]
mov r9d,[r13+0x478+12*40]
cmp r12d,26
je compare
xchg r8d,r9d
compare:
mov eax,ecx
shr ecx,1
shr eax,2
sub r8d,r9d
cmp r8d,512
jle scarce
sub ecx,eax
jmp other
scarce:
cmp r8d,-512
jge other
add ecx,eax
other:
mov r10d,[r13+0x478+12*24]
add r10d,[r13+0x478+12*45]
add r10d,[r13+0x478+12*25]
cmp r10d,1024
jb ready
shr ecx,1
ready:
lea r11,[rip+0x11223344]
jmp r11
missing:
lea r11,[rip+0x55667711]
jmp r11
