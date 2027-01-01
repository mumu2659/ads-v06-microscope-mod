/* ADS-210926V1.2 OnDraw. Offsets relative to 0x8021e0e4.
 * The stock MOVIE error exit at +0xf4 shares the identical restore
 * sequence at +0. Only declared windows are copied into the application. */
.set noreorder
.set noat
return_saved:
.org 0x84
    lw    $v1,8($s5)
    b     choose
    ori   $a2,$s1,0x8000
selected:
    movz  $v0,$v1,$t6
    subu  $t7,$v1,$v0
    srl   $t7,$t7,1
    sw    $t7,0x28($fp)
.org 0xf4
    b     return_saved
    move  $s4,$v0
choose:
    lui   $t6,0x806c
    lw    $t6,0x3800($t6)
    addiu $t6,$t6,-2
    addiu $t7,$v0,-864
    or    $t6,$t6,$t7
    xori  $t7,$v1,480
    or    $t6,$t6,$t7
    lw    $v0,8($s6)
    xori  $t7,$v0,720
    xori  $t0,$v0,1080
    movz  $t7,$zero,$t0
    b     selected
    or    $t6,$t6,$t7
