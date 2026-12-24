// Standalone RTL for a single pending trial. No clock dividers, flash or board IO.
// Inputs sampled on a rising edge. The plan is registered one edge after both
// the final sample and the table have been captured. Late outputs are logged,
// never marked eligible. The downstream phase boundary remains external.
module elastic_selector (
 input wire clk, rst,
 input wire [31:0] now_tick,
 input wire start,
 input wire [15:0] start_id,
 input wire [31:0] deadline_tick,
 input wire sample_valid,
 input wire [15:0] sample_id,
 input wire [3:0] sample_data, // mask[1:0], detection[1:0], NS in the MSB
 input wire table_valid,
 input wire [15:0] table_id,
 input wire [15:0] table_word, // four plan IDs, 00 occupies bits 3:0
 output reg busy, reject,
 output reg result_valid, eligible, deadline_miss,
 output reg [15:0] result_id,
 output reg [3:0] result_plan,
 output reg [31:0] result_tick
);
 reg [31:0] due;
 reg [15:0] tag, candidates;
 reg [3:0] sample_q;
 reg have_sample, have_table;
 wire legal=(table_word[3:0]<=8)&&(table_word[7:4]<=8)&&
            (table_word[11:8]<=8)&&(table_word[15:12]<=8);
 wire accept_sample=busy && sample_valid && (sample_id==tag) && !have_sample;
 wire accept_table=busy && table_valid && (table_id==tag) && !have_table && legal;
 wire complete=have_table && have_sample;
 reg [3:0] chosen;
 always @* begin
   case (sample_q[3:2])
    2'b01: chosen=4'd2;
    2'b10: chosen=4'd1;
    2'b11: chosen=4'd0;
    default: case(sample_q[1:0])
      2'd0:chosen=candidates[3:0]; 2'd1:chosen=candidates[7:4];
      2'd2:chosen=candidates[11:8]; default:chosen=candidates[15:12];
    endcase
   endcase
 end
 always @(posedge clk) begin
   if(rst) begin
     busy<=0;reject<=0;result_valid<=0;eligible<=0;deadline_miss<=0;
     due<=0;tag<=0;candidates<=0;sample_q<=0;have_sample<=0;have_table<=0;
     result_id<=0;result_plan<=0;result_tick<=0;
   end else begin
     result_valid<=0;eligible<=0;deadline_miss<=0;
     reject<=(sample_valid && !accept_sample)||(table_valid && !accept_table)||
             (start && (busy || start_id==0 || deadline_tick<=now_tick));
     if(!busy && start && start_id!=0 && deadline_tick>now_tick) begin
       tag<=start_id; due<=deadline_tick; busy<=1; have_sample<=0; have_table<=0;
     end else if(busy) begin
       if(accept_sample) begin sample_q<=sample_data; have_sample<=1; end
       if(accept_table) begin candidates<=table_word; have_table<=1; end
       if(complete) begin
         result_valid<=1; result_id<=tag; result_plan<=chosen;
         result_tick<=now_tick;eligible<=now_tick<=due;busy<=0;
       end
       if(now_tick==due && !complete) deadline_miss<=1;
     end
   end
 end
endmodule
