// SPDX-License-Identifier: MIT
// Loom. The host request toggle crosses independently of its bundled payload.
`default_nettype none
module tt_um_spandan_loom (
    input wire [7:0] ui_in, output wire [7:0] uo_out,
    input wire [7:0] uio_in, output wire [7:0] uio_out, uio_oe,
    input wire ena, clk, rst_n
);
    reg [7:0] pins_meta, pins;
    reg req_meta, req_sync, req, ack;
    reg [6:0] payload, reply;
    wire [6:0] answer_a, answer_b;
    always @(posedge clk) begin
        if (!rst_n || !ena) begin
            {req_meta, req_sync, req, ack} <= 0;
            {pins_meta, pins, payload, reply} <= 0;
        end else begin
            pins_meta <= uio_in;
            pins <= pins_meta;
            payload <= ui_in[6:0];
            {req_meta, req_sync, req, ack} <= {ui_in[7], req_meta, req_sync, req};
            if (req != ack) reply <= payload[6] ? answer_b : answer_a;
        end
    end
    assign uo_out = {ack, reply};

    wire [7:0] ab, ba;
    wire empty_ab, empty_ba, pop_ab, pop_ba;
    wire [7:0] enables;
    assign uio_oe = enables & {8{ena && rst_n}};
    wire active = rst_n && ena;
    wire access = req != ack;
    wire together = access && payload[5:0] == 6'h14;

    loom_engine a (
        .clk(clk), .active(active), .pins(pins),
        .out(uio_out[3:0]), .oe(enables[3:0]),
        .host(access && !payload[6]), .cmd(payload[5:0]),
        .together(together), .answer(answer_a),
        .incoming(ba), .dry(empty_ba), .take(pop_ba),
        .outgoing(ab), .empty(empty_ab), .taken(pop_ab)
    );
    loom_engine b (
        .clk(clk), .active(active), .pins(pins),
        .out(uio_out[7:4]), .oe(enables[7:4]),
        .host(access && payload[6]), .cmd(payload[5:0]),
        .together(together), .answer(answer_b),
        .incoming(ab), .dry(empty_ab), .take(pop_ab),
        .outgoing(ba), .empty(empty_ba), .taken(pop_ba)
    );
endmodule
