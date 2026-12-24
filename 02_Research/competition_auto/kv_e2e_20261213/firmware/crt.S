/* No interrupts or exceptions are enabled for the isolated test processor. */
.section .reset,"ax"
.global _start
.type _start,@function
_start:
    addik r1,r0,0x1fff0
    addik r2,r0,0
    addik r13,r0,0
    bralid r15,main
    nop
.Lhalt:
    bri .Lhalt
    nop
.size _start,.-_start
