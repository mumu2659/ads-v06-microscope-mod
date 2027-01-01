"""Compile the ADS-V06 hooks and apply the fixed G10E link layout in memory."""
import os
from pathlib import Path
import shutil
from struct import pack_into
from subprocess import PIPE, run
from tempfile import TemporaryDirectory

from bcl import identify, repair, require

SRC = Path(__file__).resolve().parent / "src"
ORIGINAL = "11a038f961f5131d829ae18f3611d9a61062f5e3268cf225424b8d8862c02fd1"
MODIFIED = "4e876f6a483552b79b3516589db0b27b2303fe27959a20209ee4c52e32e977dc"


def execute(*args):
    return run(args, check=True, stdout=PIPE, text=True).stdout


def assemble(work):
    tools = {}
    for name in ("clang", "llvm-mc", "llvm-objcopy", "llvm-nm", "llvm-objdump"):
        path = Path(os.environ["LLVM_BIN"]) / name if "LLVM_BIN" in os.environ else shutil.which(name)
        require(path and Path(path).is_file(), f"missing {name}, set LLVM_BIN")
        tools[name] = path
    linker = os.getenv("LD_LLD") or os.getenv("RUST_LLD") or shutil.which("ld.lld")
    require(linker, "set LD_LLD to ld.lld or rust-lld")
    lld = [linker]
    if Path(linker).name in ("rust-lld", "lld"):
        lld.extend(["-flavor", "gnu"])
    for tool in ([tools["clang"]], lld):
        print(execute(*tool, "--version").splitlines()[0])

    flags = ["--target=mipsel-none-elf", "-march=mips32r2", "-mabi=32", "-G0",
             "-mno-abicalls", "-fno-pic"]
    cflags = ["-ffreestanding", "-fno-builtin", "-fno-stack-protector", "-fno-jump-tables",
              "-fomit-frame-pointer", "-Wall", "-Werror", "-Oz"]
    linked = {"session": ("session.c", "exit.S"), "control": ("setup.S", "control.c"),
              "storage": ("storage.S",)}
    objects = {}
    for name, sources in linked.items():
        inputs = []
        for filename in sources:
            options = list(flags)
            if filename.endswith(".c"):
                options.extend(cflags)
            if filename == "session.c":
                options.append("-fno-unroll-loops")
            obj = work / (filename + ".o")
            execute(tools["clang"], *options, "-c", SRC / filename, "-o", obj)
            inputs.append(obj)
        objects[name] = work / (name + ".elf")
        execute(*lld, "-m", "elf32ltsmip", "-T", SRC / (name + ".ld"),
                "-o", objects[name], *inputs)
    for name in ("geometry", "display", "layers", "photo", "remount", "rate"):
        obj = work / (name + ".o")
        execute(tools["llvm-mc"], "-triple=mipsel", "-mcpu=mips32r2", "-filetype=obj",
                SRC / (name + ".S"), "-o", obj)
        require("R_MIPS" not in execute(tools["llvm-objdump"], "-r", obj),
                f"unresolved relocation in {name}")
        objects[name] = obj

    def section(name, part="text"):
        result = work / (name + "." + part)
        execute(tools["llvm-objcopy"], "-O", "binary", "--only-section=." + part,
                objects[name], result)
        return result.read_bytes()

    def symbols(name, base=0):
        rows = execute(tools["llvm-nm"], "-n", objects[name]).splitlines()
        return {key: base + int(addr, 16) for addr, kind, key in map(str.split, rows)}

    return section, symbols


def jump(address):
    require(address % 4 == 0 and 0 <= address < 0x6094e8, "invalid hook target")
    return 0x08000000 | (address >> 2)


def call(address):
    return jump(address) | 0x04000000


def apply(stock):
    identify(stock, ORIGINAL, "factory application")
    with TemporaryDirectory(prefix="ads-v06-") as tmp:
        section, symbols = assemble(Path(tmp))
        app = place(stock, section, symbols)
    identify(app, MODIFIED, "G10E application")
    return app


def place(stock, section, symbols):
    app = bytearray(stock)

    def put(at, data, capacity, *, exact=False):
        require(0 < len(data) <= capacity and 0 <= at <= len(app) - capacity,
                f"section size {len(data)} outside window at {at:#x}")
        require(not exact or len(data) == capacity, f"short section at {at:#x}")
        app[at:at + capacity] = data.ljust(capacity, b"\0")

    def words(at, *values):
        pack_into("<" + "I" * len(values), app, at, *values)

    # Draw geometry. Only the two assembled spans replace instructions.
    geom = section("geometry")
    for start, end in ((0x21e168, 0x21e184), (0x21e1d8, 0x21e214)):
        put(start, geom[start-0x21e0e4:end-0x21e0e4], end-start, exact=True)

    # Shorten diagnostics to provide the linked code and state windows.
    # These two diagnostic tags are part of the tested image, not version probes.
    put(0x5b0a14, b"\nG9 MJPEG\n", 12)
    put(0x5b0a20, section("session"), 0x5f8)
    session = symbols("session", -0x80000000)
    for at, key in ((0x318470, "frame"), (0x318614, "stopping"),
                    (0x318524, "drain"), (0x3175c4, "closed")):
        words(at, call(session[key]))
    words(0x318474, 0x03c02025)
    put(0x59f068, b"G10E:T1:", 8, exact=True)

    # USB clock, camera to storage transition, and safely ejected storage return.
    put(0x5b0570, b"iperf (G9)\n", 16)
    put(0x5b0580, section("control"), 0x494)
    words(0x31ba84, jump(0x5b0580))
    put(0x5b0528, b"%s: try %s --help\n", 24)
    put(0x5b0540, section("storage", "bind"), 48)
    put(0x5b09a0, section("storage", "back"), 96)
    words(0x3128b4, jump(0x5b0540), 0)
    for at, revision in ((0x5f29e8, 0x0601), (0x5f29fc, 0x0601), (0x5f2b34, 0x0901)):
        pack_into("<H", app, at + 12, revision)

    # Photo preview, still capture, and local FileSys reopen.
    for at, part, length in ((0x2238a4, "preview", 136), (0x2239e8, "window", 12),
                              (0x223ad8, "window", 12), (0x20ae18, "ratio", 124)):
        put(at, section("photo", part), length, exact=True)
    put(0x5b1588, b"TCP window %d bytes too small\n", 120)
    put(0x5b1990, b"Unknown report %c\n", 144)
    put(0x5b15a8, section("remount", "still"), 28)
    put(0x5b15c4, section("remount", "check"), 60)
    put(0x5b19a8, section("remount", "remount"), 120)
    words(0x22965c, jump(0x5b15c4))
    words(0x221c58, call(0x5b15a8))
    words(0x2151e4, 0)

    # Idle-only quality selection and display status reply.
    put(0x5b16f8, b"Default stream\n", 16)
    put(0x5b1708, section("rate", "gate"), 64, exact=True)
    put(0x5b2a1c, b"MSS %d err\n", 12)
    put(0x5b2a28, section("rate", "select"), 32, exact=True)
    put(0x5b2a48, section("display", "reply")[0x5b2a48-0x5b1740:], 72, exact=True)
    words(0x5b06d4, call(0x5b1708))

    # Both preview entry points use the same draw routine. Retain the primary
    # display orientation for the splash and select separate OSD scanouts.
    display = symbols("display", 0x2231c0)
    require(display["photo"] == 0x2231c0 and display["mirror"] == 0x2232c4,
            "unexpected mirror entry")
    put(0x2231c0, section("display"), 612)
    words(0x1ef534, call(display["poll"]))
    words(0x1ef20c, call(display["attach"]))
    words(0x1e2dfc, jump(display["offer"]))
    words(0x1ef04c, 0x10000038)
    for at in (0x21eeb8, 0x223c80, 0x1ee8ac):
        words(at, call(display["external"]))
    words(0x2c6b20, jump(display["dispatch"]), 0)
    words(0x1eebdc, 0x02202025)
    layer = symbols("layers", 0x5b0b9c)
    require(layer["layers"] == 0x5b0d00 and layer["owned"] == 0x5b0d84,
            "unexpected layer entry")
    put(0x5b0c08, section("layers")[0x6c:], 0x184, exact=True)
    put(0x5b0ff8, section("layers", "status"), 24, exact=True)
    put(0x1f3004, section("layers", "split")[0x4c:], 60, exact=True)
    words(0x5b0a74, jump(layer["layers"]), 0x24180002)
    words(0x5b0f74, jump(layer["layers"]), 0x24180000)
    repair(app, 0x6e)
    return bytes(app)
