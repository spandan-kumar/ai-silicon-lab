// SPDX-License-Identifier: MIT
// Ledger: schedule launches by tapping past rule firings. Only one expiry
// counter per rule is needed because consecutive hits have equal duration.
`default_nettype none
module candidate (
    input wire clk, rst_n, ena, input wire [7:0] ui_in, uio_in,
    output wire [7:0] uo_out, uio_out, uio_oe
);
    wire active = rst_n && ena;
    reg request_meta, request, ack, lock;
    reg [6:0] command;
    reg [121:0] program_bits;
    reg [4:0] chunks;
    reg running;
    wire accept = (ack != request) && !lock;
    wire clear = !active || (accept && command == 7'h40);
    // One lock cycle after acceptance bounds the fastest possible loader.
    // Reaching 21 chunks therefore takes >=41 clocks with running=0.
    always @(posedge clk) begin
        if (!active) begin
            {request_meta,request,ack,lock,command} <= 0;
        end else begin
            {request_meta,request} <= {ui_in[7],request_meta};
            command <= ui_in[6:0];
            lock <= accept;
            if (accept) ack <= request;
        end
        if (clear) begin
            chunks <= 0;
            running <= 0;
        end else if (accept && !running) begin
            if (!command[6] && chunks < 21) begin
                program_bits <= {program_bits[115:0],command[5:0]};
                chunks <= chunks + 1'b1;
            end
            if (command == 7'h41 && chunks == 21) running <= 1;
        end
    end
    assign uo_out = {ack,running,1'b0,chunks};
    assign uio_oe = active && running ? 8'h06 : 0;

    reg meta, pin;
    reg [5:0] width;
    reg state_bit, valid;
    reg [2:0] index;
    wire [7:0] match_row;
    wire [7:0] next_state;
    wire [1:0] symbol = {1'b0, width > program_bits[5:0]}
                      + {1'b0, width > program_bits[11:6]}
                      + {1'b0, width > program_bits[17:12]};
    // External falling edge F is consumed at F+2. Capture the row at
    // F+2 and commit state at F+3, before the next legal fall (>= F+3).
    always @(posedge clk) begin
        if (!running || clear) begin
            {meta,pin,width,state_bit,valid,index} <= 0;
        end else begin
            {meta,pin} <= {uio_in[0],meta};
            width <= pin ? width + 1'b1 : 0;
            valid <= !pin && (width != 0);
            index <= {state_bit,symbol};
            if (valid) state_bit <= |(match_row & next_state);
        end
    end

    wire [7:0] lane1, lane2;
    genvar r;
    generate for (r=0; r<8; r=r+1) begin : rows
        wire [12:0] rule = program_bits[18 + r*13 +: 13];
        assign next_state[r] = rule[12];
        assign match_row[r] = index == r;
        // History always shifts, even during reset. The minimum load time
        // above flushes every old bit before any arm, so no reset muxes.
        reg [31:0] history;
        always @(posedge clk)
            history <= {history[30:0],running && valid && match_row[r]};
        // Slot zero launches at F+4. Slots are indexed by (delay-4).
        wire launch = history[rule[9:5]];
        reg [4:0] left;
        wire live = launch || (left != 0);
        always @(posedge clk) begin
            if (!running || clear) left <= 0;
            else if (launch) left <= rule[4:0];  // duration-1
            else if (left != 0) left <= left - 1'b1;
        end
        assign lane1[r] = rule[10] && live;
        assign lane2[r] = rule[11] && live;
    end endgenerate

    reg [1:0] pads;
    always @(posedge clk) begin
        if (!running || clear) pads <= 0;
        else pads <= {|lane2,|lane1};
    end
    assign uio_out = {5'b0,pads,1'b0};
    wire _unused = &{1'b0, uio_in[7:1], program_bits[121:116]};
endmodule
`default_nettype wire
