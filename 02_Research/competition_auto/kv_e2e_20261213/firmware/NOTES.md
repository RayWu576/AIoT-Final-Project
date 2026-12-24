# MicroBlaze policy client

The classic 32-bit MicroBlaze client runs in PL local memory. ARM, Linux and
external DRAM are outside this executable. The same policy C sources and
floating-point parameters as short_lead_20261213 are compiled with software
double arithmetic. Keep a separate comparison for processors with hardware FP.
The binary assumes little-endian accesses, a 32-bit multiplier, a barrel
shifter with field extraction, and no interrupts or exceptions. Byte write
enables and half-word reads must work. The reset PC is 0 and SP is 0x1fff0.

## Rebuild and verify

Run from this directory, with Python 3 and the AMD 2025.2 MicroBlaze tools.
On Windows, --bin selects the folder containing mb-gcc.exe if the installation
differs from the default. Without --verify the script regenerates the firmware.
The linker places code and constants below a reserved 16 KiB stack region.
The only BSS variable is a diagnostic route tag written before each use.

~~~sh
python -B build.py --verify
python -B mock.py --cc gcc
python -B mock.py --cc gcc --image 256
~~~

The latter two commands require a host C compiler and the packed cases in
../data. The first host test compiles the same client.c with test-only I/O
callbacks. It checks all 7,296 states for each method with stale tags, a
busy interval, table-word comparisons and plan validation. The second
functional test interprets the generated firmware.mem using a small model of
the subset of integer instructions emitted in this build. It reuses the same
mock for the 256-row pilot. This test is tied to the supplied image, including
the diagnostic scratch address from firmware.lst. Changing compiler or code
may require a new decoder or updated scratch bounds. Neither test exercises
physical LMB timing, VIO, or a real board. Dynamic instruction counts in this
model include synthetic polling and must not be treated as clock cycles or
real latency. The actual board captures hardware timestamps separately.

## Transaction order

The MMIO address starts at 0x40000000. Byte offsets are decimal below.
Read status 0 until ready, then prefix words 4/8/12 and tag 16. Write tagged
BEGIN at 20. Direct waits for the final sample immediately. Validate does
one provisional evaluation, then writes the preparation marker at 24. Four
computes and checks a table before sending its low 16 bits at 24, and the PL
performs selection. All methods poll offset 28 until the high halfword
matches the current tag. Direct and Validate write a final plan ID at 32.
The software waits for the matching result tag at 36 and acknowledges it
at 40. Invalid metadata or policy output triggers the failure register at
44. The final four-candidate result never re-enters the software path.
