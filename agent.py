from pathlib import Path

import ollama

from verilog_gen import Direction, Module

MODEL = "qwen3:4b-instruct"
OUTPUT_DIR = Path("rtl")
MAX_STEPS = 100
LOG_FILE = Path("agent_log.txt")

SYSTEM_PROMPT = """You are an assistant that creates simple SystemVerilog module interfaces, as well as their instantiation templates.
You can only change modules by calling the tools you are given. Never claim a change that a tool did not confirm.
Module and port names must be valid Verilog identifiers.
When you have finished making changes, call show_module once and base your summary only on its output.
Keep the summary short: the module name, the number of inputs and outputs, and any errors from the tools."""
modules = {}


def log(text: str) -> None:
    with open(LOG_FILE, "a") as f:
        f.write(text + "\n")


def port_text(port) -> str:
    if port.size > 1:
        return f"{port.name} [{port.size - 1}:0]"
    return port.name


def log_modules(stats: dict) -> None:
    for name, s in stats.items():
        m = modules[name]
        inputs = [port_text(p) for p in m.ports if p.direction == Direction.INPUT]
        outputs = [port_text(p) for p in m.ports if p.direction == Direction.OUTPUT]
        inouts = [port_text(p) for p in m.ports if p.direction == Direction.INOUT]
        log(f"module name: {name}")
        log(f"inputs: {', '.join(inputs) or 'none'}")
        log(f"outputs: {', '.join(outputs) or 'none'}")
        if inouts:
            log(f"inouts: {', '.join(inouts)}")
        log(f"time elapsed: {s['time']:.1f}s")
        log(f"tokens in: {s['tokens_in']:.0f}, tokens out: {s['tokens_out']:.0f}, rounds: {s['rounds']}")
        log("")


def write_file(module: Module) -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    (OUTPUT_DIR / f"{module.name}.sv").write_text(module.render())


def create_module(name: str) -> str:
    if name in modules:
        return f"Module {name} already exists"
    modules[name] = Module(name)
    write_file(modules[name])
    return f"Created module {name}"


def add_port(module: str, name: str, direction: str, size: int = 1) -> str:

    m = modules[module]
    m.add_port(name, Direction(direction), int(size))
    write_file(m)
    return f"Added {direction} {name} ({size} bits) to {module}"


def remove_port(module: str, name: str) -> str:

    m = modules[module]
    m.remove_port(name)
    write_file(m)
    return f"Removed port {name} from {module}"


def show_module(module: str) -> str:

    return modules[module].render()


def get_instantiation(module: str, instance: str = "") -> str:

    return modules[module].render_instantiation(instance or None)


TOOLS = {f.__name__: f for f in [create_module, add_port, remove_port, show_module, get_instantiation]}


def run_tool(call) -> str:
    try:
        return TOOLS[call.function.name](**call.function.arguments)
    except Exception as e:
        return f"Error: {e!r}"


def chat_turn(messages: list) -> None:
    stats = {}
    for _ in range(MAX_STEPS):
        response = ollama.chat(model=MODEL, messages=messages, tools=list(TOOLS.values()), options={"temperature": 0.2})
        messages.append(response.message)
        if not response.message.tool_calls:
            print(response.message.content)
            log_modules(stats)
            return
        for call in response.message.tool_calls:
            result = run_tool(call)
            print(f"[{call.function.name}] {call.function.arguments} -> {result}")
            messages.append({"role": "tool", "content": result, "tool_name": call.function.name})
        names = {c.function.arguments.get("module") or c.function.arguments.get("name") for c in response.message.tool_calls}
        names = [n for n in names if n in modules]
        for n in names:
            s = stats.setdefault(n, {"time": 0.0, "tokens_in": 0, "tokens_out": 0, "rounds": 0})
            s["time"] += response.total_duration / 1e9 / len(names)
            s["tokens_in"] += response.prompt_eval_count / len(names)
            s["tokens_out"] += response.eval_count / len(names)
            s["rounds"] += 1
    print("Stopped: too many tool calls in a row")
    log_modules(stats)


def main() -> None:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    while True:
        text = input("> ")
        if text in ("exit", "quit"):
            break
        messages.append({"role": "user", "content": text})
        chat_turn(messages)


if __name__ == "__main__":
    main()
