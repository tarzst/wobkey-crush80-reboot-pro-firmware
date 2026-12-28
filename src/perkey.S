/* Experimental overlay for NativeHeld 1.3.4 only. No gp relaxation:
 * gp is the OEM data anchor 0x80800. Use the tail of cl_state.reserved
 * for the next fragment token and the 16 MHz time of the last frame. */
    .equ token, 1498
    .equ stamp, 1500
    .equ scratch, 0x814c4
    .equ framebuffer, 0x81b40
    .equ palette, 0x2001c65c
    .equ send, 0x2000cc30
    .equ reset_rgb, 0x2000cd88

    .section .reactive_hue,"ax"
    jal t6, decode_hue
    j 0x2000940c

    .section .via_hue,"ax"
    addi sp, sp, -16
    sw s0, 0(sp)
    sw s1, 4(sp)
    mv s1, a4
    jal t6, decode_hue
    sb s0, 110(gp)
    sb a4, 111(gp)
    sb s1, 112(gp)
    lw s0, 0(sp)
    lw s1, 4(sp)
    addi sp, sp, 16
    j 0x20012eb4
    /* A matrix reset must not hand partial RGB data to an OEM effect.
     * Only clear cl_state.reserved during pre-READY initialization. */
workspace_size:
    li a1, 512
    lbu a5, 929(gp)
    sltiu a5, a5, 8
    bnez a5, 1f
    li a1, 502
1:  j 0x20013924

    .section .workspace,"ax"
    j workspace_size

    .section .receive,"ax"
    j receive
    .section .render,"ax"
    j render
    .section .keydown,"ax"
    j keydown
    .section .init,"ax"
    jal cancel

    .section .stream,"ax"
    /* In: s1 = index. Out: s0/a4/s1 = RGB. t6 was the old LUT base. */
    .global decode_hue
decode_hue:
    lui s0, %hi(palette)
    add s0, s0, s1
    lbu s0, %lo(palette)(s0)
    li a4, 41
    bltu s1, a4, red_up
    li a4, 82
    bltu s1, a4, green
    li a4, 132
    bltu s1, a4, green_up
    li a4, 173
    bltu s1, a4, blue
    li a4, 214
    bltu s1, a4, blue_up
    li a4, 255
    beq s1, a4, black
    mv s1, s0
    mv s0, a4
    li a4, 0
    jr t6
black:
    li s0, 0
    mv a4, s0
    j dark_b
red_up:
    mv a4, s0
    li s0, 255
    j dark_b
green:
    li a4, 255
dark_b:
    li s1, 0
    jr t6
green_up:
    mv s1, s0
    li a4, 255
    j dark_r
blue:
    mv a4, s0
    li s1, 255
dark_r:
    li s0, 0
    jr t6
blue_up:
    li a4, 0
    li s1, 255
    jr t6

    /* Keep reactive key events out of the three effect banks during
     * streaming. The normal matrix dispatch continues in both cases. */
keydown:
    lbu a3, token(gp)
    bnez a3, 1f
    lb a3, 1(s6)
    j 0x200131e0
1:  j 0x200132c8

cancel:
    sb zero, token(gp)
    j 0x2001b48c

    /* Skip the main effect; retain the stock indicator pass. */
render:
    lbu a5, token(gp)
    beqz a5, stock
    lbu a5, 339(gp)
    addi a5, a5, -2
    bnez a5, expire
    lbu a5, 757(gp)
    beqz a5, expire
    lui a5, 0x80140
    lw a5, 512(a5)
    lw a4, stamp(gp)
    sub a5, a5, a4
    srli a5, a5, 24
    bnez a5, expire
    j 0x2000a558
expire:
    jal reset_rgb
stock:
    lbu a5, 808(gp)
    j 0x2000a160

    /* EP6 has been rearmed. sp holds the zero-padded 32-byte OUT report;
     * byte 31 is mandatory, so a short report cannot enter the stream. */
receive:
    lhu a5, 0(sp)
    li a4, 0x80f3
    bne a4, a5, via
    lw a5, 28(sp)
    li a4, 0x5a013843        /* "C8", protocol 1, end marker */
    bne a4, a5, via
    lbu a5, 339(gp)
    addi a5, a5, -2
    bnez a5, done
    lbu a5, 757(gp)
    beqz a5, done
    lbu a5, 929(gp)
    li a4, 8
    bltu a5, a4, done
    lbu a3, 2(sp)
    li a4, 254
    beq a3, a4, ack
    bltu a4, a3, release
    andi a4, a3, 15
    li a5, 12
    bgeu a4, a5, done
    /* A low-latency matrix interrupt can select another stock effect.
     * Protect the token check and 23-byte copy only, never a whole frame. */
    csrrci t1, mstatus, 8
    andi t1, t1, 8
    lbu a5, token(gp)
    beqz a4, begin
    bne a3, a5, reject
    j copy
begin:
    bnez a5, copy
    jal timestamp
copy:
    /* Four 23-byte chunks per bank. Never use the gaps between banks. */
    addi a3, a3, 1
    sb a3, token(gp)
    srli a5, a4, 2
    slli a5, a5, 7
    andi a4, a4, 3
    li a2, 23
    mul a4, a4, a2
    add a5, a5, a4
    li a0, scratch
    add a0, a0, a5
    addi a1, sp, 3
    addi a2, sp, 26
1:  lbu a4, 0(a1)
    sb a4, 0(a0)
    addi a1, a1, 1
    addi a0, a0, 1
    bne a1, a2, 1b
    csrs mstatus, t1
    lbu a3, token(gp)
    andi a3, a3, 15
    addi a3, a3, -12
    bnez a3, done
    /* Publish only a complete frame. Map 0..255 to 0..191 like the OEM. */
    li a0, scratch
    li a1, framebuffer
    li a2, 3
bank:
    addi a3, a0, 92
pixel:
    lbu a4, 0(a0)
    slli a5, a4, 1
    add a4, a4, a5
    srli a4, a4, 2
    sb a4, 0(a1)
    addi a1, a1, 1
    addi a0, a0, 1
    bne a0, a3, pixel
    addi a0, a0, 36
    addi a2, a2, -1
    bnez a2, bank
    lbu a5, token(gp)
    beqz a5, cancelled
    jal timestamp
ack:
    li a5, 0xf4
    sb a5, 0(sp)
    mv a1, sp
    li a0, 4
    li a2, 32
    jal send
done:
    j 0x2000d7fc
reject:
    csrs mstatus, t1
    j done
release:
    lbu a5, token(gp)
    beqz a5, done
cancelled:
    jal reset_rgb
    j done
timestamp:
    lui a5, 0x80140
    lw a5, 512(a5)
    sw a5, stamp(gp)
    ret
via:
    li a2, 32
    j 0x2000d7e4
