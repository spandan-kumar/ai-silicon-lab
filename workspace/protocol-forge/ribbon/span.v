// SPDX-License-Identifier: MIT
// Observe one arbitrary future clock. Compute its membership by displacement
// from the lower endpoint, independent of the RTL's two comparator banks.
module span_miter (
    input clk, rst_n, ena,
    input [7:0] ui_in, uio_in,
    input [5:0] position,
    output ok
);
    wire [57:0] ribbon0, ribbon1;
    wire [4:0] lo;
    wire [5:0] hi;
    wire [1:0] mask;
    wire running, active, clear;
    candidate dut (
        .clk(clk), .rst_n(rst_n), .ena(ena), .ui_in(ui_in), .uio_in(uio_in),
        .ribbon0(ribbon0), .ribbon1(ribbon1), .mask(mask), .lo(lo), .hi(hi),
        .running(running), .active(active), .clear(clear)
    );

    wire [6:0] displacement = {1'b0,position} - {2'b0,lo};
    wire [6:0] length = {1'b0,hi} - {2'b0,lo};
    wire [58:0] future0 = {1'b0,ribbon0};
    wire [58:0] future1 = {1'b0,ribbon1};
    wire [5:0] successor = position + 1'b1;
    wire [1:0] existing = {future1[successor],future0[successor]};

    reg valid;
    reg [5:0] watch;
    reg [1:0] prediction;
    always @(posedge clk) begin
        valid <= position < 58 && hi <= 58 && hi >= {1'b0,lo};
        watch <= position;
        if (!active || clear || !running)
            prediction <= 0;
        else
            prediction <= existing | (displacement < length ? mask : 0);
    end
    assign ok = !valid || prediction == {ribbon1[watch],ribbon0[watch]};
endmodule
