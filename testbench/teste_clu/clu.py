from serial import Serial
from typing import Optional
from time import sleep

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

    def write_pins(self, pin_list: list[int], value: int) -> bool:
        pins: str = ""
        for pin in pin_list:
            pins += f"{"b" if value == 0 else "B"}{pin}"
        self.fp.write(f"{pins}\n".encode())
        result = self.read_result()
        return result == "+OK"

    def read_pin(self, pin_list: list[int]) -> list[int]:
        pass

class Testbench_CLU:
    tb: Testbench = None

    # data[0..7]
    pins_data = [25, 1, 2, 3, 4, 5, 6, 30]
    # addr[0..1]
    pins_addr = [8, 32]
    # controle
    pin_break = 10
    pin_reset = 12
    pin_clock = 14
    pin_pclr = 16
    pin_pcia = 17
    pin_int_requested = 40
    pin_ula_enable = 41
    pin_write_enable = 42
    # flags
    pin_zero_flag = 33
    pin_carry_flag = 34
    pin_overflow_flag = 35
    pin_negative_flag = 36
    pin_int_mask = 37
    # write address
    pins_write_address = [22, 21, 20, 19, 18]
    # read address
    pins_read_address = [47, 46, 45, 44, 43]

    def __init__(self, tb: Testbench):
        self.tb = tb
        self.tb.power(2)
        self.tb.set_pin_direction(self.pins_data, "o")
        self.tb.set_pin_direction(self.pins_addr, "i")
        self.tb.set_pin_direction([self.pin_break,self.pin_pclr, self.pin_pcia], "i")
        self.tb.set_pin_direction([self.pin_reset, self.pin_clock, self.pin_int_requested], "o")
        self.tb.set_pin_direction([self.pin_ula_enable, self.pin_write_enable], "i")
        self.tb.set_pin_direction([self.pin_zero_flag, self.pin_carry_flag, self.pin_overflow_flag, self.pin_negative_flag, self.pin_int_mask], "i")
        self.tb.set_pin_direction(self.pins_write_address, "i")
        self.tb.set_pin_direction(self.pins_read_address, "i")

    def clock(self, ticks: int = 1, delay: float = 0.1):
        for _ in range(0, ticks):
            self.tb.write_pin(self.pin_clock, 1)
            sleep(delay / 2)
            self.tb.write_pin(self.pin_clock, 0)
            sleep(delay / 2)

    def halfclock(self, state: Optional[int] = None):
        if state is None:
            state = 1 - self.tb.read_pin(self.pin_clock)[0]
        self.tb.write_pin(self.pin_clock, state)

    def reset(self):
        self.tb.write_pin(self.pin_reset, 1)
        sleep(0.1)
        self.tb.write_pin(self.pin_reset, 0)
        sleep(0.1)

    def write_data(self, value: int):
        bits = ""
        for pin in self.pins_data:
            bits += f"{"b" if (value & 0x80) == 0 else "B"}{pin}"
            value <<= 1
        self.tb.fp.write(f"{bits}\n".encode())
        result = self.tb.read_result().strip()
        return result == "+OK"

    def read_wr_addr(self) -> int:
        bits = ""
        value = 0
        for pin in self.pins_write_address:
            bits += f"r{pin}"
        self.tb.fp.write(f"{bits}\n".encode())
        result = self.tb.read_result().strip().split()
        if len(result) != 2 or result[1] != "+OK":
            return -1
        for c in result[0]:
            if c == "B":
                value = (value << 1) | 1
            elif c == "b":
                value = (value << 1)
        return value

    def read_rd_addr(self) -> int:
        bits = ""
        value = 0
        for pin in self.pins_read_address:
            bits += f"r{pin}"
        self.tb.fp.write(f"{bits}\n".encode())
        result = self.tb.read_result().strip().split()
        if len(result) != 2 or result[1] != "+OK":
            return -1
        for c in result[0]:
            if c == "B":
                value = (value << 1) | 1
            elif c == "b":
                value = (value << 1)
        return value

    def read_addr(self) -> int:
        bits = ""
        value = 0
        for pin in self.pins_addr:
            bits += f"r{pin}"
        self.tb.fp.write(f"{bits}\n".encode())
        print(f"read bits: {bits}")
        result = self.tb.read_result().strip().split()
        print(f"read result: {result}")
        if len(result) != 2 or result[1] != "+OK":
            return -1
        for c in result[0]:
            if c == "B":
                value = (value << 1) | 1
            elif c == "b":
                value = (value << 1)
        return value

def main():
    print("Inicializando a Testbench")
    tb = Testbench("/dev/ttyUSB0")
    sleep(3)

    print("Inicializando a CLU")
    clu = Testbench_CLU(tb)
    clu.reset()
    sleep(1)

    # clock de sincronização
    clu.clock()

    # avança para o segundo ciclo de reset
    clu.clock()
    wr_addr = clu.read_wr_addr()
    rd_addr = clu.read_rd_addr()
    addr = clu.read_addr()


    print(f"Write Address: {wr_addr}")
    print(f"Read Address: {rd_addr}")
    print(f"Address: {addr}")




main()