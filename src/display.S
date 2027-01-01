/* ADS-V06 G10E. Place this section at the PHOTO callback.
 * No Flash or SYSP writes. o32 MIPS32r2, explicit delay slots.
 * The 0x802231c0 PHOTO entry still dispatches to the shared MOVIE routine.
 */
.set noreorder
.set noat
.text
photo:
    j 0x8021e070
    nop

/* Called in the factory detection timer for HDMI only. Keep the route fixed
 * throughout USB camera ownership. Let the next local poll process the edge. */
poll:
    lui $t0,0x806c
    lw $t0,0x3800($t0)
    bnez $t0,held
    nop
    j 0x802fbbc0
    nop
held:
    jr $ra
    nop

/* 801ef20c has already checked argc and executed s0 ^= 2 in its delay slot.
 * Use the OEM dual branch only for the registered HDMI object, with IDE2 ready. */
attach:
    lw $t0,0($s2)
    lui $t1,0x801e
    addiu $t1,$t1,0x3278
    bne $t0,$t1,normal
    lui $t2,0x8067
    lw $t2,0x6db8($t2)
    movn $s0,$zero,$t2
normal:
    j 0x801ee3ec
    nop

/* Prefer VIC 4 only when it is in the sink list. All other offers keep OEM ranking. */
offer:
    addiu $t2,$zero,4
    beq $a0,$t2,hd
    nop
    j 0x801e2e10
    nop
hd:
    j 0x801e2e54
    addiu $a1,$t0,96  /* fourth entry relative to the OEM mode table */

/* Run one DispSrv draw synchronously. Do not change the owner's selection
 * between calls. Keep all non-preview callbacks on the original path. */
dispatch:
    lui $t0,0x806b
    addiu $t0,$t0,-7156
    lw $t1,244($t0)
    addiu $t2,$zero,1
    bne $t1,$t2,ordinary
    lui $t1,0x806c
    lw $t1,-14720($t1)
    lui $t2,0x801e
    addiu $t2,$t2,0x3278
    bne $t1,$t2,ordinary
    lw $t1,232($t0)
    lui $t2,0x8022
    addiu $t3,$t2,-8080
    beq $t1,$t3,preview
    addiu $t3,$t2,0x31c0
    bne $t1,$t3,ordinary
    nop
preview:
    addiu $sp,$sp,-32
    sw $ra,28($sp)
    sw $t0,24($sp)
    sw $t1,20($sp)
    lw $t1,224($t0)
    sw $t1,16($sp)
    addiu $t1,$zero,2
    sw $t1,224($t0)
    addiu $t2,$t2,0x32c4  /* checked against mirror at build time */
    bal ordinary
    sw $t2,232($t0)
    lw $t0,24($sp)
    lw $t1,20($sp)
    lw $t2,16($sp)
    sw $t1,232($t0)
    sw $t2,224($t0)
    lw $ra,28($sp)
    jr $ra
    addiu $sp,$sp,32
ordinary:
    addiu $sp,$sp,-40
    j 0x802c6b28
    sw $fp,32($sp)

/* Full-frame pair. One source token is held across both synchronous scales.
 * Stock COLOR fill is unnecessary for full-frame destination rectangles.
 * No second queue wait, borrowed memory, or direct IDE register access. */
mirror:
    addiu $sp,$sp,-72
    sw $ra,68($sp)
    sw $s0,64($sp)
    sw $s1,60($sp)
    sw $s2,56($sp)
    move $s0,$a0
    lw $t0,8($s0)
    beqz $t0,fail
    lw $t0,28($s0)
    beqz $t0,fail
    lw $t0,32($s0)
    beqz $t0,fail
    lw $s1,12($s0)
    beqz $s1,fail
    lw $t1,44($s0)
    beqz $t1,fail
    lw $t2,52($s0)
    beqz $t2,fail
    lw $t2,64($s0)
    beqz $t2,fail
    addiu $a0,$sp,48
    jalr $t1
    addiu $a1,$zero,-1
    bnez $v0,fail
    lw $t1,48($sp)
    lw $t2,0($s1)
    sltiu $t3,$t1,6
    beqz $t3,fail
    sltu $t2,$t1,$t2
    beqz $t2,fail
    lw $s1,4($s1)
    beqz $s1,release_error
    addiu $t2,$zero,80
    mul $t2,$t1,$t2
    addu $s1,$s1,$t2
    lw $t0,4($s1)
    lw $t1,8($s1)
    sw $zero,16($sp)
    sw $zero,20($sp)
    sw $t0,24($sp)
    sw $t1,28($sp)
    sw $zero,32($sp)
    sw $zero,36($sp)
    move $s2,$zero
paint:
    lui $t3,0x806c
    lw $t2,0x3800($t3)
    lw $t3,0x3804($t3)
    movz $t3,$zero,$t2
    andi $t3,$t3,2
    bnez $t3,release_error
    sltiu $t3,$s2,8
    beqz $t3,release
    addu $t0,$s2,$s0
    lw $a2,28($t0)
    lw $t0,4($a2)
    lw $t1,8($a2)
    sw $t0,40($sp)
    sw $t1,44($sp)
    move $a0,$s1
    addiu $a1,$sp,16
    jal 0x802f761c
    addiu $a3,$sp,32
    beqz $v0,paint
    addiu $s2,$s2,4
release_error:
    addiu $s2,$zero,-1
release:
    lw $t0,52($s0)
    jalr $t0
    lw $a0,48($sp)
    bltz $s2,fail
    lw $t0,64($s0)
    jalr $t0
    addiu $a0,$zero,1
    b finish
    nop
fail:
    addiu $v0,$zero,-1
finish:
    lw $ra,68($sp)
    lw $s0,64($sp)
    lw $s1,60($sp)
    lw $s2,56($sp)
    jr $ra
    addiu $sp,$sp,72

/* Camera and photo mode must use the software draw path whenever the
 * primary output is the LCD, including a cable present at boot. */
external:
    lui $v0,0x806c
    lw $v0,-14724($v0)
    lui $v1,0x801e
    addiu $v1,$v1,0x1aa0
    xor $v0,$v0,$v1
    jr $ra
    sltu $v0,$zero,$v0

/* Keep the idle checks, USB ID and rate choices. The last word now
 * also reports the DispSrv secondary layout, not HDMI signal lock. */
.section .reply,"ax"
reject:                     /* rate.S rejection jump at 0x805b1740 */
    .org 0x805b2a48-0x805b1740
    bnez $t2,reject
    lui $t3,0x805f
    beqz $s7,query
    addiu $t0,$zero,60
    beq $s7,$t0,apply
    addiu $t0,$zero,80
    beq $s7,$t0,apply
    addiu $t0,$zero,100
    bne $s7,$t0,reject
apply:
    sll $t0,$s7,10
    sw $t0,0x32d0($t3)
query:
    lw $t0,0x32d0($t3)
    lui $t2,0x806b
    lbu $t2,-6912($t2)
    lui $t3,0xb090
    sw $t0,0x4e74($t1)
    j 0x805b0ff8
    nop
