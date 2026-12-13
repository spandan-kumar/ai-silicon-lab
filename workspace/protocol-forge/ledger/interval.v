// SPDX-License-Identifier: MIT
// Algebraic equivalence, one row on one lane, after common F+4 latency.
// This miter compares mathematical kernels, not the complete RTL designs.
`default_nettype none
module interval (
    input wire [57:0] fired,  // bit zero is newest
    input wire [4:0] offset, duration, carry_in,
    output wire ok
);
    wire [5:0] stop = {1'b0,offset} + {1'b0,duration};
    wire [57:0] span;
    genvar i;
    generate for (i=0; i<58; i=i+1) begin : bitmap
        assign span[i] = (offset <= i) && (i < stop);
    end endgenerate
    wire ribbon = |(fired & span);

    // Ignore any launches before these 31 by allowing any legal residual.
    // Process the oldest first, which puts the current launch in bit zero.
    wire [57:0] pending = fired >> offset;
    wire [4:0] left [0:30];
    assign left[30] = carry_in;
    generate for (i=30; i>0; i=i-1) begin : retrigger
        assign left[i-1] = pending[i] ? duration - 1'b1 :
                             (left[i] != 0 ? left[i] - 1'b1 : 0);
    end endgenerate
    wire ledger = pending[0] || (left[0] != 0);
    wire legal = (offset <= 27) && (duration != 0) && (carry_in <= 30);
    assign ok = !legal || (ledger == ribbon);
endmodule
`default_nettype wire
