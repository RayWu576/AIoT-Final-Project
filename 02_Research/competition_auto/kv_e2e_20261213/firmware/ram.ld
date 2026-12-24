ENTRY(_start)
MEMORY { LMB (rwx) : ORIGIN = 0, LENGTH = 128K }
SECTIONS
{
 .reset 0 : { KEEP(*(.reset)) } > LMB
 .text : ALIGN(16) { *(.text .text.*) } > LMB
 .rodata : ALIGN(8) { *(.rodata .rodata.* .sdata2 .sdata2.*) } > LMB
 .data : ALIGN(8) { *(.data .data.* .sdata .sdata.*) } > LMB
 .bss (NOLOAD) : ALIGN(8) { *(.bss .bss.* .sbss .sbss.*) *(COMMON) } > LMB
 end = .;
 ASSERT(end <= 0x1c000, "stack reserve too small")
 /DISCARD/ : { *(.eh_frame .eh_frame.* .comment .note .note.*) }
}
