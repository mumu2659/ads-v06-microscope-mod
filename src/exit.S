/* Tail-call the original each time. O32 frame includes caller argument space. */
.set noreorder
.macro cleanup name, target, drain=0
.globl \name
\name:
    addiu $sp,$sp,-24
    sw $ra,20($sp)
    jal off
    move $a0,$zero
    lw $ra,20($sp)
.if \drain
    move $a0,$zero
.endif
    j \target
    addiu $sp,$sp,24
.endm
cleanup stopping, 0x8007119c
cleanup drain, 0x8031975c, 1
cleanup closed, 0x8007170c
