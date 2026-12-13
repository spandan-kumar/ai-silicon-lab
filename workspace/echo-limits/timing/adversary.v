// SPDX-License-Identifier: MIT
// Simulation target for timing-parity. Two channels each issue pulses.
// The response latch toggles once per arrival, so even parity cancels.
`default_nettype none
module adversary(
    input wire clk, rst_n, pin,
    output wire [7:0] pins
);
    reg [4:0] width;
    reg [31:0] slow;
    reg [4:0] fast;
    wire fall = !pin && width != 0;
    always @(posedge clk) begin
        if (!rst_n) begin
            width <= 0;
            slow <= 0;
            fast <= 0;
        end else begin
            if (!pin) width <= 0;
            else if (width < 25) width <= width + 1'b1;
            slow <= {slow[30:0],fall && width < 25};
            fast <= {fast[3:0],fall && width == 25};
        end
    end
    assign pins = {6'b0,slow[31] ^ fast[4],1'b0};
endmodule
`default_nettype wire
