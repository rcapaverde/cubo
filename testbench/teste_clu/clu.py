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
    # full address
    pins_address = [8, 32]
    # read address
    pins_read_address = [47, 46, 45, 44, 43]

    def __init__(self, tb: Testbench):
        self.tb = tb
        self.tb.power(2)
        self.tb.set_pin_direction(self.pins_data, "o")
        self.tb.set_pin_direction(self.pins_address, "i")
        self.tb.set_pin_direction(self.pins_write_address, "i")
        self.tb.set_pin_direction(self.pins_read_address, "i")
        self.tb.set_pin_direction([self.pin_break,self.pin_pclr, self.pin_pcia], "i")
        self.tb.set_pin_direction([self.pin_reset, self.pin_clock, self.pin_int_requested], "o")
        self.tb.set_pin_direction([self.pin_ula_enable, self.pin_write_enable], "i")
        self.tb.set_pin_direction([self.pin_zero_flag, self.pin_carry_flag, self.pin_overflow_flag, self.pin_negative_flag, self.pin_int_mask], "o")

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

    def interrupt(self, value: int) -> bool:
        return self.tb.write_pins_from_int(self.pin_int_requested, value)

    def write_data(self, value: int) -> bool:
        return self.tb.write_pins_from_int(self.pins_data, value)

    def read_wr_addr(self) -> Optional[int]:
        return self.tb.read_pins_to_int(self.pins_write_address)

    def read_rd_addr(self) -> int:
        return self.tb.read_pins_to_int(self.pins_read_address)

    def read_addr(self) -> int:
        return self.tb.read_pins_to_int(self.pins_address)

    def read_break(self) -> int:
        return self.tb.read_pin(self.pin_break)[0]

    def read_pclr(self) -> int:
        return self.tb.read_pin(self.pin_pclr)[0]

    def read_pcia(self) -> int:
        return self.tb.read_pin(self.pin_pcia)[0]

    def read_ula_enable(self) -> int:
        return self.tb.read_pin(self.pin_ula_enable)[0]

    def read_write_enable(self) -> int:
        return self.tb.read_pin(self.pin_write_enable)[0]

    def zero_flag(self, value: int):
        self.tb.write_pin(self.pin_zero_flag, value)

    def carry_flag(self, value: int):
        self.tb.write_pin(self.pin_carry_flag, value)

    def overflow_flag(self, value: int):
        self.tb.write_pin(self.pin_overflow_flag, value)

    def negative_flag(self, value: int):
        self.tb.write_pin(self.pin_negative_flag, value)

    def int_mask(self) -> int:
        return self.tb.read_pin(self.pin_int_mask)[0]

    def check_fetch(self) -> int:
        rd_addr = self.read_rd_addr()
        write_enable = self.read_write_enable()
        return 1 if (rd_addr == 8 and write_enable == 0) else 0

def pin_assert(signal: str, value_found: int, value_expected: int):
    print("[OK]" if value_found == value_expected else "[ERR]", end="")
    print(f" {signal}: found {value_found}, expected {value_expected}")

def try_reset(clu: Testbench_CLU):
    clu.clock()

    # avança para o segundo ciclo de reset
    for cycle in range(2):
        print(f"RESET {"LOW" if cycle == 0 else "HIGH"}")
        wr_addr = clu.read_wr_addr()
        rd_addr = clu.read_rd_addr()
        addr = clu.read_addr()
        wr_enable = clu.read_write_enable()
        ula_enable = clu.read_ula_enable()
        pin_assert("wr_addr", wr_addr, 24 + cycle)
        pin_assert("rd_addr", rd_addr, 14)
        pin_assert("addr", addr, 2 + cycle)
        pin_assert("wr_enable", wr_enable, 1)
        pin_assert("ula_enable", ula_enable, 0)
        clu.clock()

def try_nop(clu: Testbench_CLU):
    # instrução NOP
    print("FETCH -> NOP")
    clu.write_data(0x00)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()

def try_ei(clu: Testbench_CLU):
    # instrução EI
    print("FETCH -> EI")
    clu.write_data(0x02)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()

    # valida se o INT_MASK foi ativado
    int_mask = clu.int_mask()
    pin_assert("int_mask", int_mask, 1)

def try_di(clu: Testbench_CLU):
    # instrução DI
    print("FETCH -> DI")
    clu.write_data(0x03)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()

    # valida se o INT_MASK foi desativado
    int_mask = clu.int_mask()
    pin_assert("int_mask", int_mask, 0)

def try_break(clu: Testbench_CLU):
    # instrução BREAK
    print("FETCH -> BREAK")
    clu.write_data(0x05)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.halfclock(1)

    # valida se o BREAK foi ativado
    sig_break = clu.read_break()
    pin_assert("break", sig_break, 1)

    clu.halfclock(0)
    # valida se o BREAK foi desativado
    sig_break = clu.read_break()
    pin_assert("break", sig_break, 0)

def try_halt(clu: Testbench_CLU):
    # instrução HALT
    print("FETCH -> HALT")
    clu.write_data(0x04)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()

    # valida se o HALT foi ativado
    sig_fetch = 0
    for _ in range(16):
        clu.clock()
        sig_fetch = clu.check_fetch()
        if sig_fetch == 1:
            break

    pin_assert("halt", sig_fetch, 0)

    if sig_fetch == 0:
        clu.reset()
        clu.clock(4)

def try_swlr(clu: Testbench_CLU):
    # instrução SWLR
    print("FETCH -> SWLR")
    clu.write_data(0x86)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()

    # valida se PCLR foi ativado
    pclr = clu.read_pclr()
    pin_assert("pclr", pclr, 1)

    clu.clock()
    # valida se PCLR foi desativado
    pclr = clu.read_pclr()
    pin_assert("pclr", pclr, 0)

def try_swia(clu: Testbench_CLU):
    # instrução SWLR
    print("FETCH -> SWIA")
    clu.write_data(0x87)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()

    # valida se PCIA foi ativado
    pcia = clu.read_pcia()
    pin_assert("pcia", pcia, 1)

    clu.clock()
    # valida se PCIA foi desativado
    pcia = clu.read_pcia()
    pin_assert("pcia", pcia, 0)

def try_mov_r8_r8(clu: Testbench_CLU):
    # instrução MOV r8,r8
    print("MOV r8,r8")
    print("FETCH -> /RD 2")
    clu.write_data(0x22)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()
    print("FETCH -> /WRB 1")
    clu.write_data(0xA1)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()
    print("LOW CYCLE")
    wr_addr = clu.read_wr_addr()
    rd_addr = clu.read_rd_addr()
    wr_enable = clu.read_write_enable()
    pin_assert("wr_addr", wr_addr, 1)
    pin_assert("rd_addr", rd_addr, 2)
    pin_assert("wr_enable", wr_enable, 1)
    clu.clock()

def try_mov_r16_r16(clu: Testbench_CLU):
    # instrução MOV r16,r16
    print("MOV r16,r16")
    print("FETCH -> /RD 6")
    clu.write_data(0x26)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()
    print("FETCH -> /WRW 2")
    clu.write_data(0xC2)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()

    for cycle in range(2):
        print(f"{"LOW" if cycle == 0 else "HIGH"} CYCLE")
        wr_addr = clu.read_wr_addr()
        rd_addr = clu.read_rd_addr()
        wr_enable = clu.read_write_enable()
        pin_assert("wr_addr", wr_addr, 2 + cycle)
        pin_assert("rd_addr", rd_addr, 6 + cycle)
        pin_assert("wr_enable", wr_enable, 1)
        clu.clock()

def try_ld_r8_im(clu: Testbench_CLU):
    # instrução LD r8,im
    print("LD r8,im")
    print("FETCH -> /RD 8")
    clu.write_data(0x28)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()
    print("FETCH -> /WRB 1")
    clu.write_data(0xA1)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()
    print("LOW CYCLE")
    wr_addr = clu.read_wr_addr()
    rd_addr = clu.read_rd_addr()
    wr_enable = clu.read_write_enable()
    pin_assert("wr_addr", wr_addr, 1)
    pin_assert("rd_addr", rd_addr, 8)
    pin_assert("wr_enable", wr_enable, 1)
    clu.clock()

def try_ld_r16_im(clu: Testbench_CLU):
    # instrução LD r16,im
    print("LD r16,im")
    print("FETCH -> /RD 8")
    clu.write_data(0x28)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()
    print("FETCH -> /WRB 2")
    clu.write_data(0xC2)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()

    for cycle in range(2):
        print(f"{"LOW" if cycle == 0 else "HIGH"} CYCLE")
        wr_addr = clu.read_wr_addr()
        rd_addr = clu.read_rd_addr()
        wr_enable = clu.read_write_enable()
        pin_assert("wr_addr", wr_addr, 2 + cycle)
        pin_assert("rd_addr", rd_addr, 8 + cycle)
        pin_assert("wr_enable", wr_enable, 1)
        clu.clock()

def try_add(clu: Testbench_CLU):
    # instrução ADD r8
    print("ADD r8")
    print("FETCH -> /RD 1")
    clu.write_data(0x21)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()
    print("FETCH -> /ULA 0")
    clu.write_data(0xE0)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()
    print("LOW CYCLE")
    wr_addr = clu.read_wr_addr()
    rd_addr = clu.read_rd_addr()
    wr_enable = clu.read_write_enable()
    ula_enable = clu.read_ula_enable()
    pin_assert("wr_addr", wr_addr, 0)
    pin_assert("rd_addr", rd_addr, 1)
    pin_assert("wr_enable", wr_enable, 0)
    pin_assert("ula_enable", ula_enable, 1)
    clu.clock()

def try_jz(clu: Testbench_CLU):
    # instrução JZ
    for caso in range(2):
        print(f"JZ - caso {"false" if caso == 0 else "true"}")

        clu.carry_flag(0)
        clu.overflow_flag(0)
        clu.negative_flag(0)
        clu.zero_flag(caso)
        # Z->1E NZ->0E
        # C->1D NC->0D
        # O->1C NO->0C
        # N->1B NN->0B
        print("FETCH -> /RD 6")
        clu.write_data(0x26)
        pin_assert("fetch", clu.check_fetch(), 1)
        clu.clock()
        print("FETCH -> /COND 0x1E")
        clu.write_data(0x7E)
        pin_assert("fetch", clu.check_fetch(), 1)
        clu.clock()
        print("FETCH -> /WRB 24")
        clu.write_data(0xD8)
        pin_assert("fetch", clu.check_fetch(), 1)
        clu.clock()

        for cycle in range(2):
            print(f"{"LOW" if cycle == 0 else "HIGH"} CYCLE")
            wr_addr = clu.read_wr_addr()
            rd_addr = clu.read_rd_addr()
            wr_enable = clu.read_write_enable()
            pin_assert("wr_addr", wr_addr, 2 + cycle)
            pin_assert("rd_addr", rd_addr, 8 + cycle)
            pin_assert("wr_enable", wr_enable, caso)
            clu.clock()

def try_interrupt(clu: Testbench_CLU):
    # tratamento de interrupção
    print("INTERRUPT")
    # instrução EI
    print("FETCH -> EI")
    clu.write_data(0x02)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()
    clu.interrupt(1)
    # instrução NOP
    print("FETCH -> NOP")
    clu.write_data(0x00)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()

    # agora, a CLU deve ter sido desviada para o tratador de interrupção
    print("INTR FETCH")
    pin_assert("fetch", clu.check_fetch(), 0)
    clu.halfclock()
    pin_assert("pcia", clu.read_pcia(), 1)
    pin_assert("pcia", clu.read_pcia(), 1)
    pin_assert("int_mask", clu.int_mask(), 0)
    clu.halfclock()

    # avança para o segundo ciclo de interrupt
    for cycle in range(2):
        print(f"INTR {"LOW" if cycle == 0 else "HIGH"}")
        pin_assert("wr_addr", clu.read_wr_addr(), 24 + cycle)
        pin_assert("rd_addr", clu.read_rd_addr(), 14)
        pin_assert("addr", clu.read_addr(), 0 + cycle)
        pin_assert("wr_enable", clu.read_write_enable(), 1)
        pin_assert("ula_enable", clu.read_ula_enable(), 0)
        clu.clock()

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

    try_reset(clu)
    try_nop(clu)
    try_ei(clu)
    try_di(clu)
    try_break(clu)

    try_halt(clu)
    try_swlr(clu)
    try_swia(clu)

    try_mov_r8_r8(clu)
    try_mov_r16_r16(clu)

    try_ld_r8_im(clu)
    try_ld_r16_im(clu)

    try_add(clu)

    try_jz(clu)

    try_interrupt(clu)

main()
