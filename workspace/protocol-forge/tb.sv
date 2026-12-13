// SPDX-License-Identifier: MIT
// Each transaction is a fresh load. The chip never sees future test samples.
`timescale 1ns/1ps
module tb;
  reg clk=0, rst_n=0, ena=1;
  reg [7:0] ui_in=0, uio_in=0;
  wire [7:0] uo_out, uio_out, uio_oe;
  candidate dut(.*);
  integer n, m, i, j, v, cycles;
  localparam STDIN=32'h80000000;
  task tick;
    begin #12 clk=1; #1; #11 clk=0; #1; end
  endtask
  task read_int;
    begin if ($fscanf(STDIN,"%d",v)!=1) $fatal(1,"short input"); end
  endtask
  initial begin
    while ($fscanf(STDIN,"%d",n)==1) begin
      if(n<0) $finish;
      ui_in=0; uio_in=0; rst_n=0; ena=1;
      repeat(6) tick;
      if(uio_oe!==0 || uo_out[7]!==0) $fatal(1,"unsafe reset");
      rst_n=1; repeat(5) tick;
      cycles=0;
      for(i=0;i<n;i=i+1) begin
        read_int;
        ui_in={~ui_in[7],v[6:0]};
        j=0;
        while(uo_out[7]!==ui_in[7] && j<12) begin tick; j=j+1; end
        if(j==0 || uo_out[7]!==ui_in[7]) $fatal(1,"ack error at command %0d",i);
        cycles=cycles+j;
      end
      repeat(12) tick;
      read_int; m=v;
      $write("TRACE %0d ",cycles);
      for(i=0;i<m;i=i+1) begin
        read_int; uio_in=v[7:0]; tick;
        $write("%02x%02x",uio_oe,uio_out);
      end
      ena=0; tick;
      if(uio_oe!==0) $fatal(1,"unsafe deselection");
      $display(""); $fflush();
    end
  end
endmodule
