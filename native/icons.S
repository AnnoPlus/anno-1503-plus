/* Inventory helper bodies. RAX points to the game's 143 icon triples.
   The caller fills the name and advances the text record independently. */
.intel_syntax noprefix
.text
.global register_item
register_item:
cmp esi,54
jae additional
mov [rax+rcx*4+4],r12d
inc ebx
inc r12d
mov [rax+rcx*4+8],r15d
inc r15d
mov [rax+rcx*4],esi
ret
additional:
lea r8d,[rsi-54]
cmp esi,90
jb contiguous
sub r8d,14
contiguous:
lea ecx,[r8+r8*2]
add ecx,345
mov [rax+rcx*4],esi
mov r10,rax
mov r11d,53
find_food:
cmp dword ptr [r10],26
je assign
add r10,12
dec r11d
jnz find_food
ret
assign:
add r8d,15
mov r11d,[r10+4]
add r11d,r8d
mov [rax+rcx*4+4],r11d
add r8d,[r10+8]
mov [rax+rcx*4+8],r8d
ret
