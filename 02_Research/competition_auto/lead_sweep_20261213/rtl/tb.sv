module tb;
 reg clk=0,rst=1,start=0,sample_valid=0,table_valid=0;
 always #5 clk=~clk;
 reg [31:0] now_tick=0,deadline_tick=0;
 reg [15:0] start_id=0,sample_id=0,table_id=0,table_word=0;
 reg [3:0] sample_data=0;
 wire busy,reject,result_valid,eligible,deadline_miss;
 wire [15:0] result_id;
 wire [31:0] result_tick;
 wire [3:0] result_plan;
 elastic_selector dut(.*);
 reg [127:0] vectors[0:2815];
 integer total=0,miss=0,late_table=0,caught=0,idx,g,i;
 reg [15:0] lead,slot;
 reg [31:0] p,d,s;
 reg [3:0] obs,y;
 reg [15:0] candidates;
 integer csv,trace;
 // Each call sets signals before one rising edge, then checks registered outputs.
 task automatic step(input [31:0] t,input bit st,input bit sa,input bit ta,
                     input bit rej,input bit mv,input bit expired);
  begin
   now_tick=t;start=st;sample_valid=sa;table_valid=ta;
   @(negedge clk);
   if(reject!==rej || result_valid!==mv || deadline_miss!==expired ||
      eligible!==(mv && t<=deadline_tick))
     $fatal(1,"bad handshake t=%0d id=%0d got=%b%b%b%b",t,start_id,reject,result_valid,deadline_miss,eligible);
  end
 endtask
 task automatic trial(input [15:0] id,input [31:0] pt,input [31:0] st,input [31:0] dt,
                     input [15:0] word,input [3:0] sm,input [3:0] truth);
  reg [31:0] final_tick;
  begin
    if(pt==0 || st==0 || st>=dt) $fatal(1,"test data invalid");
    final_tick=((pt>st)?pt:st)+1;
    start_id=id;deadline_tick=dt;sample_id=id;table_id=id;
    sample_data=sm;table_word=word;
    step(0,1,0,0,0,0,0);
    if(busy!==1) $fatal(1,"failed to arm");
    if(pt<st) begin
      step(pt,0,0,1,0,0,0);
      table_word=16'hffff;
      step(st,0,1,0,0,0,0);
    end else if(pt==st) begin
      step(st,0,1,1,0,0,0);
    end else begin
      step(st,0,1,0,0,0,0);
      sample_data=sm ^ 4'hf;
      if(pt>dt) step(dt,0,0,0,0,0,1);
      step(pt,0,0,1,0,0,pt==dt);
    end
    sample_data=sm^4'hf;table_word=16'hffff;
    step(final_tick,0,0,0,0,1,0);
    if(busy!==0 || result_plan!==truth || result_id!==id || result_tick!==final_tick)
      $fatal(1,"plan/time mismatch id=%0d got=%h need=%h",id,result_plan,truth);
  end
 endtask
 initial begin
   repeat(4) @(negedge clk);rst=0;
   // Table earlier by 1, simultaneous, later by 1, at deadline, after deadline.
   trial(16'd60000,7,8,10,16'h4321,4'h2,4'd3);
   trial(16'd60001,8,8,10,16'h4321,4'h1,4'd2);
   trial(16'd60002,9,8,10,16'h4321,4'h0,4'd1);
   trial(16'd60003,10,8,10,16'h4321,4'h3,4'd4);
   trial(16'd60004,11,8,10,16'h4321,4'ha,4'd1);
   step(13,0,1,1,1,0,0); // old inputs after retirement
   start_id=60005;deadline_tick=30;
   step(0,1,0,0,0,0,0);
   sample_id=60004;table_id=60004;table_word=16'h4321;
   step(1,0,1,1,1,0,0); // stale trial IDs
   step(2,1,0,0,1,0,0); // nested start
   sample_id=60005;table_id=60005;sample_data=4'h0;table_word=16'hf321;
   step(3,0,1,1,1,0,0); // invalid table, valid sample
   table_word=16'h4321;sample_data=4'h3;
   step(4,0,1,1,1,0,0); // duplicate sample cannot replace the first
   step(5,0,0,0,0,1,0);
   if(result_plan!==1 || result_id!==60005) $fatal(1,"stale/duplicate handling");
   start_id=60006;table_id=60006;
   step(0,1,0,0,0,0,0);
   step(1,0,0,1,0,0,0);
   rst=1;step(2,0,0,0,0,0,0);rst=0;
   if(busy!==0) $fatal(1,"reset did not cancel");
   sample_id=60006;
   step(3,0,1,0,1,0,0);
   trial(16'd60007,6,5,10,16'h3333,4'h0,4'd3);
   start_id=0;deadline_tick=5;
   step(0,1,0,0,1,0,0); // reserved ID
   start_id=60008;
   step(5,1,0,0,1,0,0); // expired start
   if(busy!==0) $fatal(1,"invalid start accepted");
   sample_id=60008;table_id=60008;table_word=16'h1234;sample_data=0;
   step(0,1,0,0,0,0,0);
   step(1,0,0,1,0,0,0);
   step(2,0,0,0,0,0,0);
   table_word=16'h2222;
   step(3,0,1,1,1,0,0); // duplicate table plus valid sample
   step(4,0,0,0,0,1,0);
   if(result_plan!==4 || result_id!==60008) $fatal(1,"table overwritten");
   step(5,0,0,0,0,0,0);
   $display("DIRECTED_PASS adjacent simultaneous on_time late stale duplicate malformed reset invalid_start");
   $readmemh("events.mem",vectors);
   csv=$fopen("rtl_summary.csv","w");
   trace=$fopen("rtl_events.csv","w");
   if(!csv||!trace)$fatal(1,"output files");
   $fdisplay(csv,"lead_ms,n,not_staged_by_sample,recovered,deadline_misses");
   $fdisplay(trace,"lead_ms,slot,table_tick,sample_tick,deadline_tick,plan_tick,plan_id,eligible");
   for(g=0;g<11;g=g+1) begin
     miss=0;late_table=0;caught=0;
     for(i=0;i<256;i=i+1) begin
       idx=256*g+i;
       {lead,slot,p,d,candidates,obs,y}=vectors[idx][119:0];
       s=d-482499;
       if(slot!==i || (^vectors[idx]===1'bx)) $fatal(1,"missing row");
       trial(idx+1,p,s,d,candidates,obs,y);
       late_table=late_table+(p>s);
       if(p>s && eligible) caught=caught+1;
       if(!eligible) miss=miss+1;
       total=total+1;
       $fdisplay(trace,"%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d",lead,slot,p,s,d,result_tick,result_plan,eligible);
     end
     $fdisplay(csv,"%0d,256,%0d,%0d,%0d",lead,late_table,caught,miss);
     $display("LEAD %0d rows=256 not_ready=%0d recovered=%0d missed=%0d",lead,late_table,caught,miss);
   end
   $fclose(csv);$fclose(trace);
   if(total!=2816) $fatal(1,"incomplete sweep");
   $display("SELECTOR_PASS traces=%0d",total);
   $finish;
 end
 initial #2000000 $fatal(1,"timeout");
endmodule
