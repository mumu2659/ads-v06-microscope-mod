ENTRY(setup_gate)
SECTIONS {
  . = 0x805b0580;
  .text : { *(.text*) }
  /DISCARD/ : { *(.MIPS.abiflags) *(.reginfo) *(.pdr) *(.comment) *(.got) *(.mdebug*) *(.note*) }
  ASSERT(SIZEOF(.text) <= 0x480, "control exceeds code window")
}
