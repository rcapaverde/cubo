from typing import Optional
from testbench import Testbench
from testbench_clu import Testbench_CLU
from time import sleep

n_erros: int = 0

def pin_assert(signal: str, value_found: int, value_expected: int):
    if value_found == value_expected:
        print("[OK]", end="")
    else:
        print("[ERR]", end="")
        global n_erros
        n_erros += 1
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
    clu.halfclock()

    # valida se o BREAK foi ativado
    sig_break = clu.read_break()
    pin_assert("break", sig_break, 0)

    clu.halfclock()
    # valida se o BREAK foi desativado
    sig_break = clu.read_break()
    pin_assert("break", sig_break, 1)

def try_halt(clu: Testbench_CLU):
    # instrução HALT
    print("FETCH -> HALT")
    clu.write_data(0x84)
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
    pin_assert("pclr", pclr, 0)

    clu.clock()
    # valida se PCLR foi desativado
    pclr = clu.read_pclr()
    pin_assert("pclr", pclr, 1)

def try_swia(clu: Testbench_CLU):
    # instrução SWIA
    print("FETCH -> SWIA")
    clu.write_data(0x87)
    pin_assert("fetch", clu.check_fetch(), 1)
    clu.clock()

    # valida se PCIA foi ativado
    pcia = clu.read_pcia()
    pin_assert("pcia", pcia, 0)

    clu.clock()
    # valida se PCIA foi desativado
    pcia = clu.read_pcia()
    pin_assert("pcia", pcia, 1)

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
            pin_assert("wr_addr", wr_addr, 24 + cycle)
            pin_assert("rd_addr", rd_addr, 6 + cycle)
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
    try_nop(clu)
    try_nop(clu)
    try_ei(clu)
    try_di(clu)
    try_break(clu)

    #try_halt(clu)
    try_swlr(clu)
    try_swia(clu)

    try_mov_r8_r8(clu)
    try_mov_r16_r16(clu)

    try_ld_r8_im(clu)
    try_ld_r16_im(clu)

    try_add(clu)

    try_jz(clu)

    #try_interrupt(clu)

    print(f"Total de erros: {n_erros}")

main()
