/* ADS-V06 preview only. Retain the original still size and QuickView.
 * Sections replace complete, fixed-size spans at the addresses below.
 * Local branches and absolute JALs only. No unresolved relocations. */
.set noreorder
.set noat

/* 802238a4..8022392b in PhotoExe_OnOpen, after GetRatio.
 * Reuse space from duplicate size diagnostics. The LCD, buffer, image
 * and final device width messages following the conversion stay intact. */
.section .preview,"ax"
    lui $t0,0x8066
    lw $t0,-0x596c($t0)           /* user size slot 2, 8065a694 */
    xori $t1,$s3,864
    or $t0,$t0,$t1
    xori $t1,$s4,480
    or $t0,$t0,$t1
    xori $t1,$s5,16
    or $t0,$t0,$t1
    xori $t1,$s6,9
    or $t0,$t0,$t1
    xori $t1,$v0,4
    or $t0,$t0,$t1
    addiu $t1,$zero,6
    movz $v0,$t1,$t0
    sw $v0,0xe0($fp)
    lui $v1,0x805f
    addiu $v1,$v1,-0x1d64
    sll $t0,$v0,3
    addu $v1,$v1,$t0
    lw $t0,0($v1)
    lw $t1,4($v1)
    sw $t0,0x5c($fp)
    sw $t1,0x60($fp)
    move $a2,$v0
    lui $a1,0x8053
    addiu $a1,$a1,-0x7f78
    jal 0x8007f82c
    addiu $a0,$s2,-0x7f8c
    .org 0x88

/* 802239e8 and 80223ad8. The original first comparison was size==5.
 * The unmodified second comparison (size==12) stays in place. */
.section .window,"ax"
    lw $v0,0xe0($fp)
    nop
    addiu $v1,$zero,6

/* 8020ae18..8020ae93. Reapply PHOTO ratio event after OnSize.
 * Size 5 is always wide. Size 0 follows an already wide primary PHOTO
 * configuration only. Do not select wide just because a display is wide. */
.section .ratio,"ax"
    lui $v0,0x8066
    lw $v0,-0x596c($v0)
    addiu $a3,$zero,6
    addiu $v1,$zero,5
    beq $v0,$v1,send
    lui $t0,0x801e
    lw $t1,-0x7820($t0)          /* device width */
    xori $t1,$t1,864
    or $v0,$v0,$t1
    lw $t1,-0x781c($t0)
    xori $t1,$t1,480
    or $v0,$v0,$t1
    lw $t1,-0x7800($t0)          /* image aspect, not panel aspect */
    xori $t1,$t1,16
    or $v0,$v0,$t1
    lw $t1,-0x77fc($t0)
    xori $t1,$t1,9
    or $v0,$v0,$t1
    addiu $t1,$zero,4
    movn $a3,$t1,$v0
send:
    lui $a0,0x805f
    addiu $a0,$a0,-0x1aa4
    lui $a1,0x400
    ori $a1,$a1,0x22e
    addiu $sp,$sp,-0x18
    sw $ra,0x14($sp)
    jal 0x80294a24
    addiu $a2,$zero,1
    lw $ra,0x14($sp)
    jr $ra
    addiu $sp,$sp,0x18
    .org 0x7c
