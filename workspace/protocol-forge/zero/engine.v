// SPDX-License-Identifier: MIT
`default_nettype none
module loom_engine (
    input wire clk, active, input wire [7:0] pins,
    output reg [3:0] out, oe,
    input wire host, together, input wire [5:0] cmd,
    output reg [6:0] answer,
    input wire [7:0] incoming, input wire dry, output wire take,
    output wire [7:0] outgoing, output wire empty, input wire taken
);
    localparam DRIVE=4'h0, LSB=4'h1, MSB=4'h2, SAMPLE=4'h3,
               WAITPIN=4'h4, IFHI=4'h5, COUNT=4'h6, LOOP=4'h7,
               GET=4'h8, PUT=4'h9, CFG=4'ha, ALU=4'hb,
               BR=4'hc, HALT=4'hd, TAP=4'he, DRAIN=4'hf;

    // Only the contiguous prefix [0, length) can execute.
    reg [23:0] code [0:63];
    reg [23:0] staging;
    reg [6:0] length;
    reg [5:0] pc;
    reg running, fault, timed_out, rejected;
    wire clear = !active || (host && cmd == 6'h10);
    wire start = together || (host && cmd == 6'h12);
    wire stop = host && cmd == 6'h13;
    wire commit = host && cmd == 6'h11;
    wire enqueue = host && cmd[5:4] == 2;
    wire dequeue = host && cmd == 6'h33;
    wire [23:0] ins = code[pc];
    wire [3:0] op = ins[23:20];
    wire [11:0] arg = ins[11:0];
    wire [7:0] imm = arg[7:0];
    wire [3:0] sub = arg[11:8];
    reg [7:0] delay_left, tx, rx, x, y;
    reg [3:0] od;
    reg [15:0] ticks, stamp, waiting, limit;
    reg [31:0] crc, poly;
    reg fold, high_first;
    wire [7:0] head, result;
    wire full_in, empty_in, full_out, empty_out, blocked;
    wire valid = {1'b0,pc} < length;
    wire ready = running && valid && delay_left == 0 && !start && !stop && !clear;
    wire match_pin = pins[arg[11:9]] == arg[8];
    wire expired = limit != 0 && waiting == limit - 1'b1;
    wire more = (arg[11] ? y : x) != 0;
    wire fetch = op == GET || (op == LOOP && more && arg[10]);
    wire send = op == PUT;
    wire stall = (fetch && (arg[9] ? dry : empty_in)) ||
                 (send && (arg[11] ? blocked : full_out)) ||
                 (op == WAITPIN && !match_pin && !(arg[7] && expired));
    wire fire = ready && !stall;
    assign take = fire && fetch && arg[9];
    wire [7:0] fetched = arg[9] ? incoming : head;
    reg [7:0] value;
    always @* begin
        case (arg[10:8])
            0: value = rx;
            1: value = tx;
            2: value = imm;
            3: value = stamp[7:0];
            4: value = stamp[15:8];
            5: value = pins;
            6: value = crc[7:0];
            default: value = {y[3:0],x[3:0]};
        endcase
    end
    loom_fifo input_q(clk, clear, enqueue, fire && fetch && !arg[9],
                      {staging[3:0],cmd[3:0]}, head, full_in, empty_in);
    loom_fifo output_q(clk, clear, fire && send && !arg[11], dequeue,
                       value, result, full_out, empty_out);
    loom_fifo link_q(clk, clear, fire && send && arg[11], taken,
                     value, outgoing, blocked, empty);

    always @* begin
        case (cmd)
            6'h31: answer = {1'b0, pc};
            6'h32: answer = empty_out ? 0 : {3'b0,result[7:4]};
            6'h33: answer = empty_out ? 0 : {3'b0,result[3:0]};
            6'h34: answer = length;
            6'h35: answer = {3'b0,pins[3:0]};
            6'h36: answer = {3'b0,pins[7:4]};
            6'h37: answer = {dry,blocked,empty,full_out,empty_in,ready && stall,valid};
            default: answer = {rejected,fault,timed_out,running,full_in,!empty_out,ready && stall};
        endcase
    end
    always @(posedge clk) begin
        if (clear) begin
            staging <= 0;
            length <= 0;
            rejected <= 0;
        end else begin
            if (host && cmd[5:4] == 0) staging <= {staging[19:0],cmd[3:0]};
            if (commit && !running && !length[6]) begin
                code[length[5:0]] <= staging;
                length <= length + 1'b1;
            end
            if ((commit && (running || length[6])) || (enqueue && full_in) ||
                (dequeue && empty_out)) rejected <= 1;
        end
    end

    wire data_bit = high_first ? tx[7] : tx[0];
    wire serial = (op == TAP || op == DRAIN) ? ~crc[0] :
                  (op == LSB ? tx[0] : op == MSB ? tx[7] : data_bit);
    wire [3:0] level = arg[7:4] ^ ({4{serial}} & arg[3:0]);
    wire sampled = pins[arg[2:0]];
    wire feedback = crc[0] ^ (op == SAMPLE ? sampled : serial);
    wire [31:0] folded = {1'b0,crc[31:1]} ^ (feedback ? poly : 32'b0);
    reg condition;
    always @* begin
        case (sub)
            0: condition = 1;
            1: condition = tx == 0;
            2: condition = rx == 0;
            3: condition = data_bit;
            4: condition = !empty_in;
            5: condition = !dry;
            6: condition = timed_out;
            7: condition = tx == rx;
            8: condition = crc == 0;
            9: condition = ^rx;
            10: condition = x == 0;
            11: condition = y == 0;
            default: condition = 0;
        endcase
    end
    always @(posedge clk) begin
        if (clear || start || stop) begin
            running <= start && !clear;
            fault <= 0;
            timed_out <= 0;
            pc <= 0;
            delay_left <= 0;
            {out,oe,od} <= 0;
            {tx,rx,x,y} <= 0;
            {ticks,stamp,waiting,limit} <= 0;
            crc <= 32'hffffffff;
            poly <= 32'hedb88320;
            fold <= 0;
            high_first <= 0;
        end else if (running) begin
            ticks <= ticks + 1'b1;
            if (delay_left != 0) delay_left <= delay_left - 1'b1;
            else if (!valid) begin
                fault <= 1;
                running <= 0;
                oe <= 0;
            end else if (stall) begin
                if (op == WAITPIN) waiting <= waiting + 1'b1;
            end else begin
                pc <= pc + 1'b1;
                delay_left <= ins[19:12];
                waiting <= 0;
                case (op)
                    DRIVE, LSB, MSB, TAP, DRAIN: begin
                        // Register both controls. An open-drain pin always has OUT=0.
                        out <= level & ~od;
                        oe <= sub & ~(od & level);
                        if (op == LSB) tx <= {1'b0,tx[7:1]};
                        if (op == MSB) tx <= {tx[6:0],1'b0};
                        if (fold && (op == LSB || op == MSB)) crc <= folded;
                        if (op == DRAIN) crc <= {1'b0,crc[31:1]};
                    end
                    SAMPLE: begin
                        rx <= arg[3] ? {rx[6:0],sampled} : {sampled,rx[7:1]};
                        if (arg[4]) crc <= folded;
                    end
                    WAITPIN: begin
                        stamp <= ticks;
                        ticks <= 0;
                        if (!match_pin) begin
                            timed_out <= 1;
                            pc <= arg[5:0];
                        end
                    end
                    IFHI: if (match_pin) pc <= arg[5:0];
                    COUNT: if (arg[11]) y <= imm; else x <= imm;
                    LOOP: if (more) begin
                        if (arg[11]) y <= y - 1'b1; else x <= x - 1'b1;
                        if (arg[10]) tx <= fetched;
                        pc <= arg[5:0];
                    end
                    GET: tx <= fetched;
                    PUT: begin end
                    CFG: case (sub)
                        0: od <= imm[3:0];
                        1: limit[7:0] <= imm;
                        2: limit[15:8] <= imm;
                        3: {high_first,fold} <= imm[1:0];
                        4: crc <= {32{imm[0]}};
                        5: poly <= {imm,poly[31:8]};
                        6: rx <= imm;
                        7: begin stamp <= ticks; ticks <= 0; end
                        default: begin end
                    endcase
                    ALU: case (sub)
                        0: tx <= imm;
                        1: tx <= tx ^ imm;
                        2: tx <= tx & imm;
                        3: tx <= tx | imm;
                        4: tx <= tx + imm;
                        5: tx <= rx;
                        6: tx <= pins;
                        7: tx <= {tx[0],tx[7:1]};
                        8: tx <= {tx[6:0],tx[7]};
                        9: tx <= stamp[7:0];
                        10: tx <= crc[7:0];
                        default: begin end
                    endcase
                    BR: if (condition != arg[7]) pc <= arg[5:0];
                    HALT: begin running <= 0; oe <= 0; end
                endcase
            end
        end
    end
endmodule
