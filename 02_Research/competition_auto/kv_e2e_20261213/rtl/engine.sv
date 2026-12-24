// Local memory and a synchronous, one-cycle memory-mapped endpoint; no external pins.
module engine #(parameter PILOT=256,FULL=7296)(
 input wire clk,reset,full_mode,input wire [31:0] lead_ticks,
 input wire [12:0] read_index,output wire [31:0] status,info,
 output wire [95:0] log0,log1,log2);
 wire [31:0] ia,da,dw;
 wire ias,das,write,read;
 wire [3:0] be;
 reg ir,dr,io_r;
 wire io=da[31:6]==26'h1000000;
 wire commit=das && write && io && (&be);
 wire [31:0] q;
 reg [31:0] io_data,insn,data;
 (* ram_style="block" *) reg [31:0] ram[0:32767];
 initial $readmemh("firmware.mem",ram);
 always @(posedge clk) begin
   ir<=ias && !reset;dr<=das && !reset;
   io_r<=io;io_data<=q;
   if(ias) insn<=ram[ia[16:2]];
 end
 always @(posedge clk) if(das) begin
   if(write && !io && !reset && da[31:17]==0) begin
     if(be[0]) ram[da[16:2]][7:0]<=dw[7:0];
     if(be[1]) ram[da[16:2]][15:8]<=dw[15:8];
     if(be[2]) ram[da[16:2]][23:16]<=dw[23:16];
     if(be[3]) ram[da[16:2]][31:24]<=dw[31:24];
   end
   data<=ram[da[16:2]];
 end
 wire [31:0] dout=io_r ? io_data:data;
 cpu core(.Clk(clk),.Reset(reset),.Interrupt(1'b0),.Interrupt_Address(32'd0),.Interrupt_Ack(),
  .Instr_Addr(ia),.Instr(insn),.IFetch(),.I_AS(ias),.IReady(ir),.IWAIT(1'b0),.ICE(1'b0),.IUE(1'b0),
  .Data_Addr(da),.Data_Read(dout),.Data_Write(dw),.D_AS(das),.Read_Strobe(read),.Write_Strobe(write),
  .DReady(dr),.DWait(1'b0),.DCE(1'b0),.DUE(1'b0),.Byte_Enable(be));
 measure #(.PILOT(PILOT),.FULL(FULL)) mon(.clk(clk),.reset(reset),.full_mode(full_mode),.lead_ticks(lead_ticks),
  .read_index(read_index),.we(commit),.addr(da[5:0]),.wd(dw),.q(q),.status(status),.info(info),.log0(log0),.log1(log1),.log2(log2));
endmodule
