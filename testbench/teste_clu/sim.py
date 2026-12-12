from time import sleep
from testbench import Testbench
from testbench_clu import Testbench_CLU

class Sysbus:
    address_bus: int = 0
    data_bus: int = 0

    def __init__(self, clu: Testbench_CLU):
        self.clu = clu

    def set_address(self, address: int):
        self.address_bus = address

    def set_data(self, data: int):
        self.data_bus = data

    def read_rd_addr(self) -> int:
        return self.clu.read_rd_addr()
    
    def read_wr_addr(self) -> int:
        return self.clu.read_wr_addr()
    
    def read_clock(self) -> int:
        return self.clu.read_clock()

    def read_addr(self) -> int:
        return self.clu.read_addr()
    
    def get_data(self) -> int:
        return self.data_bus

    def get_address(self) -> int:
        return self.address_bus

    def read_write_enable(self) -> int:
        return self.clu.read_write_enable()

    def read_ula_enable(self) -> int:
        return self.clu.read_ula_enable()

    def set_psw(self, psw: int):
        self.clu.zero_flag(psw & 0x1)
        self.clu.carry_flag((psw >> 1) & 0x1)
        self.clu.overflow_flag((psw >> 2) & 0x1)
        self.clu.negative_flag((psw >> 3) & 0x1)

    def int_mask(self) -> int:
        return self.clu.int_mask()

class RegisterFile:
    reg_A: int = 0
    reg_B: int = 0
    reg_C: int = 0
    reg_D: int = 0
    reg_E: int = 0
    reg_H: int = 0
    reg_L: int = 0
    reg_PCL: int = 0
    reg_PCH: int = 0
    reg_SPL: int = 0
    reg_SPH: int = 0
    reg_LRL: int = 0
    reg_LRH: int = 0
    reg_IAL: int = 0
    reg_IAH: int = 0
    reg_MRL: int = 0
    reg_MRH: int = 0

    def __init__(self, sysbus: Sysbus):
        self.sysbus = sysbus

    def eval(self):
        rd_addr = self.sysbus.read_rd_addr()
        wr_addr = self.sysbus.read_wr_addr()

        if rd_addr == 1:
            self.sysbus.set_data(self.reg_A)
        elif rd_addr == 2:
            self.sysbus.set_data(self.reg_C)
        elif rd_addr == 3:
            self.sysbus.set_data(self.reg_B)
        elif rd_addr == 4:
            self.sysbus.set_data(self.reg_E)
        elif rd_addr == 5:
            self.sysbus.set_data(self.reg_D)
        elif rd_addr == 6:
            self.sysbus.set_data(self.reg_L)
        elif rd_addr == 7:
            self.sysbus.set_data(self.reg_H)

        elif rd_addr == 24:
            self.sysbus.set_data(self.reg_PCL)
        elif rd_addr == 25:
            self.sysbus.set_data(self.reg_PCH)
        elif rd_addr == 26:
            self.sysbus.set_data(self.reg_SPL)
        elif rd_addr == 27:
            self.sysbus.set_data(self.reg_SPH)
        elif rd_addr == 30:
            self.sysbus.set_data(self.reg_LRL)
        elif rd_addr == 31:
            self.sysbus.set_data(self.reg_LRH)
        elif rd_addr == 28:
            self.sysbus.set_data(self.reg_MRL)
        elif rd_addr == 29:
            self.sysbus.set_data(self.reg_MRH)

        elif rd_addr == 8 or rd_addr == 9:
            self.sysbus.set_address((self.reg_PCH << 8) | self.reg_PCL)

        elif rd_addr == 10 or rd_addr == 11:
            self.sysbus.set_address((self.reg_SPH << 8) | self.reg_SPL)

        elif rd_addr == 12 or rd_addr == 13:
            self.sysbus.set_address((self.reg_MRH << 8) | self.reg_MRL)

        elif rd_addr == 14:
            self.sysbus.set_address(0xFFFC | self.sysbus.read_addr())

        if self.sysbus.read_clock() == 1 and self.sysbus.read_write_enable() == 1:
            data_value = self.sysbus.get_data()
            if wr_addr == 1:
                self.reg_A = data_value
            elif wr_addr == 2:
                self.reg_C = data_value
            elif wr_addr == 3:
                self.reg_B = data_value
            elif wr_addr == 4:
                self.reg_E = data_value
            elif wr_addr == 5:
                self.reg_D = data_value
            elif wr_addr == 6:
                self.reg_L = data_value
            elif wr_addr == 7:
                self.reg_H = data_value
            elif wr_addr == 24:
                self.reg_PCL = data_value
            elif wr_addr == 25:
                self.reg_PCH = data_value
            elif wr_addr == 26:
                self.reg_SPL = data_value
            elif wr_addr == 27:
                self.reg_SPH = data_value
            elif wr_addr == 30:
                self.reg_LRL = data_value
            elif wr_addr == 31:
                self.reg_LRH = data_value
            elif wr_addr == 28:
                self.reg_MRL = data_value
            elif wr_addr == 29:
                self.reg_MRH = data_value

class Ula:
    reg_ULA: int = 0
    reg_PSW: int = 0    

    def __init__(self, sysbus: Sysbus):
        self.sysbus = sysbus

    def eval(self):
        rd_addr = self.sysbus.read_rd_addr()
        wr_addr = self.sysbus.read_wr_addr()
        int_mask = self.sysbus.int_mask()

        if rd_addr == 20:
            self.sysbus.set_data(self.reg_PSW | (int_mask << 4))
        elif rd_addr == 21:
            self.sysbus.set_data(self.reg_ULA)

        if self.sysbus.read_clock() == 1:
            data_value = self.sysbus.get_data()

            if self.sysbus.read_write_enable() == 1:
                if wr_addr == 20:
                    self.reg_PSW = data_value
                elif wr_addr == 21:
                    self.reg_ULA = data_value
 
            elif self.sysbus.read_ula_enable() == 1:
                new_ula = self.reg_ULA
                if wr_addr == 0:
                    temp = self.reg_ULA + data_value
                    new_ula = temp & 0xFF
                elif wr_addr == 1:
                    temp = self.reg_ULA + (0x100 - data_value)
                    new_ula = temp & 0xFF
                elif wr_addr == 2:
                    temp = self.reg_ULA + (0x100 - data_value)
                elif wr_addr == 3:
                    temp = self.reg_ULA & data_value
                    new_ula = temp & 0xFF
                elif wr_addr == 4:
                    temp = self.reg_ULA | data_value
                    new_ula = temp & 0xFF
                elif wr_addr == 5:
                    temp = self.reg_ULA ^ data_value
                    new_ula = temp & 0xFF
                elif wr_addr == 6:
                    temp = ~data_value
                    new_ula = temp & 0xFF
                elif wr_addr == 7:
                    temp = data_value >> 1
                    new_ula = temp & 0xFF
                elif wr_addr == 8:
                    temp = data_value << 1
                    new_ula = temp & 0xFF
                elif wr_addr == 9:
                    temp = (data_value >> 1) | ((data_value & 1) << 7)
                    new_ula = temp & 0xFF
                elif wr_addr == 10:
                    temp = (data_value << 1) | ((data_value & 0x80) >> 7)
                    new_ula = temp & 0xFF
                elif wr_addr == 11:
                    temp = ((data_value & 0x80) >> 7) * 0xFF
                    new_ula = temp & 0xFF
                elif wr_addr == 12:
                    temp = 0x100
                elif wr_addr == 13:
                    temp = 0

                carry_flag = (temp & 0x100) >> 8
                zero_flag = 1 if temp == 0 else 0
                negative_flag = (temp & 0x80) >> 7
                overflow_flag = (1 - (((self.reg_ULA & 0x80) >> 7) ^ ((data_value & 0x80) >> 7))) & ((temp & 0x80) >> 7) ^ carry_flag
                
                self.reg_ULA = new_ula
                self.reg_PSW = zero_flag | (carry_flag << 1) | (overflow_flag << 2) | (negative_flag << 3) | (self.reg_PSW & 0xF0)
                self.sysbus.set_psw(self.reg_PSW)

class Memory:
    ram_start: int = 0
    ram_bytes: bytearray = None
    rom_start: int = 0
    rom_bytes: bytearray = None

    def __init__(self, sysbus: Sysbus):
        self.sysbus = sysbus

    def set_ram_size(self, start: int, size: int):
        self.ram_start = start
        self.ram_bytes = bytearray(size)

    def set_rom_size(self, start: int, rom_bytes: bytearray):
        self.rom_start = start
        self.rom_bytes = rom_bytes

    def eval(self):
        rd_addr = self.sysbus.read_rd_addr()
        wr_addr = self.sysbus.read_wr_addr()

        if rd_addr >= 8 and rd_addr < 14:
            addr = self.sysbus.get_address()
            if self.ram_bytes is not None and addr >= self.ram_start and addr < self.ram_start + len(self.ram_bytes):
                self.sysbus.set_data(self.ram_bytes[addr - self.ram_start])
            elif self.rom_bytes is not None and addr >= self.rom_start and addr < self.rom_start + len(self.rom_bytes):
                self.sysbus.set_data(self.rom_bytes[addr - self.rom_start])
            else:
                self.sysbus.set_data(0x00)

        if wr_addr >= 8 and wr_addr < 14:
            addr = self.sysbus.get_address()
            if self.ram_bytes is not None and addr >= self.ram_start and addr < self.ram_start + len(self.ram_bytes):
                self.ram_bytes[addr - self.ram_start] = self.sysbus.get_data()
            elif self.rom_bytes is not None and addr >= self.rom_start and addr < self.rom_start + len(self.rom_bytes):
                self.rom_bytes[addr - self.rom_start] = self.sysbus.get_data()        

class InputOutput:
    def __init__(self, sysbus: Sysbus):
        self.sysbus = sysbus

    def eval(self):
        pass

def main():
    print("Inicializando a Testbench")
    tb = Testbench("/dev/ttyUSB0")
    sleep(3)

    print("Inicializando a CLU")
    clu = Testbench_CLU(tb)
    clu.reset()
    sleep(1)

    sysbus = Sysbus(clu)
    rf = RegisterFile(sysbus)
    ula = Ula(sysbus)
    mem = Memory(sysbus)
    io = InputOutput(sysbus)

    while not clu.read_break():
        rf.eval()
        ula.eval()
        mem.eval()
        io.eval()
        clu.halfclock()

main()