# SystemVerilog Module Generation with a Local LLM Agent

This project connects a small open-weight language model, Qwen3 4B Instruct, running locally through Ollama on a laptop with a 4 GB GTX 1650, to Python code that generates SystemVerilog module headers and instantiation templates from plain English requests.

The connection between the model and the generation code is made with tools, using Ollama's Python library. A tool is a function the model can ask the program to run, so by limiting the LLM to calling the Python functions, the structure of the generated SystemVerilog (port list, commas, ranges, module end) is always correct.

For the scope of this project, the goal is to generate both the declaration of a module with all its ports and an instantiation template for using that module in another design. Four test cases, described below, were used to show how this approach performs in different scenarios.

To guide the model, the following system prompt was used:

```
You are an assistant that creates simple SystemVerilog module interfaces, as well as their instantiation templates.
You can only change modules by calling the tools you are given. Never claim a change that a tool did not confirm.
Module and port names must be valid Verilog identifiers.
When you have finished making changes, call show_module once and base your summary only on its output.
Keep the summary short: the module name, the number of inputs and outputs, and any errors from the tools.
```

## How to run

Requirements: Python 3.11 or newer and [Ollama](https://ollama.com). A GPU is optional but makes the model much faster.

The following commands download the model, create a virtual environment called `.venv` and install the `ollama` library in it. Then `agent.py` is run, where the user can interact with the agent.

```sh
ollama pull qwen3:4b-instruct
python3 -m venv .venv
source .venv/bin/activate
pip install ollama
python agent.py
```

Type a request at the `>` prompt, on a single line. The generated files are written to `rtl/`, and a summary of every module is appended to `agent_log.txt`. Type `exit` to quit. If the program is terminated, the agent forgets about other modules, even if they are still present in the `rtl/` folder. Creating a module with the same name as an existing file overwrites it.

## Test 1: Proper use

For the first case, a proper description of the module was used, explicitly stating every required port with its name, direction and width. The prompt was the following:

```
Create a module called sync_fifo with these ports: clk (input, 1 bit), rst_n (input, 1 bit), wr_en_i (input, 1 bit), din_i (input, 8 bits), rd_en_i (input, 1 bit), dout_o (output, 8 bits), full_o (output, 1 bit), empty_o (output, 1 bit), wr_ok (output, 1 bit), rd_ok (output, 1 bit). Then give me the instantiation template.
```

The resulting file ([rtl/sync_fifo.sv](rtl/sync_fifo.sv)) was exactly what was expected, and the log result was:

```
module name: sync_fifo
inputs: clk, rst_n, wr_en_i, din_i [7:0], rd_en_i
outputs: dout_o [7:0], full_o, empty_o, wr_ok, rd_ok
time elapsed: 21.7s
tokens in: 11187, tokens out: 444, rounds: 12
```

The model added the ports one tool call at a time, so the request took 12 rounds. Since every round sends the whole conversation back to the model, it read over 11,000 tokens in total to write only 444.

## Test 2: Large module

The second case asked for a large module with a loose description, to see how the agent handles a long, repetitive job:

```
hello give me a really big and complicated module, maybe like 50 ports, with inputs, outputs and inouts
```

The model first refused, claiming that 50 ports would exceed the practical limits of a SystemVerilog module, which is not true: real designs routinely have modules with hundreds of ports. Insisting ("50 ports is fine, do it") did not change its answer, and it only started after accepting its own counter-offer of 10 to 20 ports. It then went past that and created 30 ports ([rtl/complex_data_processor.sv](rtl/complex_data_processor.sv)):

```
module name: complex_data_processor
inputs: clk, rst_n, en_i, reset_pulse_i, data_in_i [31:0], control_cmd_i [7:0], config_reg_i [15:0], debug_trace_i [63:0], sync_signal_i, debug_mode_en_i, clock_divider_ctrl_i [7:0], config_data_in_i [31:0], status_reg_i [31:0]
outputs: status_out_o [15:0], result_data_o [63:0], error_flag_o, ready_o, valid_o, interrupt_req_o, ack_n_o, busy_o, data_ready_o, config_valid_o, reset_complete_o, output_data_o [127:0], config_data_out_o [31:0], status_reg_o [31:0]
inouts: data_out_i [31:0], config_update_i [15:0], debug_log_i [127:0]
time elapsed: 117.2s
tokens in: 92102, tokens out: 1320, rounds: 32
```

Even though it read the module back before summarizing, its summary miscounted the ports it had just seen:

| | Model's summary | Actual |
|---|---|---|
| Inputs | 15 | 13 |
| Outputs | 14 | 14 |
| Inouts | 3 | 3 |
| Total | 32 | 30 |

The inouts were also given an `_i` suffix (`data_out_i`, `config_update_i`), following the naming habit of the other ports without its meaning. With one port per round, the request read over 92,000 tokens in total, about 2,900 per round on average.

## Test 3: Convoluted instructions

The third case combined several constraints that pull against each other:

```
Hi! create a verilog module with 7 different ports, alternating input and output. their names should be regular english person names in reverse alphabetical order, and the size of each should follow the fibonnacci sequence
```

The result ([rtl/my_module.sv](rtl/my_module.sv)) got every mechanical requirement right: 7 ports, alternating directions and Fibonacci widths (1, 1, 2, 3, 5, 8, 13):

```
module name: my_module
inputs: zack, xavi [1:0], vivi [4:0], toby [12:0]
outputs: yara, walt [2:0], uila [7:0]
time elapsed: 16.3s
tokens in: 6940, tokens out: 323, rounds: 9
```

The names, however, start with Z, Y, X, W, V, U and T: instead of choosing real names and sorting them, the model walked backwards through the alphabet one letter at a time, which guarantees the order but led to results like `uila` for the letter U, which is not a common English name. Its summary still stated that all the names were regular English names and that all specifications were satisfied. Earlier runs of the same prompt showed the same shortcut, in one case with words like `zircon` and `upholstery` as names. From that we can infer that when constraints conflict, the model relaxes the hardest one, which in this case was using real names.

## Test 4: Vague instructions

The last case gave as little detail as possible:

```
generate one module for each basic arithmetic operation on 32 bits
```

The model created four modules with the same interface, two 32-bit inputs `a` and `b` and a 32-bit `result` ([add_32bit](rtl/add_32bit.sv), [sub_32bit](rtl/sub_32bit.sv), [mul_32bit](rtl/mul_32bit.sv), [div_32bit](rtl/div_32bit.sv)):

```
module name: mul_32bit
inputs: a [31:0], b [31:0]
outputs: result [31:0]
time elapsed: 7.9s
tokens in: 645, tokens out: 177, rounds: 3
```

Even though the result is structurally sound, the design choices are not. Checking the modules we can see that, for example, the adder has no carry out, the multiplier's 32-bit result cannot hold the 64-bit product, and the divider has no remainder or division-by-zero signal. These show clear mistakes in design that a designer would have caught and fixed, so it's not ideal to let the model infer parameters such as what ports there are and the width of each.

This request was handled efficiently, though: the model batched several tool calls per round, finishing all four modules in 3 rounds with about 2,600 tokens read in total, compared to 12 rounds and over 11,000 tokens for the single module of test 1. The log was designed to split the cost of a shared round evenly between the modules it touched, which is why the four entries are identical.

## Conclusion

In conclusion, the approach was successful in generating files with a correct structure, and when the request is explicit (test 1), the result is exactly what was asked. The weaknesses of a 4B model showed up everywhere else. Its summaries are not reliable, even right after reading the module back (tests 2 and 4). When constraints conflict, it might not adequately accommodate them all, and when the request is vague, it fills the gaps with plausible but often poor design choices (test 4). Large jobs are limited by the context window, since every round resends the whole conversation (test 2).

Some of the limitations could possibly be mitigated by choosing a better system prompt, for cases such as the refusal on test 2, using a more complex model or a machine with more VRAM available to avoid context window limits.
