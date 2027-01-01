/* Length and vendor direction checked before any FIFO access.
 * No OUT stage. Preserve stock handling outside our request range. */
.set noreorder
.set noat
.globl setup_gate
setup_gate:
    addiu $t0,$s0,-0xd0
    sltiu $t1,$t0,8
    beqz $t1,stock
    addiu $t1,$zero,-64
    bne $v0,$t1,reject
    addiu $t1,$zero,12
    bne $s4,$t1,reject
    sw $zero,0x24($fp)
    lui $v0,%hi(control)
    j 0x8031bd74
    addiu $v0,$v0,%lo(control)
stock:
    bltz $v0,forward_in
    nop
    j 0x8031ba8c
    nop
forward_in:
    j 0x8031bc68
    nop
reject:
    j 0x8031bbb0
    sw $zero,0x24($fp)
