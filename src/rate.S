/* ADS-V06. Called from the existing control() after setup checks,
 * disarm and initializing the 12-byte invalid reply. s4 = req,
 * s6 = value, s7 = index. No code changes to the streaming thread. */
.set noreorder
.set noat
.section .gate,"ax"
    addiu $t0,$zero,0xd1
    beq $s4,$t0,rate
    addiu $t0,$zero,0x3952
    j 0x805b0944                 /* other requests use original idle() */
    nop
rate:
    bne $s6,$t0,reject
    lui $t1,0x806c
    lw $t2,0x3800($t1)
    addiu $t2,$t2,-1
    sltiu $t2,$t2,2
    beqz $t2,reject
    lw $t2,0x3544($t1)
    j 0x805b2a28
    lw $t3,0x3804($t1)
reject:
    j 0x805b0764
    nop
.section .select,"ax"
    or $t2,$t2,$t3
    lw $t3,0x4cf4($t1)
    or $t2,$t2,$t3
    lw $t3,0x4cf8($t1)
    or $t2,$t2,$t3
    lui $t3,0x805b
    lw $t3,0x1014($t3)
    or $t2,$t2,$t3
    /* Fall through to .reply in display.S. */
