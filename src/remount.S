/* ADS-V06. Restore capture geometry and reopen local storage after eject. */
.set noreorder
.set noat
/* After refreshing the display, report the stock capture ratio for size
 * zero to 12340007. Preserve all other size and event combinations. */
.section .still,"ax"
    lui $t0,0x8066
    lw $t0,-0x596c($t0)
    xori $t1,$a0,6
    or $t0,$t0,$t1
    addiu $t1,$zero,4
    j 0x8020cf34
    movz $a0,$t1,$t0
/* At 8022965c the close handler has already saved RA. Do not reopen on
 * a duplicate close. Normal and skipped cases both run the stock close. */
.section .check,"ax"
    lui $t0,0x806c
    lw $t1,0x3544($t0)
    addiu $t1,$t1,-1
    bnez $t1,stock
    lw $t2,0x3550($t0)
    lui $t3,0x8005
    ori $t3,$t3,0x583c
    beq $t2,$t3,ok
    nop
stock:
    jal 0x80312e84
    nop
    j 0x80229664
    nop
ok:
    j 0x805b19a8
    nop
/* Run on the menu thread only, never on EP0. Require a completed device
 * close, ejected card, closed FileSys, and both original storage handles.
 * Do not wait for media from this thread. Native FileSys_Open is async. */
.section .remount,"ax"
    jal 0x80312e84
    nop
    lui $t0,0x806c
    lw $t1,0x3544($t0)
    lw $t2,0x3558($t0)
    addiu $t2,$t2,-1
    or $t1,$t1,$t2
    lui $t0,0x806b
    lw $t2,0x679c($t0)
    or $t1,$t1,$t2
    lw $t2,0x682c($t0)
    or $t1,$t1,$t2
    bnez $t1,done
    lui $t0,0x80be
    lw $a1,0x4a88($t0)
    lui $t1,0x801e
    ori $t1,$t1,0x0770
    bne $a1,$t1,done
    lui $t0,0x8066
    lw $t1,-0x3a58($t0)
    bne $a1,$t1,done
    lui $t0,0x8067
    lw $t1,0x7410($t0)
    bnez $t1,done
    nop
    jal 0x802402f4
    move $a0,$zero
done:
    j 0x80229664
    nop
