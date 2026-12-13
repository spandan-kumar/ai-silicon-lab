// SPDX-License-Identifier: MIT
`timescale 1ns/1ps
`default_nettype none
module tb;
    reg clk, rst_n, pin;
    wire [7:0] pins;
    integer ch;
    adversary dut (.*);
    task tick;
        begin #4 clk = 1; #1; #4 clk = 0; #1; end
    endtask
    initial begin
        clk = 0;
        while (!$feof(32'h80000000)) begin
            pin = 0;
            rst_n = 0;
            repeat (6) tick;
            if (pins !== 0) $fatal(1, "unclean reset");
            rst_n = 1;
            ch = $fgetc(32'h80000000);
            while (ch == 48 || ch == 49) begin
                pin = ch == 49;
                tick;
                $write("%02x",pins);
                ch = $fgetc(32'h80000000);
            end
            if (ch == 10) begin $display(""); $fflush(); end
            else if (ch != -1) $fatal(1, "bad input");
        end
    end
endmodule
`default_nettype wire
