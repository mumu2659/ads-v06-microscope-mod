/* ADS-V06. Install only on successful MSC open. Both stock vendor slots
 * were null in this mode. Preserve any prior handler and the open flag. */
.set noreorder
.set noat
.section .bind,"ax"
.globl bind
bind:
    lui $t0,0x8067
    lw $t1,0x7410($t0)
    lw $t2,0x7414($t0)
    or $t1,$t1,$t2
    bnez $t1,opened
    lui $t3,%hi(back)
    addiu $t3,$t3,%lo(back)
    sw $t3,0x7410($t0)
opened:
    addiu $v0,$zero,1
    j 0x803128bc
    sw $v0,0x3544($s7)

/* Fixed vendor OUT, no data stage. Dispatch chooses EP0 success (1)
 * or stall (2) from 80677424 after this callback returns. */
.section .back,"ax"
.globl back
back:
    lui $t0,0x8067
    lw $t1,0x7470($t0)
    lui $t2,0x3652
    ori $t2,$t2,0xd840
    bne $t1,$t2,deny
    lw $t1,0x7474($t0)
    addiu $t2,$zero,0x4350
    bne $t1,$t2,deny
    lui $t3,0x806c
    lw $t1,0x3544($t3)
    addiu $t2,$zero,1
    bne $t1,$t2,deny
    lw $t1,0x3558($t3)
    bne $t1,$t2,deny
    lui $t3,0x805f
    lw $t1,-5588($t3)
    addiu $t3,$zero,7
    bne $t1,$t3,deny
    sw $t2,0x7424($t0)
    j 0x801d252c
    sw $zero,0x7410($t0)
deny:
    addiu $t2,$zero,2
    jr $ra
    sw $t2,0x7424($t0)
