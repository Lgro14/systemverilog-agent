`timescale 1ns/1ps

module complex_data_processor (
    input logic clk,
    input logic rst_n,
    input logic en_i,
    input logic reset_pulse_i,
    input logic [31:0] data_in_i,
    input logic [7:0] control_cmd_i,
    input logic [15:0] config_reg_i,
    input logic [63:0] debug_trace_i,
    output logic [15:0] status_out_o,
    output logic [63:0] result_data_o,
    output logic error_flag_o,
    output logic ready_o,
    output logic valid_o,
    inout logic [31:0] data_out_i,
    inout logic [15:0] config_update_i,
    inout logic [127:0] debug_log_i,
    output logic interrupt_req_o,
    input logic sync_signal_i,
    output logic ack_n_o,
    output logic busy_o,
    output logic data_ready_o,
    output logic config_valid_o,
    input logic debug_mode_en_i,
    output logic reset_complete_o,
    input logic [7:0] clock_divider_ctrl_i,
    output logic [127:0] output_data_o,
    input logic [31:0] config_data_in_i,
    output logic [31:0] config_data_out_o,
    input logic [31:0] status_reg_i,
    output logic [31:0] status_reg_o
);

endmodule : complex_data_processor
