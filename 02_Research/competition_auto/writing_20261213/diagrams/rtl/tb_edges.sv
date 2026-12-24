// The time unit is illustrative. Every cycle from 0 through 12 is executed.
// Stimuli match the two directed vectors in the selector regression.
module tb_edges;
  reg clk=0, rst=1, start=0, sample_valid=0, table_valid=0;
  reg [31:0] now_tick=0, deadline_tick=10;
  reg [15:0] start_id=0, sample_id=0, table_id=0, table_word=0;
  reg [3:0] sample_data=0;
  wire busy, reject, result_valid, eligible, deadline_miss;
  wire [15:0] result_id;
  wire [3:0] result_plan;
  wire [31:0] result_tick;
  elastic_selector dut(.*);
  integer f;
  always #5 clk=~clk;
  task automatic waveform(input [15:0] ident,input integer p,input [3:0] sm,input [3:0] exp);
    integer t;
    begin
      rst=1;start=0;sample_valid=0;table_valid=0;
      repeat(2) @(negedge clk);
      rst=0;start_id=ident;table_id=ident;sample_id=ident;
      for(t=0;t<=12;t=t+1) begin
        now_tick=t;start=(t==0);sample_valid=(t==8);table_valid=(t==p);
        sample_data=sample_valid ? sm : 4'hf;
        table_word=table_valid ? 16'h4321 : 16'hffff;
        @(posedge clk); #1; // sample after nonblocking assignments
        if(reject!==0 || busy!==(t<p+1) || dut.complete!==(t>=p) ||
           result_valid!==(t==p+1) || eligible!==((t==p+1)&&(t<=10)) ||
           deadline_miss!==((t==10)&&(p>=10))) $fatal(1,"bad control %0d, tick %0d",ident,t);
        if(result_valid && (result_plan!==exp || result_tick!==t || result_id!==ident))
          $fatal(1,"bad plan %0d, tick %0d",ident,t);
        $fdisplay(f,"%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d",
          ident,t,sample_valid,table_valid,dut.have_sample,dut.have_table,
          dut.complete,busy,result_valid,eligible,deadline_miss,result_plan,result_tick);
        @(negedge clk);
      end
    end
  endtask
  initial begin
    f=$fopen("edge_trace.csv","w");
    if(!f)$fatal(1,"no CSV");
    $fdisplay(f,"trial,tick,sample_valid,table_valid,have_sample,have_table,complete,busy,result_valid,eligible,deadline_miss,result_plan,result_tick");
    waveform(16'd60002,9,4'h0,4'd1);
    waveform(16'd60003,10,4'h3,4'd4);
    $fclose(f);
    $display("EDGE_TRACE_PASS n=26 trials=2");
    $finish;
  end
  initial begin #1000; $fatal(1,"timeout"); end
endmodule


