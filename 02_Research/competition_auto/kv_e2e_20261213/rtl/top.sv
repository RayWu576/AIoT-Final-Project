// No package pins, PS reset, or boot flash accesses. Observe the monitor via VIO.
// The configuration oscillator is a functional test source, not a time standard.
module e2e_top;
  wire raw_clk, clk, eos;
  STARTUPE3 #(.PROG_USR("FALSE")) start (
    .CFGCLK(), .CFGMCLK(raw_clk), .DI(), .EOS(eos), .PREQ(),
    .DO(4'h0), .DTS(4'hf), .FCSBO(1'b1), .FCSBTS(1'b1),
    .GSR(1'b0), .GTS(1'b0), .KEYCLEARB(1'b1), .PACK(1'b0),
    .USRCCLKO(1'b0), .USRCCLKTS(1'b1), .USRDONEO(1'b1), .USRDONETS(1'b1));
  BUFG clk_buf (.I(raw_clk),.O(clk));
  (* ASYNC_REG="TRUE" *) reg [2:0] started = 0;
  always @(posedge clk) started <= {started[1:0],eos};

  (* KEEP="TRUE" *) wire e2e_reset,e2e_full;
  (* KEEP="TRUE" *) wire [12:0] e2e_index;
  (* KEEP="TRUE" *) wire [31:0] e2e_gap;
  (* KEEP="TRUE" *) wire [31:0] e2e_status,e2e_info;
  (* KEEP="TRUE" *) wire [95:0] e2e_a,e2e_b,e2e_c;
  (* KEEP="TRUE" *) reg [31:0] e2e_clock=0;
  (* KEEP="TRUE" *) reg [12:0] e2e_echo=0;
  reg [12:0] i1=0,i2=0;
  reg [7:0] startup=8'hff;
  always @(posedge clk) begin
    e2e_clock<=e2e_clock+1;
    i1<=e2e_index;i2<=i1;e2e_echo<=i2;
    if(!started[2]||e2e_reset) startup<=8'hff;
    else startup<={startup[6:0],1'b0};
  end
  engine processor(.clk(clk),.reset(startup[7]),.full_mode(e2e_full),.lead_ticks(e2e_gap),
    .read_index(e2e_index),.status(e2e_status),.info(e2e_info),.log0(e2e_a),.log1(e2e_b),.log2(e2e_c));
  e2e_vio debug_port(.clk(clk),.probe_in0(e2e_status),.probe_in1(e2e_info),
    .probe_in2(e2e_clock),.probe_in3(e2e_a),.probe_in4(e2e_b),.probe_in5(e2e_c),.probe_in6(e2e_echo),
    .probe_out0(e2e_reset),.probe_out1(e2e_full),.probe_out2(e2e_gap),.probe_out3(e2e_index));
endmodule
