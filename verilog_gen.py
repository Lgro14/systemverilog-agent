from enum import StrEnum

class Direction(StrEnum):
    INPUT = "input"
    OUTPUT = "output"
    INOUT = "inout"

class Module:
    def __init__(self, name):
        self.name = name
        self.ports = []

    def add_port(self, name, direction, size=1):
        self.ports.append(Port(name, direction, size))

    def remove_port(self, name):
        for port in self.ports:
            if port.name == name:
                self.ports.remove(port)
                return

    def render(self):
        lines = []
        for port in self.ports:
            if port.size > 1:
                lines.append(f"    {port.direction} logic [{port.size - 1}:0] {port.name}")
            else:
                lines.append(f"    {port.direction} logic {port.name}")
        return f"`timescale 1ns/1ps\n\nmodule {self.name} (\n" + ",\n".join(lines) + f"\n);\n\nendmodule : {self.name}\n"

    def render_instantiation(self, instance=None):
        if instance is None:
            instance = f"{self.name}_inst"
        lines = []
        for port in self.ports:
            lines.append(f"    .{port.name}({port.name})")
        return f"{self.name} {instance} (\n" + ",\n".join(lines) + "\n);\n"

class Port:
    def __init__(self, name, direction, size = 1):
        self.name = name
        self.direction = direction
        self.size = size
