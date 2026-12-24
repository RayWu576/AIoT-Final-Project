# Launch in a NEW working directory. Source and data remain read-only.
set_param general.maxThreads 4
set src [file normalize [file dirname [info script]]]
set part xck26-sfvc784-2LV-c
if {[file exists generated] || [file exists cases.mem]} {error "Use a fresh directory"}
file copy [file join $src data cases.mem] cases.mem
file copy [file join $src firmware firmware.mem] firmware.mem
create_project -in_memory -part $part
set_property target_language Verilog [current_project]
file mkdir generated
create_ip -name microblaze -vendor xilinx.com -library ip -version 11.0 -module_name cpu -dir [file normalize generated]
set_property -dict {CONFIG.C_ENDIANNESS 1 CONFIG.C_USE_BARREL 1 CONFIG.C_USE_HW_MUL 1 CONFIG.C_USE_DIV 0 CONFIG.C_USE_FPU 0 CONFIG.C_USE_PCMP_INSTR 0 CONFIG.C_USE_MSR_INSTR 0 CONFIG.C_D_LMB 1 CONFIG.C_I_LMB 1 CONFIG.C_DEBUG_ENABLED 0 CONFIG.C_D_AXI 0 CONFIG.C_I_AXI 0} [get_ips cpu]
set_property generate_synth_checkpoint false [get_files *cpu.xci]
generate_target all [get_ips cpu]
create_ip -name vio -vendor xilinx.com -library ip -version 3.0 -module_name e2e_vio -dir [file normalize generated]
set_property -dict {CONFIG.C_NUM_PROBE_IN 7 CONFIG.C_NUM_PROBE_OUT 4 CONFIG.C_PROBE_IN0_WIDTH 32 CONFIG.C_PROBE_IN1_WIDTH 32 CONFIG.C_PROBE_IN2_WIDTH 32 CONFIG.C_PROBE_IN3_WIDTH 96 CONFIG.C_PROBE_IN4_WIDTH 96 CONFIG.C_PROBE_IN5_WIDTH 96 CONFIG.C_PROBE_IN6_WIDTH 13 CONFIG.C_PROBE_OUT0_WIDTH 1 CONFIG.C_PROBE_OUT0_INIT_VAL 0x1 CONFIG.C_PROBE_OUT1_WIDTH 1 CONFIG.C_PROBE_OUT1_INIT_VAL 0x0 CONFIG.C_PROBE_OUT2_WIDTH 32 CONFIG.C_PROBE_OUT2_INIT_VAL 0x0 CONFIG.C_PROBE_OUT3_WIDTH 13 CONFIG.C_PROBE_OUT3_INIT_VAL 0x0} [get_ips e2e_vio]
set_property generate_synth_checkpoint false [get_files *e2e_vio.xci]
generate_target all [get_ips e2e_vio]
foreach f {measure.sv engine.sv top.sv} {read_verilog -sv [file join $src rtl $f]}
synth_design -top e2e_top -part $part -flatten_hierarchy rebuilt
set osc [get_pins -hier -filter {REF_PIN_NAME==CFGMCLK}]
if {[llength $osc]!=1} {error "Expected one configuration oscillator"}
create_clock -name replay_clk -period 10.000 $osc
puts "E2E_SYNTH_PASS [get_debug_cores]"
opt_design
place_design
route_design
report_clocks -file clocks.rpt
report_timing_summary -check_timing_verbose -report_unconstrained -file timing.rpt
report_route_status -file route.rpt
report_bus_skew -file bus_skew.rpt
write_checkpoint -force e2e_routed.dcp
report_utilization -file area.rpt
report_utilization -hierarchical -file hierarchy.rpt
report_drc -file drc.rpt
set setup [get_property SLACK [get_timing_paths -delay_type max -max_paths 1]]
set hold [get_property SLACK [get_timing_paths -delay_type min -max_paths 1]]
puts "E2E_ROUTE part=$part setup=$setup hold=$hold"
if {![string is double -strict $setup] || ![string is double -strict $hold] || $setup<0 || $hold<0} {error "Timing not met"}
write_debug_probes -force e2e.ltx
write_bitstream -force e2e.bit
puts "E2E_BITSTREAM_COMPLETE part=$part"



