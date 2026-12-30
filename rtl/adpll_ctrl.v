// ADPLL digital controller: loop filter, divider and lock detector wired
// together. New in this repo; it is upstream's rtl/adpll_top.v (sky130-adpll@
// c3a74244b80b2d77a108ad1b525f06c2373870ea) without adpll_dco_code, which
// depends on the physical DCO bank structure (issue #3). The phase detector
// and oscillator are outside: pd_err/pd_valid come from the detector, `code`
// goes to the oscillator.
`timescale 1ns/1ps
`default_nettype none
module adpll_ctrl #(
    parameter ERR_W    = 9,
    parameter N_W      = 5,
    parameter CODE_W   = 14,
    parameter KP_SHIFT = 3,
    parameter KI_SHIFT = 9
) (
    input  wire              ref_clk,
    input  wire              dco_clk,
    input  wire              rst_n,     // synchronous in both clock domains
    input  wire [N_W-1:0]    n,
    output wire              fb_clk,    // divided DCO clock, to the detector
    input  wire [ERR_W-1:0]  pd_err,    // signed; positive = feedback late
    input  wire              pd_valid,  // one ref_clk cycle per result
    output wire [CODE_W-1:0] code,      // higher = faster oscillator
    output wire              lock
);
    adpll_divider #(.N_W(N_W)) u_div (
        .dco_clk(dco_clk), .rst_n(rst_n), .n(n), .fb_clk(fb_clk));

    adpll_loop_filter #(.ERR_W(ERR_W), .CODE_W(CODE_W),
                        .KP_SHIFT(KP_SHIFT), .KI_SHIFT(KI_SHIFT)) u_lf (
        .clk(ref_clk), .rst_n(rst_n), .en(pd_valid), .err(pd_err), .code(code));

    adpll_lock_detect #(.ERR_W(ERR_W)) u_lock (
        .clk(ref_clk), .rst_n(rst_n), .en(pd_valid), .err(pd_err), .lock(lock));
endmodule
`default_nettype wire
