// Isolated trial scheduler for the MicroBlaze/PL build. All timestamps share one clock.
// Staged table is NOT a response: only the registered, selected final plan is counted.
module measure #(parameter PILOT=256, FULL=7296) (
 input wire clk,reset,full_mode,input wire [31:0] lead_ticks,
 input wire [12:0] read_index,
 input wire we,input wire [5:0] addr,input wire [31:0] wd,
 output reg [31:0] q,output wire [31:0] status, output wire [31:0] info,
 output wire [95:0] log0,log1,log2);
 localparam [3:0] FETCH=0, READY=1, RUN=2, WAIT_ACK=3, DONE=4, ERROR=5;
 reg [3:0] state;
 reg [15:0] seq,rows_done;
 reg [12:0] idx;
 reg [1:0] arm;
 reg [1:0] leg;
 reg [31:0] age,pre,lat,release_at;
 reg [15:0] staged;
 reg prepared,valid;
 reg [3:0] sample,plan;
 reg [7:0] fault;
 reg [31:0] gap;
 reg [12:0] last;
 (* ram_style="block" *) reg [107:0] cases [0:7295];
 initial $readmemh("cases.mem",cases);
 reg [107:0] row;
 always @(posedge clk) row<=cases[idx];
 wire [3:0] expect_id=row[103:100];
 wire [3:0] sample_raw=row[99:96];
 reg [3:0] pick;
 always @* begin
   case(sample[3:2])
     2'b01:pick=4'd2;
     2'b10:pick=4'd1;
     2'b11:pick=4'd0;
     default: case(sample[1:0])
       0:pick=staged[3:0];1:pick=staged[7:4];2:pick=staged[11:8];default:pick=staged[15:12];
     endcase
   endcase
 end
 always @* begin
   q=0;
   case(addr)
    0:q={state==DONE || state==ERROR,state==RUN || state==WAIT_ACK,state==READY,27'd0,arm};
    4:q=row[31:0];
    8:q=row[63:32];
    12:q=row[95:64];
    16:q={16'd0,seq};
    28:q=valid?{seq,12'd0,sample}:0;
    36:q=(state==WAIT_ACK)?{16'd0,seq}:0;
    default:q=0;
   endcase
 end
 assign status={8'he2,4'd1,state,rows_done};
 assign info={fault,6'd0,arm,seq};
 wire begun=we && addr==20 && wd=={seq,16'h1};
 wire prep=we && addr==24 && wd[31:16]==seq && arm!=0 && !prepared;
 wire receipt=we && addr==32 && wd[31:16]==seq && wd[15:4]==0 && wd[3:0]<=8 && arm!=2 && (arm==0||prepared) && valid;
 wire ack=we && addr==40 && wd=={seq,16'h2};
 wire table_response=arm==2 && prepared && valid;
 wire [3:0] incoming=table_response?pick:wd[3:0];
 wire [31:0] tick=age+1;
 wire [31:0] lag=tick-release_at;
 wire [1:0] rotate=(arm==2)?0:arm+1'b1;
 // Header is trial tag [31:16], flags 15:12 reserved, 11 changed, 10 recheck, 9:8 arm, 7:4 truth, 3:0 received.
 wire [95:0] record={seq,4'd0,row[105:104],arm,expect_id,plan,pre,lat};
 wire wr=(state==WAIT_ACK)&&ack&&!reset;
 wire [12:0] rd=(state==DONE)?read_index:13'd0;
 genvar g;
 generate for(g=0;g<3;g=g+1) begin : banks
   (* ram_style="ultra" *) reg [95:0] mem [0:7295];
   reg [95:0] rd0,rd1,rd2;
   always @(posedge clk) begin
     if(wr && arm==g) mem[idx]<=record;
     rd0<=mem[rd];rd1<=rd0;rd2<=rd1;
   end
   if(g==0) assign log0=rd2;
   if(g==1) assign log1=rd2;
   if(g==2) assign log2=rd2;
 end endgenerate
 task automatic fail(input [7:0] why); begin fault<=why; state<=ERROR;end endtask
 always @(posedge clk) begin
   if(reset) begin
     state<=FETCH;seq<=1;idx<=0;leg<=0;arm<=0;fault<=0;rows_done<=0;
     valid<=0;age<=0;prepared<=0;staged<=0;sample<=0;plan<=0;release_at<=0;pre<=0;lat<=0;
     gap<=lead_ticks;last<=full_mode ? FULL-1 : PILOT-1;
   end else if(we && addr==44) fail(8'hf0);
   else case(state)
    FETCH: begin valid<=0;prepared<=0;state<=READY;end
    READY: if(we) begin
      if(!begun || gap<64) fail(8'h01);
      else begin
        state<=RUN;age<=0;pre<=0;lat<=0;prepared<=0;staged<=0;valid<=0;
        release_at<=(arm==1)?gap:32'd256;
      end
    end
    RUN: begin
      age<=tick;
      if(tick>32'h3fffffff) fail(8'h02);
      else if(we && !(prep || receipt)) fail(8'h03);
      else begin
        if(prep) begin
          prepared<=1;pre<=tick;staged<=wd[15:0];
          // Four plans can be staged long before the sample. Compress the idle interval only.
          if(arm==2) release_at<=tick+256;
          if(arm==2 && (wd[3:0]>8 || wd[7:4]>8 || wd[11:8]>8 || wd[15:12]>8)) fail(8'h04);
        end
        if(!valid && (arm!=2 || prepared) && tick==release_at) begin valid<=1;sample<=sample_raw;end
        if(receipt || table_response) begin
          lat<=lag;plan<=incoming;
          if(incoming!=expect_id || lag==0) fail(8'h05);
          else state<=WAIT_ACK;
        end
      end
    end
    WAIT_ACK: if(we) begin
      if(!ack) fail(8'h06);
      else begin
        valid<=0;rows_done<=seq;
        if(leg==2 && idx==last) state<=DONE;
        else begin
          seq<=seq+1;state<=FETCH;
          if(leg==2) begin leg<=0;idx<=idx+1;arm<=(arm==0)?2:arm-1'b1;end
          else begin leg<=leg+1;arm<=rotate;end
        end
      end
    end
    DONE:state<=DONE;
    ERROR:state<=ERROR;
    default:fail(8'hff);
   endcase
 end
endmodule

