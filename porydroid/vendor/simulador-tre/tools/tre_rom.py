"""Lectura de la ROM de Pokémon TRE ES 3.1 y decodificación de texto GBA.

Uso como librería:
    from tre_rom import Rom
    rom = Rom("PkmnTeamRocket.gba")
    rom.text(0x08955548)
"""
import hashlib
import os
import re
import struct

ROM_BASE = 0x08000000
EXPECTED_SHA1 = "32d9e438ab791a0477fffe9f1cca750cab5a4a80"

_HERE = os.path.dirname(os.path.abspath(__file__))
_CHARMAP_PATH = os.path.join(_HERE, "charmap_es.txt")

# Códigos de control del motor de texto (no imprimibles)
EOS = 0xFF
NEWLINE = 0xFE
PLACEHOLDER_BEGIN = 0xFD
EXT_CTRL_CODE_BEGIN = 0xFC
PROMPT_SCROLL = 0xFA
PROMPT_CLEAR = 0xFB
CHAR_DYNAMIC = 0xF7


def _load_charmap(path=_CHARMAP_PATH):
    """Construye la tabla byte -> carácter desde el charmap.txt de pokeemerald."""
    table = {}
    line_re = re.compile(r"^'(.+?)'\s*=\s*([0-9A-Fa-f]{2})\s*$")
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            m = line_re.match(line.strip())
            if not m:
                continue
            ch, code = m.group(1), int(m.group(2), 16)
            if ch.startswith("\\"):
                continue  # escapes de control; se tratan aparte
            table.setdefault(code, ch)
    table[0x00] = " "
    return table


CHARMAP = _load_charmap()


class Rom:
    def __init__(self, path, check_sha1=True):
        with open(path, "rb") as fh:
            self.data = fh.read()
        self.sha1 = hashlib.sha1(self.data).hexdigest()
        if check_sha1 and self.sha1 != EXPECTED_SHA1:
            raise ValueError(
                f"SHA-1 {self.sha1} no coincide con TRE ES 3.1 ({EXPECTED_SHA1}); "
                "los offsets podrían no ser válidos."
            )

    # --- acceso a bytes ---------------------------------------------------
    def off(self, addr):
        o = addr - ROM_BASE
        if not 0 <= o < len(self.data):
            raise ValueError(f"dirección fuera de la ROM: {addr:#010x}")
        return o

    def is_ptr(self, value):
        return ROM_BASE <= value < ROM_BASE + len(self.data)

    def read(self, addr, n):
        o = self.off(addr)
        return self.data[o:o + n]

    def u8(self, addr):
        return self.data[self.off(addr)]

    def u16(self, addr):
        return struct.unpack_from("<H", self.data, self.off(addr))[0]

    def u32(self, addr):
        return struct.unpack_from("<I", self.data, self.off(addr))[0]

    # --- texto --------------------------------------------------------------
    def text(self, addr, max_len=512):
        """Lee una cadena terminada en 0xFF desde una dirección de la ROM."""
        o = self.off(addr)
        return decode(self.data[o:o + max_len])

    def text_fixed(self, addr, length):
        """Lee un campo de texto de longitud fija (nombres en structs)."""
        return decode(self.read(addr, length))


def decode(raw):
    out = []
    i = 0
    while i < len(raw):
        b = raw[i]
        if b == EOS:
            break
        if b == NEWLINE:
            out.append("\n")
        elif b in (PROMPT_SCROLL, PROMPT_CLEAR):
            out.append("\n")
        elif b == PLACEHOLDER_BEGIN:
            i += 1
            out.append("{%d}" % raw[i] if i < len(raw) else "")
        elif b == EXT_CTRL_CODE_BEGIN:
            # Código extendido: saltamos su parámetro principal.
            i += 1
            code = raw[i] if i < len(raw) else 0
            # Longitudes de los códigos de control más comunes (ver charmap.txt).
            extra = {0x01: 1, 0x02: 1, 0x03: 1, 0x04: 3, 0x05: 1, 0x06: 1,
                     0x08: 1, 0x0B: 2, 0x0C: 1, 0x0D: 1, 0x0E: 1, 0x0F: 1,
                     0x10: 2, 0x11: 1, 0x12: 1, 0x13: 1, 0x14: 1}.get(code, 0)
            i += extra
        elif b == CHAR_DYNAMIC:
            i += 1
        else:
            out.append(CHARMAP.get(b, "?"))
        i += 1
    return "".join(out)


def encode(text, length=None):
    """Codifica texto a bytes GBA (para nombres/motes del serializador)."""
    rev = {}
    for code, ch in CHARMAP.items():
        rev.setdefault(ch, code)
    rev[" "] = 0x00
    out = bytearray()
    for ch in text:
        if ch not in rev:
            raise ValueError(f"carácter no representable en GBA: {ch!r}")
        out.append(rev[ch])
    if length is None:
        out.append(EOS)
        return bytes(out)
    if len(out) > length:
        raise ValueError(f"'{text}' excede {length} caracteres")
    if len(out) < length:
        out.append(EOS)
    out.extend(b"\xff" * (length - len(out)))
    return bytes(out)
