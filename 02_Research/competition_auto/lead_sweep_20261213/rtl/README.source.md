# Registered selection in either arrival order

This standalone SystemVerilog experiment asks whether a four-entry table must be ready before the final sample. The selector stores whichever event arrives first. It registers a plan on the next rising edge after both are present, including simultaneous arrival.

The preparation times are from 256 KV260 four-candidate trials. The new selector and all eleven launch offsets were tested in XSim 2025.2. There was no new board programming, synthesis, place-and-route, ARM transfer, or external controller acknowledgement. Table contents and traffic observations are replay inputs. The candidate generator itself is outside this simulation.

## Timing model

Time starts at the preparation launch. Each trial has a new nonzero 16-bit tag. All timestamps are 32-bit clock counts without wrap in a trial. The model uses nominal f = 48,249,884.87421182 Hz and launch lead L in milliseconds.

- D = round(L f / 1000) is the deadline.
- S = D - 482499 is the final sample, held at 10 ms before the deadline.
- P = pre_ticks is the measured preparation duration for this slot.
- R = max(P, S) + 1 is the registered plan tick. A plan with R <= D is eligible.

Only the preparation start changes. No final observation moves earlier when L increases. Reusing P for every lead assumes unchanged preparation workload and duration. Input timing at new offsets has not been measured. Sharing a slot across eleven leads yields paired comparisons, not 2,816 independent traffic trials.

| Launch lead (ms) | P > S | P > S and R <= D | R > D |
|---:|---:|---:|---:|
| 1000 | 0 | 0 | 0 |
| 500 | 0 | 0 | 0 |
| 300 | 0 | 0 | 0 |
| 288 | 0 | 0 | 0 |
| 287 | 4 | 4 | 0 |
| 280 | 46 | 46 | 0 |
| 278 | 59 | 59 | 0 |
| 277 | 69 | 65 | 4 |
| 275 | 78 | 69 | 9 |
| 250 | 138 | 4 | 134 |
| 100 | 150 | 0 | 150 |

Each row uses the same 256 slots. Of 544 table arrivals after the sample, 247 still produced an eligible result and 297 missed the deadline. Across the tested leads 278 ms is the smallest with zero observed misses at nominal frequency. Its tightest margin is 20,340 ticks (about 0.422 ms). It does not guarantee operation under clock variation or unmeasured delays. The 10 ms observation offset and the 278 ms preparation lead refer to different events.

## Interface and tests

- Arm one trial with start while idle, before any data. Present each event as a one-cycle pulse on the same clock. Use an increasing now_tick and never reuse a tag while obsolete packets with that tag can still arrive.
- The selector rejects stale IDs, duplicates, table IDs outside 0 through 8, starts while busy, zero launch tags and expired starts. The two inputs are checked independently. A malformed table cannot discard a valid simultaneous sample. Synchronous reset cancels the trial.
- A consumer can act only on result_valid AND eligible. A late output is retained for diagnostics. The deadline_miss pulse occurs at D when there is no complete pair registered on the prior edge. If an input never arrives the module remains busy until reset. Fallback control and output buffering are external.
- The bench skips idle time between events and drives absolute timestamps. Arrival order, simultaneous edges, the first edge after both inputs, and relevant deadline edges are retained. The simulator run duration has no physical latency interpretation. Directed tests cover adjacent arrivals, on-deadline output, late arrivals, stale and duplicate events, malformed tables, reset and invalid launches.

## Reproduction

Run from this folder with Python 3, assertions enabled. The first command verifies the included results without XSim. The second creates a new simulation with fresh scratch and export directories. Use short, writable paths. The default Windows tool root is C:/AMDDesignTools/2025.2. Override it with --amd if needed. The local shim supplies a compatible linker image base to Windows XSim in the scratch directory only.

~~~powershell
python -B run.py --verify evidence
python -B run.py --work C:/Temp/elastic_run_01 --export C:/Temp/elastic_results_01
~~~

By default run.py reads ../../kv_e2e_20261213 when available. To regenerate the vectors from another dataset location use --input PATH_TO_KV_E2E. In its absence the standalone package reuses evidence/events.mem. Verification with the original dataset also checks that the stored vectors match a fresh reconstruction.

- board/trials.csv supplies pre_ticks for method four. data/order.csv joins slot to source_row in data/inputs.csv.
- Green times (12, 16, 8, 14, 10, 13, 11, 15, 9) map to IDs 0 through 8. Fields n00, n01, n10 and n11 supply the four nibbles, least significant first. When premask is nonzero, preparation skips the table and the retained mask selects the override. Masks 01, 10 and 11 select IDs 2, 1 and 0. With mask 00, b10 indexes the table. The expected y10 is used for checking only.
- Each events.mem line is a 128-bit hex word. From most to least significant the widths are 8 padding, 16 lead_ms, 16 slot, 32 P, 32 D, 16 table, 4 observation (m10 above b10), 4 expected ID.
- evidence/rtl_events.csv contains all XSim output records. evidence/rtl_summary.csv contains the counts and evidence/xsim_stdout.log contains both success markers. Python independently checks selection, timing, eligibility and counts.

