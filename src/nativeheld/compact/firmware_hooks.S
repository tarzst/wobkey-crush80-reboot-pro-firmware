/* Target hook trampolines placed in the Crush 80 RGB NativeHeld image.
 * Mid-function entries preserve all caller-saved integer registers. C follows
 * the RV32 integer ABI and preserves s0..s11, gp and tp. No floating ISA used.
 */
    .option relax

    .macro save_callers
    addi sp, sp, -64
    sw t0, 4(sp)
    jal t0, cdb_save_callers
    .endm

    .section .text.cdb_save_callers,"ax",@progbits
cdb_save_callers:
    sw ra, 0(sp)
    sw t1, 8(sp)
    sw t2, 12(sp)
    sw a0, 16(sp)
    sw a1, 20(sp)
    sw a2, 24(sp)
    sw a3, 28(sp)
    sw a4, 32(sp)
    sw a5, 36(sp)
    sw a6, 40(sp)
    sw a7, 44(sp)
    sw t3, 48(sp)
    sw t4, 52(sp)
    sw t5, 56(sp)
    sw t6, 60(sp)
    jr t0

    .macro restore_callers bytes=64
    lw ra, 0(sp)
    lw t0, 4(sp)
    lw t1, 8(sp)
    lw t2, 12(sp)
    lw a0, 16(sp)
    lw a1, 20(sp)
    lw a2, 24(sp)
    lw a3, 28(sp)
    lw a4, 32(sp)
    lw a5, 36(sp)
    lw a6, 40(sp)
    lw a7, 44(sp)
    lw t3, 48(sp)
    lw t4, 52(sp)
    lw t5, 56(sp)
    lw t6, 60(sp)
    addi sp, sp, \bytes
    .endm

    .section .text.cdb_restore_return,"ax",@progbits
cdb_restore_return:
    restore_callers
    ret

    .section .text.cdb_hook_physical,"ax",@progbits
    .global cdb_hook_physical
cdb_hook_physical:
    save_callers
    mv a0, sp
    mv a1, s0
    call cdb_physical
    la t0, cdb_physical_handled
    beqz a0, .Lresume
    addi t0, t0, -22    /* stock 0x1327e vs handled 0x13294 */
    li t1, 7
    sw t1, 60(sp)
.Lresume:
    sw t0, 0(sp)
    j cdb_restore_return
    /* RA is dead after13268: the enclosing OEM dispatch restores it from
     * its own96-byte frame before its only return. The continuation stored
     * above therefore replaces a dead register, never its saved caller RA.
     * This is specific to the pinned dispatch; not a general mid-hook ABI.
     */

    .macro frame_hook name, target, continuation
    .section .text.\name,"ax",@progbits
    .global \name
\name:
    save_callers
    mv a0, sp
    call \target
    .ifc \continuation,return
    j cdb_restore_return
    .else
    restore_callers
    j \continuation
    .endif
    .endm

    frame_hook cdb_hook_synthetic, cdb_synthetic, return
    frame_hook cdb_hook_reset_common, cdb_reset_common, return

    .section .text.cdb_hook_via,"ax",@progbits
    .global cdb_hook_via
cdb_hook_via:
    mv a0, a2
    call cdb_via_packet
    j cdb_macro_response

    .section .text.cdb_hook_ready,"ax",@progbits
    .global cdb_hook_ready
cdb_hook_ready:
    save_callers
    mv a0, sp
    call cdb_ready
    lw t0, 16(sp)
    lw t1, 28(sp)
    sb t1, 0(t0)
    /* As in dispatch, the enclosing function has already saved RA and
     * restores it before returning. Other caller registers remain exact. */
    la t0, cdb_ready_continue
    sw t0, 0(sp)
    j cdb_restore_return

    .section .text.cdb_oem_common,"ax",@progbits
    .global cdb_oem_common
cdb_oem_common:
    lbu a4, 929(gp)
    j cdb_oem_common_continue

/* Restore the OEM Fn-release handoff at 0x13000 under the caller's IRQ guard.
 * In the retired macro jump table (28 bytes): convert RGB dirty to config
 * save once per hold. Only the stock main loop writes the flash journal. */
    .section .text.cdb_queue_rgb_save,"ax",@progbits
    .global cdb_queue_rgb_save
cdb_queue_rgb_save:
    .equ status2, 0x80b25   /* OEM_GP_ADDR + OEM_STATUS2_OFFSET */
    lui a0, %hi(status2)
    lbu a1, %lo(status2)(a0)
    andi a2, a1, 0x20
    beqz a2, .Lrgb_done
    andi a1, a1, -33
    ori a1, a1, 1
    sb a1, %lo(status2)(a0)
.Lrgb_done:
    ret

/* The USB path wipes the phase arrays after the OEM effect initializer.
 * At the first due FLOWERS_OPEN / RAIN frame only, recover a cleared
 * phase word. The four phases advance together but never all equal zero.
 * Both sites are inside 0xa104's 96-byte frame (saved RA at +92, unused
 * spill slot at +0). s1 = config. Replay the displaced brightness load
 * into a3 (flowers) and a4 (rain); the other is dead at each site. */
    .section .text.cdb_rgb_frame,"ax",@progbits
    .global cdb_rgb_frame
cdb_rgb_frame:
    .equ phases, 0x815c4
    lui a5, %hi(phases)
    lw a5, %lo(phases)(a5)
    /* GAS expands cross-section branches. Require short relocations so
     * the linker checks both displacements in this 12-byte slot. */
    .reloc ., R_RISCV_RVC_BRANCH, .Lseeded
    .insn 2, 0xe381   /* c.bnez a5, .Lseeded */
    .reloc ., R_RISCV_RVC_JUMP, .Lreseed
    .insn 2, 0xa001   /* c.j .Lreseed */
    .section .text.cdb_rgb_reseed,"ax",@progbits
.Lreseed:
    sw ra, 0(sp)
    /* Fixed-width JAL: the cross-section relocation above uses the
     * section-relative offset of .Lseeded before linker relaxation. */
    jal ra, cdb_rgb_changed
    lw ra, 0(sp)
.Lseeded:
    lbu a4, 2(s1)
    mv a3, a4
    ret

/* Scoped reset frame. All callers are pinned mid-function JAL patches whose
 * original RA is dead. OEM blocks inside the scope must have no SP-relative
 * accesses. Preserve the previous MIE bit on the stack, including nesting;
 * never hold this scope across flash or blocking transport calls.
 */
    .section .text.cdb_reset_begin,"ax",@progbits
    .global cdb_reset_begin
cdb_reset_begin:
    addi sp, sp, -16
    sw t0, 4(sp)
    csrrci t0, mstatus, 8
    sw t0, 0(sp)
    li t0, 0x2001aad0
    beq ra, t0, .Linline_matrix
    li t0, 0x20010c18
    beq ra, t0, .Lmatrix
    li a1, 8
    j .Lbegin_done
.Lmatrix:
    li a1, 21
    j .Lbegin_done
.Linline_matrix:
    li a5, 0x81b10
.Lbegin_done:
    lw t0, 4(sp)
    ret

    .section .text.cdb_reset_end,"ax",@progbits
    .global cdb_reset_end
cdb_reset_end:
    save_callers
    mv a0, sp
    mv a1, s1
    mv a2, s0
    call cdb_reset_finish
    /* Reset is complete before MIE restoration. An IRQ from this point may
     * use the current stack normally: the saved caller frame remains owned
     * until restoration, exactly like a C epilogue after vci_leave(). */
    lw a0, 64(sp)
    andi a0, a0, 8
    call vci_leave
    restore_callers 80
    ret

/* USB sender 0x1b624: the OEM dispatch, report IDs, reset scope and epilogue
 * stay in place. Protect ONE bounded FIFO write through its acknowledgement.
 * The leaf at 0xcc30 returns immediately on busy; never wait for the host
 * here. The sender's 16-byte frame has 0(sp) free (s1/s0/ra at +4/+8/+12).
 * Both success and retry reload the pending flags for the next report.
 */
    .section .text.cdb_usb_write,"ax",@progbits
cdb_usb_write:
    csrrci a5, mstatus, 8
    sw a5, 0(sp)
    jal zero, cdb_usb_endpoint_write
cdb_usb_finish:
    lw s1, 0(sp)
    andi s1, s1, 8
    csrs mstatus, s1
    lbu s1, 0(s0)
    ret

    .macro usb_report name, mask, next
    .section .text.\name,"ax",@progbits
    .global \name
\name:
    jal ra, cdb_usb_write
    bnez a0, 1f
    lw a5, 0(s0)
    andi a5, a5, ~\mask
    sw a5, 0(s0)
1:  jal ra, cdb_usb_finish
    jal zero, \next
    .endm

    usb_report cdb_usb_basic,    2, cdb_usb_check_nkro
    usb_report cdb_usb_nkro,     4, cdb_usb_check_consumer
    usb_report cdb_usb_consumer, 8, cdb_usb_check_system
    usb_report cdb_usb_system,  16, cdb_usb_check_mouse

    .section .text.cdb_usb_mouse,"ax",@progbits
    .global cdb_usb_mouse
cdb_usb_mouse:
    jal ra, cdb_usb_write
    bnez a0, 1f
    lw a5, 0(s0)
    li a4, ~0x4000
    and a5, a5, a4
    sw a5, 0(s0)
    /* Consume relative movement only on success. Keep held buttons. */
    sw zero, 2(s1)
    sh zero, 6(s1)
1:  jal ra, cdb_usb_finish
    jal zero, cdb_usb_return

/* BLE and 2.4 GHz share the 16-entry OEM report queue. Only replace the
 * ten HID producers. Leave keepalives, radio service and queue consumers
 * alone. a0..a2 are the original source, type and length (at most 15).
 * a3 is the status-byte AND mask, or zero for the mouse. */
    .macro radio_report name, mask, next=
    .section .text.\name,"ax",@progbits
    .global \name
\name:
    li a3, \mask
    nop
    jal ra, cdb_radio_write
    .ifnb \next
    jal zero, \next
    .endif
    .endm

    radio_report cdb_ble_basic,    ~2
    radio_report cdb_ble_nkro,     ~4
    radio_report cdb_ble_consumer, ~8
    radio_report cdb_ble_system,   ~16, cdb_ble_check_mouse
    radio_report cdb_ble_mouse,      0, cdb_ble_continue
    radio_report cdb_rf_basic,     ~2
    radio_report cdb_rf_nkro,      ~4
    radio_report cdb_rf_consumer,  ~8
    radio_report cdb_rf_system,    ~16, cdb_rf_check_mouse
    radio_report cdb_rf_mouse,       0, cdb_rf_continue

/* Reuse the old success branches. The queue helper returns immediately
 * when full. Restore MIE before running the OEM idle-timer update. */
    .section .text.cdb_radio_write,"ax",@progbits
cdb_radio_write:
    addi sp, sp, -16
    sw ra, 12(sp)
    sw a3, 8(sp)
    csrrci a5, mstatus, 8
    sw a5, 4(sp)
    jal ra, cdb_radio_enqueue
    beqz a0, 1f
    lw a3, 8(sp)
    jal ra, cdb_radio_ack
1:  lw a5, 4(sp)
    andi a5, a5, 8
    csrs mstatus, a5
    lw ra, 12(sp)
    addi sp, sp, 16
    beqz a0, 2f
    jal zero, cdb_radio_activity
2:  ret

    .section .text.cdb_radio_ack,"ax",@progbits
cdb_radio_ack:
    lui a4, %hi(0x80b24)
    bnez a3, 1f
    /* gp+805 bit 6, and six bytes of movement at gp+862. */
    sh zero, %lo(0x80b5e)(a4)
    sh zero, %lo(0x80b60)(a4)
    sh zero, %lo(0x80b62)(a4)
    lbu a5, %lo(0x80b25)(a4)
    andi a5, a5, ~64
    sb a5, %lo(0x80b25)(a4)
    ret
1:  lbu a5, %lo(0x80b24)(a4)
    and a5, a5, a3
    sb a5, %lo(0x80b24)(a4)
    ret

    .section .note.GNU-stack,"",@progbits
