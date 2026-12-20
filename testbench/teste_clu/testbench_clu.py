from testbench import Testbench
from time import sleep
from typing import Optional

class Testbench_CLU:
    tb: Testbench = None
    clock_level: int = 0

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
        self.tb.set_pin_direction([self.pin_zero_flag, self.pin_carry_flag, self.pin_overflow_flag, self.pin_negative_flag], "o")
        self.tb.set_pin_direction([self.pin_int_mask], "i")

    def clock(self, ticks: int = 1, delay: float = 0.1):
        for _ in range(0, ticks):
            self.tb.write_pin(self.pin_clock, 0)
            sleep(delay / 2)
            self.tb.write_pin(self.pin_clock, 1)
            sleep(delay / 2)
        self.clock_level = 1

    def halfclock(self, state: Optional[int] = None):
        if state is None:
            state = 1 - self.clock_level
        self.tb.write_pin(self.pin_clock, state)
        self.clock_level = state

    def read_clock(self) -> int:
        return self.clock_level

    def reset(self):
        self.tb.write_pin(self.pin_reset, 1)
        sleep(0.1)
        self.tb.write_pin(self.pin_reset, 0)
        sleep(0.1)

    def interrupt(self, value: int) -> bool:
        return self.tb.write_pin(self.pin_int_requested, value)

    def write_data(self, value: int) -> bool:
        return self.tb.write_pins_from_int(self.pins_data, value)

    def read_wr_addr(self) -> Optional[int]:
        return self.tb.read_pins_to_int(self.pins_write_address)

    def read_rd_addr(self) -> int:
        return self.tb.read_pins_to_int(self.pins_read_address)

    def read_addr(self) -> int:
        return self.tb.read_pins_to_int(self.pins_address)

    def read_break(self) -> int:
        return self.tb.read_pin(self.pin_break)

    def read_pclr(self) -> int:
        return self.tb.read_pin(self.pin_pclr)

    def read_pcia(self) -> int:
        return self.tb.read_pin(self.pin_pcia)

    def read_ula_enable(self) -> int:
        return self.tb.read_pin(self.pin_ula_enable)

    def read_write_enable(self) -> int:
        return self.tb.read_pin(self.pin_write_enable)

    def zero_flag(self, value: int):
        self.tb.write_pin(self.pin_zero_flag, value)

    def carry_flag(self, value: int):
        self.tb.write_pin(self.pin_carry_flag, value)

    def overflow_flag(self, value: int):
        self.tb.write_pin(self.pin_overflow_flag, value)

    def negative_flag(self, value: int):
        self.tb.write_pin(self.pin_negative_flag, value)

    def int_mask(self) -> int:
        return self.tb.read_pin(self.pin_int_mask)

    def check_fetch(self) -> int:
        rd_addr = self.read_rd_addr()
        write_enable = self.read_write_enable()
        return 1 if (rd_addr == 8 and write_enable == 0) else 0
