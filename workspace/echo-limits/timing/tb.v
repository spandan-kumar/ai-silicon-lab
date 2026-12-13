// SPDX-License-Identifier: MIT
`timescale 1ns/1ps
module tb;
  reg clk=0, rst_n=0, pin=0;
  wire [7:0] pins;
  adversary dut(.*);
  integer n, i, bit_value;
  task tick;
    begin #5; clk=1; #1; #4; clk=0; end
  endtask
  initial begin
    while ($fscanf(32'h80000000,"%d",n)==1) begin
      rst_n=0; pin=0;
      repeat(6) begin tick; if (pins!==0) $fatal(1,"reset"); end
      rst_n=1;
      for (i=0; i<n; i=i+1) begin
        if ($fscanf(32'h80000000,"%d",bit_value)!=1) $fatal(1,"short input");
        pin=bit_value[0];
        tick;
        $write("%02x",pins);
      end
      $display("");
    end
  end
endmodule
