`timescale 1ns/1ps

module sync_fifo (
    input logic clk,
    input logic rst_n,
    input logic wr_en_i,
    input logic [7:0] din_i,
    input logic rd_en_i,
    output logic [7:0] dout_o,
    output logic full_o,
    output logic empty_o,
    output logic wr_ok,
    output logic rd_ok
);

endmodule : sync_fifo
