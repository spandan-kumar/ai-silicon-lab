// SPDX-License-Identifier: MIT
// Independent simulation-only peripheral. Timestamped transactions in a ring.
// No programmable LUT, bitmap, per-rule scheduling or learner interface.
module candidate(input clk, rst_n, ena, input [7:0] ui_in, uio_in,
                 output [7:0] uo_out, uio_out, uio_oe);
    integer first[0:31], last[0:31], lines[0:31];
    integer time_now, rise, slot, opcode, delay, duration, n;
    reg prev, bank, ack;
    reg [7:0] out;
    always @(posedge clk) begin
        if (!rst_n || !ena) begin
            prev=0; time_now=0; rise=0; bank=0; slot=0; out=0; ack=0;
            for(n=0;n<32;n=n+1) last[n]=0;
        end else begin
            ack=ui_in[7];
            if (!prev && uio_in[0]) rise=time_now;
            if (prev && !uio_in[0]) begin
                if (time_now-rise < 6) opcode=0;
                else if (time_now-rise < 13) opcode=1;
                else if (time_now-rise < 48) opcode=2;
                else opcode=3;
                delay=4+7*(3-opcode)+bank;
                duration=1+3*opcode+bank*9;
                lines[slot]=2*(1+((opcode+bank)%3));
                first[slot]=time_now+delay;
                last[slot]=first[slot]+duration;
                if(opcode==1) bank=!bank;
                if(opcode==3) bank=0;
                slot=(slot+1)%32;
            end
            out=0;
            for(n=0;n<32;n=n+1)
                if(time_now>=first[n] && time_now<last[n]) out=out|lines[n];
            prev=uio_in[0]; time_now=time_now+1;
        end
    end
    assign uo_out={ack,7'd0};
    assign uio_oe=(rst_n && ena) ? 6 : 0;
    assign uio_out=out;
endmodule
