/* Layer the OEM battery display onto the last committed USB frame.
 * Only the ordinary DMA submission (0xcba4) uses the overlay. Keep the
 * shutdown/blanking, transport and error paths on the unmodified encoder. */
#include "lamp_fast.S"

    .section .battery_key,"ax"
    j battery_key
    .section .encode_hook,"ax"
    j encode
    .section .charge_return,"ax"
    /* The existing charging animation at 0xb988 ends here. Both the stock
     * renderer and the USB overlay now enter it via draw with ra set. */
    ret

    /* All transport paths still run the OEM status handler at 0x95d8.
     * Preserve its blanking control. Defer the three white key indicators
     * until encoding when the committed image belongs to the host. */
    .section .locks,"ax"
locks:
    li a0, 0
check_locks:
    lbu a4, 807(gp)
    andi a1, a4, 16
    lbu a2, 125(gp)
    or a5, a0, a1
    or a5, a5, a2
    beqz a5, locks_done
    andi a4, a4, -3
    sb a4, 807(gp)
    lbu a5, token(gp)
    bnez a5, locks_done
paint_locks:
    li a3, frame
    li a4, -64
    .macro white flag, pos
    beqz \flag, 1f
    sb a4, (3*\pos)(a3)
    sb a4, (3*\pos+1)(a3)
    sb a4, (3*\pos+2)(a3)
1:
    .endm
    white a1, 15
    white a2, 80
    j paint_usb
locks_done:
    ret

    .section .usb_status,"ax"
    li a0, 1
    j check_locks
paint_usb:
    white a0, 22
    ret
stream_locks:
    lbu a0, 808(gp)
    andi a0, a0, 16
    j stream_flags

    .section .battery,"ax"
    .equ digits, frame + 18*3
    /* OEM entry at 0xb744. Its spiral visits every key exactly once;
     * clearing the same 276 bytes linearly makes room for the overlay. */
    sb zero, 871(gp)
    li a0, frame
    li a1, 276
    jal 0x2001b48c
    jal draw
    j 0x2000a2c8

    /* Reuse the former red/yellow branches of the gauge. */
    .section .red,"ax"
battery_key:
    /* BATTST down and up normally reinitialize the entire effect,
     * discarding the C8 token and the in-progress color planes. */
    lbu a5, token(gp)
    sb zero, 618(gp)
    j check_stream

    .section .yellow,"ax"
check_stream:
    beqz a5, 1f
    ret
1:  j 0x2000cd88

    .section .battery,"ax"
encode:
    lbu a5, token(gp)
    beqz a5, plain
    /* Publication and DMA setup share the main loop. Temporarily save
     * aligned words covering LEDs 15, 18..27 and 80. Never restore from
     * the color planes: they can already contain a partial next frame. */
    addi sp, sp, -48
    sw s1, 44(sp)
    li s1, frame
    lw a5, 240(s1)
    sw a5, 40(sp)
    addi a0, s1, 44
    mv a1, sp
    jal copy40
    jal stream_locks
    lbu a5, 808(gp)
    andi a5, a5, 2
    beqz a5, 1f
    addi a0, s1, 54
    li a1, 30
    jal 0x2001b48c
    addi s1, gp, 104
    jal draw
    li s1, frame
1:  jal 0x200158ec
    lw a5, 40(sp)
    sw a5, 240(s1)
    mv a0, sp
    addi a1, s1, 44
    jal copy40
    lw s1, 44(sp)
    addi sp, sp, 48
    j 0x2000cba8
plain:
    jal 0x200158ec
    j 0x2000cba8
copy40:
    addi a2, a0, 40
1:  lw a3, 0(a0)
    sw a3, 0(a1)
    addi a0, a0, 4
    addi a1, a1, 4
    bne a0, a2, 1b
    ret
stream_flags:
    lbu a1, 807(gp)
    andi a1, a1, 16
    lbu a2, 125(gp)
    j paint_locks

draw:
    lbu a5, 422(gp)
    beqz a5, level
    lui a4, 0x80140
    lbu a4, 800(a4)
    andi a4, a4, 8
    beqz a4, level
    addi a5, a5, -1
    bnez a5, full
    /* The charging wave uses the OEM phase counter, shared with the
     * autonomous effects. An external host can take over mid-effect. */
    lbu a4, 618(gp)
    sltiu a4, a4, 96
    bnez a4, 1f
    sb zero, 618(gp)
1:  j 0x2000b988
full:
    addi a5, a5, -1
    bnez a5, battery_done
    li a5, 10
    j green
level:
    lbu a5, 268(gp)
    li a4, 10
    divu a5, a5, a4
    beqz a5, battery_done
    bltu a4, a5, battery_done
    li a4, 7
    bltu a4, a5, green
    li a1, 192
    li a0, 0
    li a4, 3
    bgeu a4, a5, paint
    j yellow
green:
    li a1, 0
yellow:
    li a0, 192
paint:
    li a4, digits
1:  sb a1, 0(a4)
    sb a0, 1(a4)
    addi a4, a4, 3
    addi a5, a5, -1
    bnez a5, 1b
battery_done:
    ret
