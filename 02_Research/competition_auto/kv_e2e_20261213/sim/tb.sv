module tb;
reg clk=0,rst=1;
always #5 clk=~clk;
wire [31:0] status,info;wire [95:0] a,b,c;
reg [12:0] idx=0;
engine #(.PILOT(3)) dut(.clk(clk),.reset(rst),.full_mode(1'b0),.lead_ticks(32'd5000),
.read_index(idx),.status(status),.info(info),.log0(a),.log1(b),.log2(c));
integer t=0;
always @(posedge clk) if(!rst) begin
  t=t+1;
  if(t<18)$display("boot %d %h %h %b %b",t,dut.ia,dut.insn,dut.ias,dut.ir);
  if(dut.commit)$display("WRITE %d addr %x value %x",t,dut.da,dut.dw);
  if(t==2000 && status[19:16]==1)$fatal(1,"no CPU access %h %h %h",dut.ia,dut.insn,dut.da);
  if(status[19:16]==5)$fatal(1,"error %h %h",status,info);
  if(t>50000000)$fatal(1,"timeout %h %h %h",status,info,dut.ia);
end
integer j;
initial begin
 repeat(20)@(negedge clk);rst=0;
 wait(status==32'he2140009);
 for(j=0;j<3;j=j+1)begin
  idx=j;repeat(6)@(negedge clk);$display("RESULT slot=%d a=%h b=%h c=%h",j,a,b,c);
  if(a[31:0]<=1 || b[31:0]<=1 || c[31:0]!==1 || !b[63:32] || !c[63:32] || a[63:32]!==0 ||
   (^a===1'bx)||(^b===1'bx)||(^c===1'bx)||a[71:64]!==b[71:64]||a[71:64]!==c[71:64]||a[67:64]!==a[71:68])
    $fatal(1,"log check failure");
 end
 $display("CPU_SIM_PASS trials=9");$finish;
end
endmodule
