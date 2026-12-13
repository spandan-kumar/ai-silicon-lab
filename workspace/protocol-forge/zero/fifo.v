// SPDX-License-Identifier: MIT
`default_nettype none
module loom_fifo (
    input wire clk, clear, push, pop, input wire [7:0] data,
    output wire [7:0] front, output wire full, empty
);
    reg [7:0] mem [0:7];
    reg [3:0] rd, wr;
    assign empty = rd == wr;
    assign full = rd == (wr ^ 4'h8);
    assign front = mem[rd[2:0]];

    always @(posedge clk) begin
        if (clear) begin
            rd <= 0;
            wr <= 0;
        end else begin
            if (push && !full) begin
                mem[wr[2:0]] <= data;
                wr <= wr + 1'b1;
            end
            if (pop && !empty) rd <= rd + 1'b1;
        end
    end
endmodule
