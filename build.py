#!/usr/bin/env python3
"""Reproduce the ADS-V06 G10E application locally. No device or installer access."""
import argparse
import os
from pathlib import Path
from subprocess import CalledProcessError
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bcl
import patch
from bcl import checksum, identify, require

FLASH_SIZE = 0x400000
APP_SIZE = 0x6094e8
PACKAGE_SIZE = 0x304300
BOOT_SHA = "f163867e8a3a4fe7a11eb50ad2d4cf2922ba1a172206e25dd967551c1cba1600"
FACTORY_SHA = "ff79bbb519b189acceaf7a0689f978a03c0d7c528a055684bc0208cf16999f7d"
PACKAGE_SHA = "c9059fd01be0d8bf9d563d3cfbf16cdc9d738bcfacbe87dbfc2d0c68c489a894"
LAYOUT_SHA = "afddd201064a9405be898b5e7694cc4510b38b3a6ddda1d8042ce9fee6b0a0e7"
TRIAL = "FW96655T.BIN"


def read_regular(path, size, limit=None):
    require(path.is_file() and not path.is_symlink(), "expected a regular file, no symlinks")
    with path.open("rb", buffering=0) as stream:
        require(os.fstat(stream.fileno()).st_size == size, f"expected exactly {size} bytes")
        wanted = size if limit is None else limit
        data = stream.read(wanted)
    require(len(data) == wanted, "short read")
    return data


def factory(path):
    # The device-specific tail is deliberately never read.
    raw = read_regular(path, FLASH_SIZE, 0x309000)
    stock = raw[0x4000:0x308232]
    identify(raw[:0x4000], BOOT_SHA, "LD655 loader")
    identify(stock, FACTORY_SHA, "factory BCL1")
    require(raw[0x308232:0x308300] == bytes(206) and
            raw[0x308300:] == b"\xff" * 0xd00, "unrecognized factory sector padding")
    app = bcl.unpack(stock, APP_SIZE)
    identify(app, patch.ORIGINAL, "decoded factory application")
    require(app[0x140:0x14e] == b"ADS-210926V1.2", "unexpected application ID")
    require(checksum(stock) == checksum(app) == 0, "factory checksum failed")
    return stock, app


def verify(package):
    require(len(package) == PACKAGE_SIZE, "wrong G10E length")
    identify(package, PACKAGE_SHA, "G10E BCL1")
    app = bcl.unpack(package, APP_SIZE)
    identify(app, patch.MODIFIED, "decoded G10E")
    require(checksum(package) == checksum(app) == 0, "G10E checksum failed")
    require(app[0x59f068:0x59f070] == b"G10E:T1:", "missing application tag")
    return app


def build(stock, original):
    plan = (patch.SRC / "layout.txt").read_bytes()
    identify(plan, LAYOUT_SHA, "layout")
    app = patch.apply(original)
    package = bcl.repack(stock, app, plan.decode("ascii"))
    require(verify(package) == app, "round trip failed")
    return package


def destination(path):
    require(path.suffix == ".bcl1", "output must end in .bcl1")
    folder = path.parent.resolve(strict=True)
    require(folder.is_dir(), "missing output directory")
    # Reject common removable-media paths. No attempt to identify a physical disk.
    require(folder.parts[1:2] not in (("Volumes",), ("media",), ("mnt",), ("dev",))
            and folder.parts[1:3] != ("run", "media"), "choose local storage")
    require(not os.path.lexists(path), "output already exists")
    return folder / path.name


def export(package, path):
    target = destination(path)
    # Publish only complete, read-verified bytes. link() fails on existing files.
    with TemporaryDirectory(dir=target.parent, prefix=".ads-v06-") as tmp:
        candidate = Path(tmp) / "result"
        with candidate.open("xb") as f:
            os.fchmod(f.fileno(), 0o600)
            f.write(package)
            f.flush()
            os.fsync(f.fileno())
        verify(read_regular(candidate, PACKAGE_SIZE))
        os.link(candidate, target)
    return target


def check_root(root):
    """Inspect visible names and payload, without writing or probing a disk."""
    require(root.is_dir() and not root.is_symlink(), "choose the actual root directory")
    names = []
    for entry in root.iterdir():
        name = entry.name.rstrip(" .").upper()
        if name.endswith(".BIN"):
            names.append(entry.name)
    require(names == [TRIAL], f"expected exactly one BIN entry named {TRIAL}")
    verify(read_regular(root / TRIAL, PACKAGE_SIZE))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="action", required=True)
    for name, help_text in (("check", "validate your 4 MiB factory dump"),
                            ("build", "build in memory, optionally export to a new local file"),
                            ("verify", "verify an existing G10E package"),
                            ("check-root", "check trial filename and payload in a directory")):
        sub = cmds.add_parser(name, help=help_text)
        sub.add_argument("path", type=Path)
        if name == "build":
            sub.add_argument("--output", type=Path, help="new local .bcl1 file, never a BIN")
    args = parser.parse_args()
    if args.action == "check-root":
        check_root(args.path)
        print("PASS visible BIN names and G10E contents only. Media and hardware unverified.")
        return
    if args.action == "verify":
        verify(read_regular(args.path, PACKAGE_SIZE))
    else:
        stock, original = factory(args.path)
        print("PASS LD655 and ADS-210926V1.2 image checks. Hardware unverified.")
        if args.action == "check":
            return
        output = destination(args.output) if args.output else None
        package = build(stock, original)
        if output:
            print("Created", export(package, output))
        else:
            print("In-memory build. No package saved.")
    print("PASS G10E application SHA-256", patch.MODIFIED)
    print("PASS G10E BCL1", PACKAGE_SIZE, "bytes SHA-256", PACKAGE_SHA)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, CalledProcessError, KeyError) as exc:
        sys.exit(f"REFUSED {exc}")
