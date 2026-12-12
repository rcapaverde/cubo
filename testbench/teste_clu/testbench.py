from serial import Serial
from typing import Optional
class Testbench:
    fp: Serial = None
    def __init__(self, serial_port: str):
        self.serial_port = serial_port
        self.fp = Serial(serial_port, 115200)

    def power(self, rail: Optional[int] = None) -> bool:
        self.fp.write(f"a{rail if rail is not None else ""}\n".encode())
        result = self.read_result()
        return result == "+OK"

    def amps(self) -> Optional[{float, float}]:
        self.fp.write(f"m\n".encode())
        result = self.read_result()
        if result.startswith("+OK:"):
            try:
                current_index = result.find("A")
                if (current_index == -1):
                    return None
                voltage_index = result.find("V")
                if (voltage_index == -1):
                    return None
                current = float(result[4:current_index])
                voltage = float(result[current_index+1:voltage_index])
                return {current, voltage}
            except (IndexError, ValueError):
                return None
        return None

    def read_result(self) -> str:
        while self.fp.in_waiting == 0:
            pass
        result = self.fp.read_all()
        return result.decode().strip()

    def set_pin_direction(self, pin: int, direction: str) -> bool:
        return self.set_pin_direction([pin], direction)

    def set_pin_direction(self, pin_list: list[int], direction: str) -> bool:
        pins: str = ""
        for pin in pin_list:
            pins += f"{direction}{pin}"
        self.fp.write(f"{pins}\n".encode())
        result = self.read_result()
        return result == "+OK"

    def write_pin(self, pin: int, value: int) -> bool:
        return self.write_pins([pin], value)

    def write_pins(self, pin_list: dict[int, int]) -> bool:
        pins: str = ""
        for pin, value in pin_list.items():
            pins += f"{"b" if value == 0 else "B"}{pin}"
        self.fp.write(f"{pins}\n".encode())
        result = self.read_result()
        return result == "+OK"

    def write_pins_from_int(self, pin_list: list[int], value: int) -> bool:
        pin_values = dict[int, int]()
        for i in range(len(pin_list) - 1, -1, -1):
            pin_values[pin_list[i]] = value & 1
            value >>= 1
        return self.write_pins(pin_values)

    def read_pin(self, pin: int) -> Optional[int]:
        result = self.read_pins([pin])
        if result is None or len(result) != 1:
            return None
        return result[0]

    def read_pins(self, pin_list: list[int]) -> Optional[list[int]]:
        bits = ""
        result = list[int]()
        for pin in pin_list:
            bits += f"r{pin}"
        self.tb.fp.write(f"{bits}\n".encode())
        read_result = self.tb.read_result().strip().split()
        if len(read_result) != 2 or read_result[1] != "+OK":
            return None
        for c in read_result[0]:
            if c == "B" or c == "b":
                result.append(0 if c == "b" else 1)
        return result

    def read_pins_to_int(self, pin_list: list[int]) -> int:
        pins_list = self.read_pins(pin_list)
        if pins_list is None:
            return None
        result = 0
        for bit in pins_list:
            result = (result << 1) | bit
        return result
