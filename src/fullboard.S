/* Full Board RGB: 109 lamps, unchanged USB descriptors, C8 v3 trailer. */
#define FULL_BOARD
#define LAMP_COUNT 109
#include "c8usb.S"

    /* Skip only the ordinary decoration paths. The OEM can still flash
     * the badge for a status event (gp+762 or bit 3 of gp+807). */
    .section .badge,"ax"
    j badge
    .section .sides,"ax"
    j sides
    .section .features,"ax"
badge:
    lbu a5, token(gp)
    bnez a5, restore_logo
    lbu a5, 35(s1)
    j 0x2000b86c
sides:
    lbu a5, token(gp)
    bnez a5, skip_effects
    lbu a5, 39(s1)
    j 0x2000b304
skip_effects:
    j 0x2000a568

    /* The OEM addresses three banks as scratch + {0,128,256}.
     * Plane 0: [0,112) red; [112,127) committed logo; byte 127 unused. */
    .equ shadow, scratch+112
    .equ logo, frame+104*3
    .if (shadow+15 > scratch+128) || (LAMP_COUNT > 112)
    .error "frame staging overlaps the next RGB bank"
    .endif
save_logo:
    li t3, logo
    li t4, shadow
    jal t2, logo_copy
    jr t0
restore_logo:
    li t3, shadow
    li t4, logo
    jal t2, logo_copy
    j skip_effects
logo_copy:
    addi t5, t3, 15
1:  lbu t6, 0(t3)
    sb t6, 0(t4)
    addi t3, t3, 1
    addi t4, t4, 1
    bne t3, t5, 1b
    jr t2

#ifdef LARGE_SET
    .section .pixels,"ax"
#else
    .section .reports,"ax"
#endif
    /* Provisional order: six LEDs on each edge, then the badge between
     * the navigation cluster and arrows. Preserve all key coordinates.
     * No keyboard usage binding for the non-key LEDs. */
extra_xy:
    .byte 1,2, 1,6, 1,10, 1,14, 1,18, 1,22
    .byte 75,2, 75,6, 75,10, 75,14, 75,18, 75,22
    .byte 74,16, 72,16, 70,16, 68,16, 66,16
    .section .reports,"ax"
extra_attributes:
    addi a0, a3, -92
    slli a0, a0, 1
    lui a1, %hi(extra_xy)
    addi a1, a1, %lo(extra_xy)
    add a1, a1, a0
    li a6, 9525
    .irp k,0,1
    lbu a0, \k(a1)
    mul a0, a0, a6
    srli a0, a0, 1
    sw a0, (3+4*\k)(a4)
    .endr
#ifndef UNIFIED_LIGHTING
    /* HUTRR84 section 3.6.2: Accent (2) for edges, Branding (4) for logo. */
    sltiu a0, a3, 104
    li a1, 4
    srl a1, a1, a0
#ifdef COMBINED_PURPOSES
    ori a1, a1, 1             /* Also select these lamps with Control. */
#endif
    sb a1, 19(a4)
#endif
    j 0x20009ffc

    .section .rgb,"ax"
render_planes:
    addi a2, a0, 92
    addi a3, a0, LAMP_COUNT
1:
    .irp k,0,1,2
    lbu a4, (128*\k)(a0)
    bgeu a0, a2, 2f
    slli a5, a4, 1
    add a4, a4, a5
2:  srli a4, a4, 2
    sb a4, \k(a1)
    .endr
    addi a0, a0, 1
    addi a1, a1, 3
    bne a0, a3, 1b
    jal t0, save_logo
    ret
