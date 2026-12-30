// Ported from 2AMLogic/sky130-adpll@c3a74244b80b2d77a108ad1b525f06c2373870ea
// rtl/adpll_loop_filter.v. Logic unchanged; comments only.
//
// Digital PI loop filter.
// code = MID + (err >>> KP_SHIFT) + (integ >>> KI_SHIFT); integ += err.
// Kp = 2^-KP_SHIFT, Ki = 2^-KI_SHIFT. `code` uses the integrator value from
// before this sample. PROVISIONAL: widths and shifts are upstream
// placeholders; no SG13G2 target has been ratified for them.
`timescale 1ns/1ps
`default_nettype none
module adpll_loop_filter #(
    parameter ERR_W    = 9,   // provisional
    parameter INT_W    = 24,  // provisional
    parameter CODE_W   = 14,  // 12 b DCO code + 2 b dither fraction
    parameter KP_SHIFT = 3,   // provisional
    parameter KI_SHIFT = 9    // provisional
) (
    input  wire                    clk,
    input  wire                    rst_n,
    input  wire                    en,    // one pulse per phase-detector result
    input  wire [ERR_W-1:0]        err,   // signed two's complement
    output reg  [CODE_W-1:0]       code   // unsigned, mid-code after reset
);
    localparam W = 32;
    localparam signed [W-1:0] MID  = 32'sd1 <<< (CODE_W - 1);
    localparam signed [W-1:0] CMAX = (32'sd1 <<< CODE_W) - 32'sd1;
    localparam signed [INT_W-1:0] IMAX = {1'b0, {(INT_W-1){1'b1}}};
    localparam signed [INT_W-1:0] IMIN = {1'b1, {(INT_W-1){1'b0}}};

    reg  signed [INT_W-1:0] integ;
    wire signed [W-1:0] err_x   = {{(W-ERR_W){err[ERR_W-1]}}, err};
    wire signed [W-1:0] integ_x = {{(W-INT_W){integ[INT_W-1]}}, integ};

    // Integrator update, saturating at +/- full scale (W is wide enough that
    // the sum cannot wrap before the clamp).
    wire signed [W-1:0] isum = integ_x + err_x;
    // Concatenations are unsigned, so sign-extend explicitly to W bits before
    // comparing. These are localparams rather than nets, so synthesis does not
    // keep them as public wires.
    localparam signed [W-1:0] IMAX_X = {{(W-INT_W){IMAX[INT_W-1]}}, IMAX};
    localparam signed [W-1:0] IMIN_X = {{(W-INT_W){IMIN[INT_W-1]}}, IMIN};
    wire signed [INT_W-1:0] inext =
        (isum > IMAX_X) ? IMAX :
        (isum < IMIN_X) ? IMIN :
        isum[INT_W-1:0];

    wire signed [W-1:0] raw = MID + (err_x >>> KP_SHIFT) + (integ_x >>> KI_SHIFT);
    wire [CODE_W-1:0] raw_clamped =
        (raw < 0)     ? {CODE_W{1'b0}} :
        (raw > CMAX)  ? {CODE_W{1'b1}} :
        raw[CODE_W-1:0];

    always @(posedge clk) begin
        if (!rst_n) begin
            integ <= {INT_W{1'b0}};
            code  <= MID[CODE_W-1:0];
        end else if (en) begin
            integ <= inext;
            code  <= raw_clamped;
        end
    end
endmodule
`default_nettype wire
