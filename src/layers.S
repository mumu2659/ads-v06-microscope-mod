/* ADS-V06 G10E. Fits in the video hook, no new storage.
 * t8 = 0 on LCD reveal after progress, 2 on teardown before RUN changes.
 * Direct jumps here preserve the caller's ra. t0..t9 are scratch.
 */
.set noreorder
.set noat
.text
after_live:
    .org 0x6c
/* Entry 805b0c08. Same twelve descriptors, twenty fields and two pointer
 * guards as session.c valid(). Retain v0 (phase), v1, a0 (mode), a1/a2 (w/h).
 * A single stack reference permits an exact comparison in a small loop. */
valid:
    lui $t0,0x806b
    lw $t1,-6780($t0)        /* 806ae584 */
    lui $t2,0x807c
    ori $t2,$t2,0x80a8
    bne $t1,$t2,bad
    lw $t3,-6772($t0)
    addiu $t4,$zero,6
    bne $t3,$t4,bad
    lw $t3,-6768($t0)
    addiu $t4,$t2,800
    bne $t3,$t4,bad
    nop
    addiu $sp,$sp,-80
    lui $t0,0x4749
    ori $t0,$t0,0x5847
    sw $t0,0($sp)
    sw $a1,4($sp)
    sw $a2,8($sp)
    sw $zero,24($sp)
    sw $a1,28($sp)
    sw $a1,32($sp)
    sw $zero,36($sp)
    lui $t0,1
    sw $t0,40($sp)
    sw $t0,44($sp)
    addiu $t0,$sp,48
    addiu $t5,$sp,80
zero_tail:
    sw $zero,0($t0)
    addiu $t0,$t0,4
    bne $t0,$t5,zero_tail
    addiu $t6,$zero,3
    lui $t1,0xa2bb
    ori $t1,$t1,0x9370
    lui $t4,0x2f
    ori $t4,$t4,0x7600
table:
    sw $t6,12($sp)
    lui $t7,0x1f
    ori $t7,$t7,0xa400
    addiu $t8,$zero,6
slot:
    addu $t0,$t1,$t7
    sw $t1,16($sp)
    sw $t0,20($sp)
    move $t0,$sp
field:
    lw $t9,0($t0)
    lw $a3,0($t2)
    bne $a3,$t9,bad_sp
    addiu $t0,$t0,4
    bne $t0,$t5,field
    addiu $t2,$t2,4
    addiu $t8,$t8,-1
    bnez $t8,slot
    addu $t1,$t1,$t4
    addiu $t6,$t6,-1
    lui $t1,0xa3d8
    ori $t1,$t1,0x5770
    lui $t4,0x3f
    ori $t4,$t4,0x4800
    slti $t0,$t6,2
    beqz $t0,table
    move $t2,$t3
    j 0x805b0da4
    addiu $sp,$sp,80

/* Only change O1 on the confirmed HDMI route, with video enabled. Release
 * ownership if either the route or the control word changed since reveal. */
layers:
    lui $t0,0x805b
    lw $t1,0x0d84($t0)
    sw $zero,0x0d84($t0)
    lui $t2,0x806b
    lw $t3,-6912($t2)
    addiu $t4,$zero,1
    bne $t3,$t4,done
    lui $t2,0x806c
    lw $t3,-14720($t2)
    lui $t4,0x801e
    addiu $t4,$t4,0x3278
    bne $t3,$t4,done
    lui $t2,0xb090
    lw $t3,0($t2)
    ins $t3,$zero,28,1
    bnez $t8,restore
    andi $t4,$t3,0x1e
    addiu $t4,$t4,-10
    bnez $t4,done
    xori $t4,$t3,2
    b commit
    sw $t4,0x0d84($t0)
restore:
    beqz $t1,done
    ori $t4,$t3,2
    bne $t1,$t3,done
commit:
    lui $t5,0x1000
    or $t4,$t4,$t5
    sw $t4,0($t2)
    sync
done:
    beqz $t8,after_live
    lui $a1,0x8060
    j 0x805b0a7c
    ori $a1,$a1,0x58c8
    .org 0x1e8
owned:
    .word 0
bad_sp:
    addiu $sp,$sp,80
bad:

.section .status,"ax"
    beqz $t2,send
    ori $t2,$t2,0xa500
    lw $t3,0($t3)
    ins $t2,$t3,1,5
send:
    j 0x805b0764
    sw $t2,0x4e78($t1)

/* O1 only. On rotated LCD setups, the factory OSD pool already
 * contains both a 480x640 LCD scanout and the unrotated 640x480 UI image.
 * DOUT2 can scan the latter directly instead of opening the LCD bitmap.
 * At entry a0=pool+0x4b000, s0=0/16, s7=640, s2=480. */
.section .split,"ax"
configure:
    .org 0x1f3004-0x1f2fb8
    sw $zero,72($fp)        /* both halves: same single-buffer mode as LCD */
    sw $zero,64($fp)
    bnezl $s0,configure
    sw $a0,60($fp)          /* taken delay slot only, original width/height */
    move $s6,$a0
    lui $s3,0x8062
    addiu $a0,$s3,-30632
    move $a1,$zero
    addiu $a2,$zero,264
    sw $s4,84($fp)
    sw $s5,88($fp)
    sw $s2,48($fp)
    jal 0x80094fec
    sw $s7,52($fp)
    lhu $a2,46($fp)
