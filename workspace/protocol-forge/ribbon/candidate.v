// SPDX-License-Identifier: MIT
// Ribbon. Each pin has a moving bitmap of its future high clocks.
`default_nettype none
module candidate (
    input wire clk, rst_n, ena,
    input wire [7:0] ui_in, uio_in,
    output wire [7:0] uo_out, uio_out, uio_oe
);
    wire active = ena && rst_n;
    reg req_meta, req_sync, ack;
    reg pin_meta, pin_sync;
    reg [6:0] payload;
    reg running;
    reg [4:0] count;
    reg [129:0] image;

    // Registered bundled payload. The host holds it until ACK matches REQ.
    wire transfer = req_sync != ack;
    wire clear = transfer && payload == 0;
    always @(posedge clk) begin
        if (!active) begin
            {req_meta,req_sync,ack} <= 0;
            {pin_meta,pin_sync} <= 0;
            payload <= 0;
        end else begin
            {req_meta,req_sync,ack} <= {ui_in[7],req_meta,req_sync};
            {pin_meta,pin_sync} <= {uio_in[0],pin_meta};
            payload <= ui_in[6:0];
        end
    end

    // A complete load overwrites every image bit before execution.
    // Count saturates so extra host writes cannot mutate a valid image.
    always @(posedge clk) begin
        if (!active || clear) begin
            count <= 0;
            running <= 0;
        end else if (transfer && !running) begin
            if (payload[6] && count < 22) begin
                image <= {image[123:0],payload[5:0]};
                count <= count + 1'b1;
            end
            if (payload == 1 && count == 22) running <= 1;
        end
    end
    assign uo_out = {ack,1'b0,running,count};

    // No queue or timestamps. The front of each 58-bit register directly
    // drives the current sample. A contribution at F+d spends d-4 shifts
    // reaching that front, including zero shifts when d=4.
    wire [5:0] cut0 = image[117:112];
    wire [5:0] cut1 = image[123:118];
    wire [5:0] cut2 = image[129:124];
    wire [13:0] rows [0:7];
    genvar i;
    generate for (i=0; i<8; i=i+1) begin : decode
        assign rows[i] = image[i*14 +: 14];
    end endgenerate

    reg [5:0] width;
    reg [1:0] symbol;
    reg event_valid, state;
    wire [13:0] row = rows[{state,symbol}];
    reg [1:0] mask;
    reg [4:0] lo;
    reg [5:0] hi;
    reg [57:0] ribbon0, ribbon1;

    // Half-open interval [lo, hi), described as two thermometers.
    wire [57:0] span;
    generate for (i=0; i<58; i=i+1) begin : expand
        if (i < 31) begin : left
            assign span[i] = lo <= i[4:0] && i[5:0] < hi;
        end else begin : right
            assign span[i] = i[5:0] < hi;
        end
    end endgenerate

    always @(posedge clk) begin
        if (!active || clear || !running) begin
            width <= 0;
            symbol <= 0;
            event_valid <= 0;
            state <= 0;
            mask <= 0;
            lo <= 0;
            hi <= 0;
            ribbon0 <= 0;
            ribbon1 <= 0;
        end else begin
            // F+2. pin_sync now contains the first low sample.
            if (!pin_sync) width <= 0;
            else if (width != 63) width <= width + 1'b1;
            event_valid <= !pin_sync && width != 0;
            symbol <= (width <= cut0) ? 0 :
                      (width <= cut1) ? 1 :
                      (width <= cut2) ? 2 : 3;
            // F+3. Read one transition and update the FSM.
            mask <= event_valid ? row[12:11] : 2'b00;
            if (event_valid) begin
                state <= row[13];
                lo <= row[10:6];
                hi <= row[5:0];
            end
            // F+4. Merge the selected interval into both output plans.
            ribbon0 <= {1'b0,ribbon0[57:1]} | (span & {58{mask[0]}});
            ribbon1 <= {1'b0,ribbon1[57:1]} | (span & {58{mask[1]}});
        end
    end

    assign uio_out = {5'b0,ribbon1[0],ribbon0[0],1'b0};
    assign uio_oe = (active && running) ? 8'h06 : 0;
    wire _unused = &{1'b0,uio_in[7:1]};
endmodule
`default_nettype wire
