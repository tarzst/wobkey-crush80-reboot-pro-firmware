/* C8 v2 uses a separate top-level collection on interface 3.
 * Keep the OEM report 4 and the Windows feature reports 7..12.
 * EP5 OUT and EP3 IN share no FIFO with VIA (EP6 OUT and EP4 IN). */
#define C8_USB
#include "lamparray.S"
    .equ stamp, 1500

    /* GET_PROTOCOL_VERSION normally enters a tight EP6-only loop which
     * bypasses EP0, EP5, rendering and the main scan. Keep the ordinary
     * request/reply route for USB and the original flag on wireless. */
    .section .handshake,"ax"
    j via_version
    .section .pixels,"ax"
via_version:
    lbu a4, 339(gp)
    addi a4, a4, -2
    beqz a4, 1f
    ori a3, a3, 8
    sb a3, 812(gp)
1:  j 0x20012cf8

    /* OEM d76c has already read the report ID and rearmed EP5. The OUT
     * buffer at sp is 64 bytes, zero padded. s1 still holds both IRQ bits.
     * Always resume at d774 to service a simultaneous EP6 request. */
    .section .ep5,"ax"
    j route
    .section .updates,"ax"
route:
    li a4, 4
    bne a5, a4, 1f
    j 0x2000d900
1:  li a4, 13
    bne a5, a4, ep6
    lw a4, 60(sp)
#ifdef FULL_BOARD
    li a5, 0x5a033843
#else
    li a5, 0x5a023843
#endif
    bne a4, a5, ep6
    lbu a5, 339(gp)
    addi a5, a5, -2
    bnez a5, ep6
    lbu a5, 757(gp)
    beqz a5, ep6
    lbu a5, 929(gp)
    li a4, 8
    bltu a5, a4, ep6
    lbu a5, token(gp)
    li a4, windows
    beq a5, a4, ep6
    j command
ep6:
    j 0x2000d774

    /* Original C8 v1 EP6 entry. Silently drop old plugin packets, including
     * probes, rather than letting the VIA fallback synthesize a version. */
    .section .rgb,"ax"
    lhu a5, 0(sp)
    li a4, 0x80f3
    bne a4, a5, via
    lw a5, 28(sp)
    li a4, 0x5a013843
    bne a4, a5, via
    j 0x2000d7fc
via:
    li a2, 32
    j 0x2000d7e4

command:
    lbu a3, 1(sp)
    li a4, 254
    beq a3, a4, ack
    bltu a4, a3, release
    andi a4, a3, 15
    li a5, 6
    bgeu a4, a5, resume
    csrrci t1, mstatus, 8
    andi t1, t1, 8
    lbu a5, token(gp)
    beqz a4, begin
    bne a3, a5, reject
    j copy
begin:
    bnez a5, copy
#ifdef FULL_BOARD
    jal t0, save_logo
#endif
    jal timestamp
copy:
#ifdef FULL_BOARD
    /* Two 56-byte fragments per color plane, including three pad bytes. */
    .equ chunk, 56
    .equ header, 4
#else
    /* Two 46-byte fragments per bank. The payload starts at byte 8;
     * the first eight bytes are echoed on probe and frame completion. */
    .equ chunk, 46
    .equ header, 8
#endif
    addi a3, a3, 1
    sb a3, token(gp)
    srli a5, a4, 1
    slli a5, a5, 7
    andi a4, a4, 1
    li a2, chunk
    mul a4, a4, a2
    add a5, a5, a4
    li a0, scratch
    add a0, a0, a5
    addi a1, sp, header
    addi a2, sp, header+chunk
1:  lhu a4, 0(a1)
    sh a4, 0(a0)
    addi a1, a1, 2
    addi a0, a0, 2
    bne a1, a2, 1b
    csrs mstatus, t1
    lbu a3, token(gp)
    andi a3, a3, 15
    addi a3, a3, -6
    bnez a3, resume
    li a0, scratch
    li a1, frame
#ifdef FULL_BOARD
    jal render_planes
#else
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
#endif
    lbu a5, token(gp)
    beqz a5, cancelled
    jal timestamp
ack:
    mv a1, sp
    li a0, 3
    li a2, 8
    jal 0x2000cc30
resume:
    j 0x2000d774
reject:
    csrs mstatus, t1
    j resume
release:
    lbu a5, token(gp)
    beqz a5, resume
cancelled:
    jal 0x2000cd88
    j resume
timestamp:
    lui a5, 0x80140
    lw a5, 512(a5)
    sw a5, stamp(gp)
    ret
