"""Utilidades de desensamblado THUMB sobre la ROM (análisis estático)."""
import re
import struct
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

_md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)


class Dis:
    def __init__(self, path):
        self.d = open(path, "rb").read()

    def u32(self, a):
        return struct.unpack_from("<I", self.d, a - 0x08000000)[0]

    def lit(self, ins):
        """Valor de un `ldr rX, [pc, #imm]`."""
        imm = int(ins.op_str.split("#")[-1].rstrip("]"), 16)
        return self.u32(((ins.address + 4) & ~3) + imm)

    def dis(self, addr, n=60, stop_at_ret=True):
        out, a = [], addr
        while len(out) < n:
            got = list(_md.disasm(self.d[a - 0x08000000:a - 0x08000000 + 4], a, count=1))
            if not got:
                a += 2
                continue
            i = got[0]
            out.append(i)
            a += i.size
            if stop_at_ret and (i.mnemonic == "pop" and "pc" in i.op_str or
                                (i.mnemonic == "bx" and i.op_str == "lr")):
                break
        return out

    def show(self, addr, n=60, stop_at_ret=True):
        for i in self.dis(addr, n, stop_at_ret):
            extra = ""
            if i.mnemonic == "ldr" and "[pc" in i.op_str:
                extra = f"  ; ={self.lit(i):#010x}"
            print(f"{i.address:#x} {i.mnemonic} {i.op_str}{extra}")

    def refs(self, value):
        """Direcciones (alineadas) donde aparece `value` como literal de 32 bits."""
        b = struct.pack("<I", value)
        return [m.start() + 0x08000000 for m in re.finditer(re.escape(b), self.d) if m.start() % 4 == 0]

    def func_start(self, addr, back=0x400):
        """Busca hacia atrás el `push {..., lr}` más cercano."""
        a = addr & ~1
        while a > addr - back:
            a -= 2
            h = struct.unpack_from("<H", self.d, a - 0x08000000)[0]
            if (h & 0xFF00) == 0xB500:          # push {..., lr}
                return a
        return None

    def bl_targets(self, addr, n=80):
        return [int(i.op_str.lstrip("#"), 16) for i in self.dis(addr, n) if i.mnemonic == "bl"]
