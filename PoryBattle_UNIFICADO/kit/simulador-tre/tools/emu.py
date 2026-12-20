"""Frontend libretro mínimo (headless) para mGBA, controlado desde Python.

    from emu import Emu
    e = Emu("PkmnTeamRocket.gba")
    e.run(600); e.press("A"); e.r32(0x020000A8); e.screenshot("x.png")
"""
import ctypes as C
import os
import struct

CORE = os.environ.get("MGBA_CORE", "/usr/lib/x86_64-linux-gnu/libretro/mgba_libretro.so")
BUTTONS = {"B": 0, "Y": 1, "SELECT": 2, "START": 3, "UP": 4, "DOWN": 5, "LEFT": 6,
           "RIGHT": 7, "A": 8, "X": 9, "L": 10, "R": 11}

ENV_CB = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
VIDEO_CB = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
AUDIO_CB = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
AUDIO_BATCH_CB = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
POLL_CB = C.CFUNCTYPE(None)
STATE_CB = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)


class GameInfo(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]


class MemDesc(C.Structure):
    _fields_ = [("flags", C.c_uint64), ("ptr", C.c_void_p), ("offset", C.c_size_t),
                ("start", C.c_size_t), ("select", C.c_size_t), ("disconnect", C.c_size_t),
                ("len", C.c_size_t), ("addrspace", C.c_char_p)]


class MemMap(C.Structure):
    _fields_ = [("descriptors", C.POINTER(MemDesc)), ("num", C.c_uint)]


class Emu:
    def __init__(self, rom_path, workdir="/tmp/emu"):
        os.makedirs(workdir, exist_ok=True)
        self._dir = workdir.encode()
        self.lib = C.CDLL(CORE)
        self.regions = []          # (start, length, ptr)
        self.frame = None
        self.fmt = 0
        self.keys = set()
        self.frames = 0
        self._cbs = [ENV_CB(self._env), VIDEO_CB(self._video), AUDIO_CB(lambda l, r: None),
                     AUDIO_BATCH_CB(lambda d, n: n), POLL_CB(lambda: None), STATE_CB(self._state)]
        L = self.lib
        L.retro_set_environment(self._cbs[0])
        L.retro_set_video_refresh(self._cbs[1])
        L.retro_set_audio_sample(self._cbs[2])
        L.retro_set_audio_sample_batch(self._cbs[3])
        L.retro_set_input_poll(self._cbs[4])
        L.retro_set_input_state(self._cbs[5])
        L.retro_init()
        with open(rom_path, "rb") as fh:
            self._rom = fh.read()
        self._rombuf = C.create_string_buffer(self._rom, len(self._rom))
        gi = GameInfo(os.path.abspath(rom_path).encode(), C.cast(self._rombuf, C.c_void_p), len(self._rom), None)
        if not L.retro_load_game(C.byref(gi)):
            raise RuntimeError("retro_load_game falló")
        L.retro_serialize_size.restype = C.c_size_t
        L.retro_get_memory_data.restype = C.c_void_p
        L.retro_get_memory_size.restype = C.c_size_t
        if not self.regions:
            raise RuntimeError("el núcleo no publicó mapas de memoria")

    # --- callbacks ---------------------------------------------------------
    def _env(self, cmd, data):
        cmd &= 0xFFFF
        if cmd in (9, 31):                       # system / save directory
            C.cast(data, C.POINTER(C.c_char_p))[0] = self._dir
            return True
        if cmd == 10:                            # pixel format
            self.fmt = C.cast(data, C.POINTER(C.c_int))[0]
            return True
        if cmd == 36:                            # memory maps
            mm = C.cast(data, C.POINTER(MemMap))[0]
            for i in range(mm.num):
                d = mm.descriptors[i]
                if d.ptr and d.len:
                    self.regions.append((d.start, d.len, d.ptr + d.offset))
            return True
        if cmd == 3:                             # can dupe
            C.cast(data, C.POINTER(C.c_bool))[0] = True
            return True
        return False

    def _video(self, data, w, h, pitch):
        if data:
            self.frame = (C.string_at(data, pitch * h), w, h, pitch)

    def _state(self, port, device, index, bid):
        return 1 if port == 0 and device == 1 and bid in self.keys else 0

    # --- ejecución ---------------------------------------------------------
    def run(self, n=1):
        for _ in range(n):
            self.lib.retro_run()
        self.frames += n

    def press(self, *names, hold=6, after=20):
        self.keys = {BUTTONS[n] for n in names}
        self.run(hold)
        self.keys = set()
        self.run(after)

    def run_until(self, cond, max_frames=3600, step=1):
        for _ in range(0, max_frames, step):
            self.run(step)
            if cond():
                return True
        return False

    # --- memoria -------------------------------------------------------------
    def _ptr(self, addr, n):
        for start, length, ptr in self.regions:
            if start <= addr and addr + n <= start + length:
                return ptr + (addr - start)
        raise ValueError(f"dirección no mapeada: {addr:#x}")

    def read(self, addr, n):
        return C.string_at(self._ptr(addr, n), n)

    def write(self, addr, data):
        C.memmove(self._ptr(addr, len(data)), bytes(data), len(data))

    def r8(self, a): return self.read(a, 1)[0]
    def r16(self, a): return struct.unpack("<H", self.read(a, 2))[0]
    def r32(self, a): return struct.unpack("<I", self.read(a, 4))[0]
    def w8(self, a, v): self.write(a, struct.pack("<B", v & 0xFF))
    def w16(self, a, v): self.write(a, struct.pack("<H", v & 0xFFFF))
    def w32(self, a, v): self.write(a, struct.pack("<I", v & 0xFFFFFFFF))

    # --- estados y guardado ---------------------------------------------------
    def save_state(self):
        n = self.lib.retro_serialize_size()
        buf = C.create_string_buffer(n)
        if not self.lib.retro_serialize(buf, n):
            raise RuntimeError("serialize falló")
        return buf.raw

    def load_state(self, blob):
        buf = C.create_string_buffer(blob, len(blob))
        if not self.lib.retro_unserialize(buf, len(blob)):
            raise RuntimeError("unserialize falló")

    def save_ram(self):
        p, n = self.lib.retro_get_memory_data(0), self.lib.retro_get_memory_size(0)
        return C.string_at(p, n) if p and n else b""

    def load_save_ram(self, blob):
        p, n = self.lib.retro_get_memory_data(0), self.lib.retro_get_memory_size(0)
        if not p or n < len(blob):
            raise RuntimeError("SRAM no disponible")
        C.memmove(p, blob, len(blob))

    # --- captura ----------------------------------------------------------------
    def screenshot(self, path, scale=1):
        from PIL import Image
        raw, w, h, pitch = self.frame
        if self.fmt == 1:                         # XRGB8888
            img = Image.frombuffer("RGBX", (w, h), raw, "raw", "BGRX", pitch, 1).convert("RGB")
        else:                                     # RGB565
            px = bytearray()
            for y in range(h):
                row = raw[y * pitch:y * pitch + w * 2]
                for (v,) in struct.iter_unpack("<H", row):
                    px += bytes(((v >> 11) << 3, ((v >> 5) & 63) << 2, (v & 31) << 3))
            img = Image.frombytes("RGB", (w, h), bytes(px))
        if scale != 1:
            img = img.resize((w * scale, h * scale), Image.NEAREST)
        img.save(path)
        return path
