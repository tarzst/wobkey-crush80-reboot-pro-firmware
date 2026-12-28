OUTPUT_ARCH(riscv)
ENTRY(cdb_hook_physical)
SECTIONS {
  . = 0x2000cccc;
  .text.cdb_hook_reset_common ALIGN(2) : { *(.text.cdb_hook_reset_common) }
  .rodata.callers.0 ALIGN(4) : { *(.rodata.callers.0) }
  .text.cdb_hook_physical ALIGN(2) : { *(.text.cdb_hook_physical) }
  .text.cdb_hook_via ALIGN(2) : { *(.text.cdb_hook_via) }
  ASSERT(. <= 0x2000cd32, "replacement region 0 overflow")
  . = 0x2000da08;
  .text.irq_guard ALIGN(4) : { *(.text) }
  ASSERT(. <= 0x2000da20, "replacement region 1 overflow")
  . = 0x2000da54;
  .text.cdb_macro_empty ALIGN(2) : { *(.text.cdb_macro_empty) }
  ASSERT(. <= 0x2000dad0, "replacement region 2 overflow")
  . = 0x2000db0c;
  .text.cdb_physical ALIGN(2) : { *(.text.cdb_physical) }
  .text.cm_step.constprop.0 ALIGN(2) : { *(.text.cm_step.constprop.0) }
  .text.cch_query.constprop.0 ALIGN(2) : { *(.text.cch_query.constprop.0) }
  .text.keymap_write ALIGN(2) : { *(.text.keymap_write) }
  .text.apply_tap_mods ALIGN(2) : { *(.text.apply_tap_mods) }
  .text.cdb_save_callers ALIGN(2) : { *(.text.cdb_save_callers) }
  ASSERT(. <= 0x2000e75a, "replacement region 3 overflow")
  . = 0x20012c28;
  .text.cdb_via_packet ALIGN(2) : { *(.text.cdb_via_packet) }
  .text.cdb_macro_scan ALIGN(2) : { *(.text.cdb_macro_scan) }
  .text.cdb_reset_common ALIGN(2) : { *(.text.cdb_reset_common) }
  ASSERT(. <= 0x200130b4, "replacement region 4 overflow")
  . = 0x2001326c;
  .text.cdb_hook_synthetic ALIGN(2) : { *(.text.cdb_hook_synthetic) }
  ASSERT(. <= 0x2001327e, "replacement region 5 overflow")
  . = 0x200133c0;
  .text.cdb_ready ALIGN(2) : { *(.text.cdb_ready) }
  ASSERT(. <= 0x20013404, "replacement region 6 overflow")
  . = 0x2001342c;
  .text.cdb_memzero ALIGN(2) : { *(.text.cdb_memzero) }
  ASSERT(. <= 0x2001343c, "replacement region 7 overflow")
  . = 0x20013618;
  .text.cdb_rgb_frame ALIGN(2) : { *(.text.cdb_rgb_frame) }
  ASSERT(. <= 0x20013624, "replacement region 8 overflow")
  . = 0x200136dc;
  .text.cdb_oem_common ALIGN(2) : { *(.text.cdb_oem_common) }
  .text.cdb_rgb_reseed ALIGN(2) : { *(.text.cdb_rgb_reseed) }
  ASSERT(. <= 0x200136f4, "replacement region 9 overflow")
  . = 0x20013748;
  .rodata.characters.1 ALIGN(4) : { *(.rodata.characters.1) }
  .text.cdb_synthetic ALIGN(2) : { *(.text.cdb_synthetic) }
  .text.keymap_read ALIGN(2) : { *(.text.keymap_read) }
  .text.cm_init.constprop.0.isra.0 ALIGN(2) : { *(.text.cm_init.constprop.0.isra.0) }
  ASSERT(. <= 0x20013940, "replacement region 10 overflow")
  . = 0x200139c0;
  .text.emit ALIGN(2) : { *(.text.emit) }
  .text.cdb_reset_begin ALIGN(2) : { *(.text.cdb_reset_begin) }
  ASSERT(. <= 0x20013a30, "replacement region 11 overflow")
  . = 0x20013df8;
  .text.cdb_macro_poll ALIGN(2) : { *(.text.cdb_macro_poll) }
  .text.cdb_macro_chunk ALIGN(2) : { *(.text.cdb_macro_chunk) }
  .text.reset ALIGN(2) : { *(.text.reset) }
  .text.update.constprop.0.isra.0 ALIGN(2) : { *(.text.update.constprop.0.isra.0) }
  .text.cm_cancel.constprop.0.isra.0 ALIGN(2) : { *(.text.cm_cancel.constprop.0.isra.0) }
  .text.cdb_hook_ready ALIGN(2) : { *(.text.cdb_hook_ready) }
  .text.cdb_restore_return ALIGN(2) : { *(.text.cdb_restore_return) }
  ASSERT(. <= 0x200144c2, "replacement region 12 overflow")
  . = 0x2001bd70;
  .rodata.actions.0 ALIGN(4) : { *(.rodata.actions.0) }
  .text.clear_reports ALIGN(2) : { *(.text.clear_reports) }
  ASSERT(. <= 0x2001bdc8, "replacement region 13 overflow")
  . = 0x2001be68;
  .text.cdb_reset_finish ALIGN(2) : { *(.text.cdb_reset_finish) }
  .text.macro_emit.constprop.0 ALIGN(2) : { *(.text.macro_emit.constprop.0) }
  .text.cch_keyboard ALIGN(2) : { *(.text.cch_keyboard) }
  ASSERT(. <= 0x2001c058, "replacement region 14 overflow")
  . = 0x2001c088;
  .text.cdb_key ALIGN(2) : { *(.text.cdb_key) }
  .text.cdb_reset_end ALIGN(2) : { *(.text.cdb_reset_end) }
  ASSERT(. <= 0x2001c1a0, "replacement region 15 overflow")
  . = 0x2001c220;
  .rodata.cch_rc2_builtin_dictionary ALIGN(4) : { *(.rodata.cch_rc2_builtin_dictionary) }
  .text.check_pending ALIGN(2) : { *(.text.check_pending) }
  ASSERT(. <= 0x2001c2d8, "replacement region 16 overflow")
  . = 0x2001c2f0;
  .text.cdb_queue_rgb_save ALIGN(2) : { *(.text.cdb_queue_rgb_save) }
  ASSERT(. <= 0x2001c30c, "replacement region 17 overflow")
  . = 0x2001b66c;
  .text.cdb_usb_consumer ALIGN(2) : { *(.text.cdb_usb_consumer) }
  ASSERT(. <= 0x2001b684, "replacement region 18 overflow")
  . = 0x2001b694;
  .text.cdb_usb_system ALIGN(2) : { *(.text.cdb_usb_system) }
  ASSERT(. <= 0x2001b6a8, "replacement region 19 overflow")
  . = 0x2001b6bc;
  .text.cdb_usb_mouse ALIGN(2) : { *(.text.cdb_usb_mouse) }
  ASSERT(. <= 0x2001b6e0, "replacement region 20 overflow")
  . = 0x2001b6f0;
  .text.cdb_usb_nkro ALIGN(2) : { *(.text.cdb_usb_nkro) }
  ASSERT(. <= 0x2001b708, "replacement region 21 overflow")
  . = 0x2001b710;
  .text.cdb_usb_basic ALIGN(2) : { *(.text.cdb_usb_basic) }
  ASSERT(. <= 0x2001b728, "replacement region 22 overflow")
  . = 0x2001b760;
  .text.cdb_usb_write ALIGN(2) : { *(.text.cdb_usb_write) }
  ASSERT(. <= 0x2001b77e, "replacement region 23 overflow")
  . = 0x20011038;
  .text.cdb_ble_consumer ALIGN(2) : { *(.text.cdb_ble_consumer) }
  ASSERT(. <= 0x20011040, "replacement region 24 overflow")
  . = 0x20011058;
  .text.cdb_ble_system ALIGN(2) : { *(.text.cdb_ble_system) }
  ASSERT(. <= 0x20011064, "replacement region 25 overflow")
  . = 0x20011080;
  .text.cdb_ble_nkro ALIGN(2) : { *(.text.cdb_ble_nkro) }
  ASSERT(. <= 0x20011088, "replacement region 26 overflow")
  . = 0x200110a0;
  .text.cdb_ble_basic ALIGN(2) : { *(.text.cdb_ble_basic) }
  ASSERT(. <= 0x200110a8, "replacement region 27 overflow")
  . = 0x20011190;
  .text.cdb_ble_mouse ALIGN(2) : { *(.text.cdb_ble_mouse) }
  ASSERT(. <= 0x2001119c, "replacement region 28 overflow")
  . = 0x20011450;
  .text.cdb_radio_write ALIGN(2) : { *(.text.cdb_radio_write) }
  ASSERT(. <= 0x2001148c, "replacement region 29 overflow")
  . = 0x200128e0;
  .text.cdb_rf_mouse ALIGN(2) : { *(.text.cdb_rf_mouse) }
  ASSERT(. <= 0x200128ec, "replacement region 30 overflow")
  . = 0x20012918;
  .text.cdb_rf_system ALIGN(2) : { *(.text.cdb_rf_system) }
  ASSERT(. <= 0x20012924, "replacement region 31 overflow")
  . = 0x2001297c;
  .text.cdb_rf_basic ALIGN(2) : { *(.text.cdb_rf_basic) }
  ASSERT(. <= 0x20012984, "replacement region 32 overflow")
  . = 0x200129a0;
  .text.cdb_rf_consumer ALIGN(2) : { *(.text.cdb_rf_consumer) }
  ASSERT(. <= 0x200129a8, "replacement region 33 overflow")
  . = 0x200129c0;
  .text.cdb_rf_nkro ALIGN(2) : { *(.text.cdb_rf_nkro) }
  ASSERT(. <= 0x200129c8, "replacement region 34 overflow")
  . = 0x20012a08;
  .text.cdb_radio_ack ALIGN(2) : { *(.text.cdb_radio_ack) }
  ASSERT(. <= 0x20012a44, "replacement region 35 overflow")
  ASSERT(cdb_physical_handled - cdb_physical_stock == 22, "physical continuations changed")
  .forbidden 0 : { *(.data .data.* .sdata .sdata.* .bss .bss.* .sbss .sbss.* COMMON)
    *(.got .got.* .iplt .rela.*) }
  ASSERT(SIZEOF(.forbidden) == 0, "implicit RAM or unsupported dynamic allocation")
  /DISCARD/ : { *(.comment .riscv.attributes .note.GNU-stack) }
}
