/* RV32 LampArray candidate, based exclusively on v1.4.0-preview.1.
 * No startup patch, new endpoint, persistent config, or flash writer.
 * Use a new top-level collection on interface 3. Preserve the OEM report 4
 * and both interrupt endpoints. LampArray uses EP0 feature requests only. */
    .equ token, 1498
    .equ cursor, 1499
    /* pending_id becomes 0xff on reset or a VIA macro upload. Abort any
     * incomplete EP0 transfer that lost its temporary cache in that case. */
    .equ received, 1440
    .equ windows, 253          /* impossible C8 fragment/next-fragment */
    .equ head, 1421            /* 19 bytes, list LampIds aligned at head+3 */
    .equ tail, 1444            /* 32-byte macro cache; also GET scratch */
    .equ scratch, 0x814c4
    .equ frame, 0x81b40
#ifndef LAMP_COUNT
#define LAMP_COUNT 92
#endif
#ifndef MULTI_SLOTS
#define MULTI_SLOTS 8
#endif
#define MULTI_BYTES (3+6*MULTI_SLOTS)

    .section .dispatch,"ax"
    j route_key

    .section .control,"ax"
    j ep0

    .section .descriptor,"ax"
    li a3, REPORT_BYTES
    sh a3, 0(a2)
    lui a4, %hi(interface)
    addi a4, a4, %lo(interface)
    /* Fall through to OEM 0x20009ffc. */

    .section .timeout,"ax"
    j check_static

    .section .cancel,"ax"
    j check_effect

#ifndef C8_USB
    .section .stream,"ax"
    j check_owner
#endif

    .section .reports,"ax"
interface:
    .incbin "interface.bin"
    .balign 2
keys:
    .incbin "keys.bin"
route_key:
    /* Range check and arg normalization at 0xcffc..0xd010 are unchanged. */
    beqz a0, lookup
    li a5, 20
    beq a0, a5, key1
    li a5, 22
    beq a0, a5, key2
    addi a0, a0, -194
    bltz a0, unused
    addi a0, a0, 3
    j lookup
key1:
    li a0, 1
    j lookup
key2:
    li a0, 2
lookup:
    slli a0, a0, 1
    lui a5, %hi(keys)
    add a5, a5, a0
    lhu a5, %lo(keys)(a5)
    lui a0, 0x2000d
    add a5, a5, a0
    j 0x2000d01e
unused:
    ret

    /* Location is an estimate in half-key units, matching Crush80.js.
     * A zero binding denotes a nonstandard or alternate switch position. */
x:
    .byte 0,3,5,7,9,12,14,16,18,21,23,25,27,29,32,34,36
    .byte 0,2,4,6,8,10,12,14,16,18,20,22,24,27,32,34,36
    .byte 1,3,5,7,9,11,13,15,17,19,21,23,25,28,32,34,36
    .byte 0,2,4,6,8,10,12,14,16,18,20,22,24,26,28
    .byte 1,5,7,9,11,13,15,17,19,21,23,27,34
    .byte 0,3,5,10,14,18,20,23,25,28,32,34,36
binding:
    .byte 41,58,59,60,61,62,63,64,65,66,67,68,69,0,70,71,72
    .byte 53,30,31,32,33,34,35,36,37,38,39,45,46,42,73,74,75
    .byte 43,20,26,8,21,23,28,24,12,18,19,47,48,49,76,77,78
    .byte 57,57,4,22,7,9,10,11,13,14,15,51,52,0,40
    .byte 225,29,27,6,25,5,17,16,54,55,56,229,82
    .byte 224,227,226,44,44,44,230,0,101,228,80,81,79
#ifdef LARGE_SET
    .section .array_info,"a"
#endif
array_info:
    .byte 7
    .short LAMP_COUNT
    .word 361950, 114300, 25000, 1, 33333
#ifdef LARGE_SET
    .section .lamp_info,"a"
#endif
lamp_info:
    .byte 9
    .short 0
    .word 0, 0, 0, 33333, 1
    .byte 255, 255, 255, 255, 1, 0
#ifdef LARGE_SET
    .section .reports,"ax"
#endif
lengths:
    .byte 23, 3, 29, MULTI_BYTES, 10, 2

    .section .pending,"ax"
    /* Macro phase is part of the SET buffer; only test pending tap/hold. */
    li a4, 0
    nop

    .section .updates,"ax"
    /* Retain the original poll entry, MIE, watchdog and check_pending. */
    lbu a5, 813(gp)
    andi a5, a5, -5
    sb a5, 813(gp)
    j 0x20013f88

check_static:
#ifdef FULL_BOARD
    /* Streaming bypasses 0xa26c, where the OEM sets s1 to the configuration.
     * A low-latency key IRQ can drop the token before the decorative pass.
     * Keep its fallback loads valid even if ownership changes mid-render. */
    addi s1, gp, 104
#endif
    lbu a5, token(gp)
    addi a5, a5, -windows
    beqz a5, static
    lui a5, 0x80140
    j 0x2001c800
static:
    j 0x2000a558
#ifndef C8_USB
check_owner:
    lbu a5, token(gp)
    addi a5, a5, -windows
    beqz a5, ignore
    lbu a3, 2(sp)
    j 0x2001c856
ignore:
    j 0x2001c91c
#endif

    /* Validate all IDs before staging any pixel. t0 = header, t1 = RGB,
     * a1 = first ID pointer, a2 = count, a3 = flags, a4 = range index
     * (or -1 for a list). All data comes from completed SET reports. */
multi:
    lbu a2, 1(t0)
    li a5, MULTI_SLOTS
    bltu a5, a2, bad_update
    lbu a3, 2(t0)
    addi a1, t0, 3
    mv a4, a1
    mv a5, a2
    li a6, LAMP_COUNT
#ifdef LARGE_SET
    li t3, -1
#endif
validate:
    beqz a5, valid
    lhu a0, 0(a4)
    bgeu a0, a6, bad_update
#ifdef LARGE_SET
    /* An ID above the running maximum cannot be a duplicate. Keep the
     * full prefix scan for sparse updates supplied in arbitrary order. */
    blt t3, a0, highest
#endif
    mv a7, a1
unique:
    beq a7, a4, checked
    lhu t2, 0(a7)
    beq t2, a0, bad_update
    addi a7, a7, 2
    j unique
#ifdef LARGE_SET
highest:
    mv t3, a0
#endif
checked:
    addi a4, a4, 2
    addi a5, a5, -1
    j validate
valid:
    li a4, -1
    j update
range:
    lbu a3, 1(t0)
    lbu a4, 2(t0)
    lbu a2, 4(t0)
    lbu a5, 3(t0)
    lbu a1, 5(t0)
    or a5, a5, a1
    bnez a5, bad_update
    li a5, LAMP_COUNT
    bgeu a2, a5, bad_update
    bltu a2, a4, bad_update
    sub a2, a2, a4
    addi a2, a2, 1
    addi t1, t0, 6
update:
    li a5, 1
    bltu a5, a3, bad_update
    li a6, scratch
    j next
bad_update:
    ret
    .section .features,"ax"
    /* cm_step remains callable only by the VIA upload cancellation loop. */
    sb zero, 1434(gp)
    ret
next:
    beqz a2, finish
    mv a0, a4
    bgez a4, continuous
    lhu a0, 0(a1)
    addi a1, a1, 2
continuous:
#ifdef FULL_BOARD
    /* Extra lamps have a quarter-scale OEM ceiling, not three quarters. */
    sltiu a7, a0, 92
    li t3, 1020
    beqz a7, 1f
    li t3, 340
1:
#endif
    add a0, a0, a6
    /* Scale RGBI to the same 0..191 range as SignalRGB. No divide in
     * the critical section. 3 / (255 * 4) == 1 / 340. */
    lbu a7, 3(t1)
#ifndef FULL_BOARD
    li t3, 340
#endif
    lbu t5, 0(t1)
    lbu t6, 1(t1)
    lbu t4, 2(t1)
    .irp channel,t5,t6,t4
    mul \channel, \channel, a7
    divu \channel, \channel, t3
    .endr
    csrrci t2, mstatus, 8
    andi t2, t2, 8
    lbu a5, token(gp)
    addi a5, a5, -windows
    bnez a5, interrupted
    sb t5, 0(a0)
    sb t6, 128(a0)
    sb t4, 256(a0)
    csrs mstatus, t2
    addi a2, a2, -1
    bltz a4, advance
    addi a4, a4, 1
    j next
advance:
    addi t1, t1, 4
    j next
interrupted:
    csrs mstatus, t2
    ret
finish:
    beqz a3, leave
    j publish
leave:
    ret

    .section .pixels,"ax"
    /* The preview.1 RGB cancel hook is called from 0xcd88 after its
     * prologue, before the first scratch write. A local effect change can
     * update the stored selection but may not disturb a Windows frame.
     * On disconnect keep the OEM path that reinitializes the effect. */
check_effect:
    lbu a5, token(gp)
    addi a5, a5, -windows
    bnez a5, cancel
    lbu a5, 339(gp)
    addi a5, a5, -2
    bnez a5, cancel
    lbu a5, 757(gp)
    beqz a5, cancel
    lbu a5, 929(gp)
    addi a5, a5, -8
    bnez a5, cancel
    j 0x2000ce68
cancel:
    sb zero, token(gp)
    j 0x2001c7e4

publish:
    li a0, scratch
    li a1, frame
    addi a2, a0, LAMP_COUNT
1:
    .irp k,0,1,2
    lbu a4, (128*\k)(a0)
    sb a4, \k(a1)
    .endr
    addi a0, a0, 1
    addi a1, a1, 3
    bne a0, a2, 1b
#ifdef FULL_BOARD
    jal t0, save_logo
#endif
    lbu a5, token(gp)
    bnez a5, 2f
    j 0x2000cd88
2:  ret

    .section .features,"ax"
ep0:
    addi a5, gp, 476
    /* Interface 3 wDescriptorLength is at odd byte offset 107. */
    li a4, (REPORT_BYTES & 255)
    sb a4, -257(gp)
    li a4, (REPORT_BYTES >> 8)
    sb a4, -256(gp)
    lhu a4, 4(a5)
    addi a4, a4, -3
    bnez a4, ordinary
    lhu a4, 2(a5)
    addi a4, a4, -0x307
    li a3, 5
    bltu a3, a4, ordinary
    lhu a3, 0(a5)
    li a2, 0x1a1
    beq a3, a2, get
    li a2, 0x921
    beq a3, a2, set
ordinary:
    j 0x20009c5c
stall:
    j 0x20009d10
get:
    /* Use the OEM 8-byte FIFO writer, including wLength truncation. */
    lui a6, 0x80101
    sb zero, -2048(a6)
    bnez a0, continue_get
    addi a2, gp, 540
    bnez a4, lamp
    lui a4, %hi(array_info)
    addi a4, a4, %lo(array_info)
    li a3, 23
    sh a3, 0(a2)
    j 0x20009ffc
continue_get:
    li a3, 2
    bne a4, a3, 1f
    lbu a3, received(gp)
    bnez a3, stall
1:
    j 0x20009cac
lamp:
    addi a4, a4, -2
    bnez a4, stall
    sb zero, received(gp)
    addi a4, gp, tail+1
    lui a3, %hi(lamp_info)
    addi a3, a3, %lo(lamp_info)
    li a1, 29
    sh a1, 0(a2)
1:  lbu a0, 0(a3)
    sb a0, 0(a4)
    addi a3, a3, 1
    addi a4, a4, 1
    addi a1, a1, -1
    bnez a1, 1b
    addi a4, gp, tail+1
    lbu a3, cursor(gp)
    li a1, LAMP_COUNT - 1
    bgeu a1, a3, 2f
    li a3, 0
2:  sb a3, 1(a4)
    addi a1, a3, 1
    sltiu a0, a1, LAMP_COUNT
    mul a1, a1, a0
    sb a1, cursor(gp)
3:
#ifdef FULL_BOARD
    li a1, 92
    bgeu a3, a1, extra_attributes
#endif
    lui a1, %hi(x)
    add a1, a1, a3
    lbu a1, %lo(x)(a1)
    lui a0, %hi(binding)
    add a0, a0, a3
    lbu a0, %lo(binding)(a0)
    sb a0, 28(a4)
    li a0, 9525
    addi a1, a1, 1
    mul a1, a1, a0
    sw a1, 3(a4)
    li a1, 1
    .irp first,17,34,51,66,79
    sltiu a6, a3, \first
    xori a6, a6, 1
    slli a6, a6, 1
    add a1, a1, a6
    .endr
    mul a1, a1, a0
    sw a1, 7(a4)
    j 0x20009ffc

set:
    lui a6, 0x80101
    sb zero, -2048(a6)
    lui a1, %hi(lengths)
    add a1, a1, a4
    lbu a1, %lo(lengths)(a1)
    lhu a2, 6(a5)
    /* Accept either the exact wire size or a full HID feature buffer.
     * Consume all padding before acting. */
    beq a1, a2, 1f
    li a1, MULTI_BYTES
    bne a1, a2, stall
1:
    beqz a4, stall
    li a3, 2
    beq a4, a3, stall
    bnez a0, data
    sb zero, received(gp)
    ret
data:
    lbu a3, received(gp)
    bgeu a3, a2, stall
#ifdef LARGE_SET
    /* Dedicated transient SET bytes. The OEM startup clears static DLM
     * through 0x827ff; SP starts at 0xa0000. Keep the ID list aligned.
     * The received counter still invalidates interrupted transfers. */
    li t0, 0x82801
    addi t1, t0, 3+2*MULTI_SLOTS
    add a0, t0, a3
    li a1, 8
read:
    lbu a5, -2047(a6)
    sb a5, 0(a0)
    addi a0, a0, 1
#else
    addi t0, gp, head
    addi t1, gp, tail
    li a1, 8
read:
    add a0, t0, a3
    li a5, 19
    bltu a3, a5, 1f
    addi a0, a0, tail-head-19
1:  lbu a5, -2047(a6)
    sb a5, 0(a0)
#endif
    addi a3, a3, 1
    addi a1, a1, -1
    beq a3, a2, 2f
    bnez a1, read
2:  sb a3, received(gp)
    bne a3, a2, done
    lbu a5, 0(t0)
    addi a5, a5, -7
    bne a5, a4, stall
    li a5, 1
    beq a4, a5, select
    lbu a5, 339(gp)
    addi a5, a5, -2
    bnez a5, stall
    lbu a5, 757(gp)
    beqz a5, stall
    lbu a5, 929(gp)
    sltiu a5, a5, 8
    bnez a5, stall
    li a5, 5
    beq a4, a5, mode
    lbu a5, token(gp)
    addi a5, a5, -windows
    bnez a5, done
    li a5, 3
    beq a4, a5, list
    j range
list:
    j multi
select:
    lhu a3, 1(t0)
    li a5, LAMP_COUNT
    bltu a3, a5, 1f
    li a3, 0
1:
    sb a3, cursor(gp)
done:
    ret
mode:
    lbu a3, 1(t0)
    lbu a5, token(gp)
    addi a5, a5, -windows
    beqz a3, acquire
    addi a3, a3, -1
    bnez a3, stall
    bnez a5, done
    sb zero, token(gp)
    j 0x2000cd88
acquire:
    beqz a5, done
#ifdef FULL_BOARD
    jal t0, save_logo
#endif
    li a5, windows
    sb a5, token(gp)
    li a0, scratch
    addi a1, a0, LAMP_COUNT
    li a4, frame
1:  csrrci a2, mstatus, 8
    andi a2, a2, 8
    lbu a3, token(gp)
    bne a3, a5, lost
    /* A partial first update must leave untouched LEDs unchanged. */
    .irp k,0,1,2
    lbu a3, \k(a4)
    sb a3, (128*\k)(a0)
    .endr
    addi a4, a4, 3
    csrs mstatus, a2
    addi a0, a0, 1
    bne a0, a1, 1b
    ret
lost:
    csrs mstatus, a2
    ret
