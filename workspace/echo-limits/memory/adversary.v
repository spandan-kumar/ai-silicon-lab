// SPDX-License-Identifier: MIT
// Independent signal model for memory-bank. The pipeline contains the
// classifications of the preceding seven clocks. OR taps 5,6,7 at the pins.
`default_nettype none
module adversary(input wire clk, input wire rst_n, input wire pin, output wire [7:0] pins);
    reg [5:0] length;
    reg [2:0] phase;
    reg [7:0] a, b;
    wire falling_sample = !pin && length != 0;
    wire second = phase[1];
    wire extended = phase[2] && length >= 23;
    always @(posedge clk) begin
        if (!rst_n) begin
            length <= 0;
            phase <= 3'b001;
            a <= 0;
            b <= 0;
        end else begin
            if (!pin) length <= 0;
            else if (length != 63) length <= length + 1'b1;
            if (falling_sample) phase <= {phase[1:0],phase[2]};
            a <= {a[6:0],falling_sample && !second};
            b <= {b[6:0],falling_sample && (second || extended)};
        end
    end
    assign pins = {5'b0, |b[7:5], |a[7:5], 1'b0};
endmodule
`default_nettype wire
