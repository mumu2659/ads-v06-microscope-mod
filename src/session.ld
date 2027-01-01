ENTRY(frame)
SECTIONS {
  . = 0x805b0a20;
  .text : { *(.text*) }
  /DISCARD/ : { *(.MIPS.abiflags) *(.reginfo) *(.pdr) *(.comment) *(.got) *(.mdebug*) *(.note*) }
  ASSERT(SIZEOF(.text) <= 0x5f0, "session exceeds code window")
}
