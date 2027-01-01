ENTRY(bind)
SECTIONS {
  .bind 0x805b0540 : { *(.bind) }
  .back 0x805b09a0 : { *(.back) }
  /DISCARD/ : { *(.MIPS.abiflags) *(.reginfo) *(.pdr) *(.comment) *(.got) *(.mdebug*) *(.note*) }
  ASSERT(SIZEOF(.bind) <= 0x30, "bind overlaps help")
  ASSERT(SIZEOF(.back) <= 0x60, "back overlaps RTC")
}
