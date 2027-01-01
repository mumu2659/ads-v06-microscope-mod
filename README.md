# ADS-V06 microscope · G10E

The stock microscope replaced its live LCD view with a blue screen in USB Camera mode. Focusing by hand then depended on the delayed computer preview. **G10E keeps the LCD live while sending video to an HDMI monitor and a USB host.** The three displays showed the same moving subject with the same orientation on one ADS-V06.

This kit rebuilds a specific application from **your own matching factory backup**. It contains the modification sources, a local builder and tests. No factory dump, prebuilt firmware, installer or host application is included. Use only material you have permission to work with. Keep all firmware files private.

## What was tested

| Feature | Result and boundary |
| --- | --- |
| Three displays | LCD, HDMI and Mac followed motion. The monitor was connected and powered before startup. HDMI hot-plugging during capture is unsupported. |
| Video and focus | The Mac received 1920 × 1080 MJPEG. The LCD is useful for manual focusing. Two one-minute Mac runs at the same setting averaged 21.06 and 29.88 fps. Intermittent USB and decoding errors remain. |
| Menus and photos | Both menus and the LCD shutdown image were upright. Photo preview filled the LCD at the tested setting. Still-image geometry has not been measured precisely. |
| USB extensions | 60, 80 and 100 KiB per-frame targets, host clock synchronization and card access require [host controls](USB.md). Card access pauses video. |
| Boot | One microscope ran G10E from microSD and later from onboard flash. The factory-to-trial path below was checked in a loader simulation. A second factory-state unit has not been tested. |

## Start here

1. Read [compatibility, backup and return to stock](TRIAL.md). The supported combination is ADS-V06, LD655, ADS-210926V1.2 and a matching 4 MiB image. A similar enclosure, board marking or USB ID alone cannot establish compatibility.
2. Use `check` below before compiling. It reads a regular file and checks the loader, application and padding. It does not contact the microscope. If you only have an update file or a RAM capture, stop here.
3. Rebuild in memory and compare both digests below. Export only to a private local directory if needed. Use the [trial checklist](TRIAL.md) before handling media. This kit provides no permanent installation procedure.

## Build on a local machine

Run from this directory. The verified setup used macOS on Apple silicon, Python 3.14.3, LLVM/Clang 20.1.8 with MIPS support and LLD 21.1.8 via `rust-lld`. The Python code uses only the standard library. The image checks and synthetic tests need no compiler. Other toolchains may generate different instructions. A mismatch stops the build before export.

```sh
export ADS_FACTORY="/absolute/path/to/your/factory-dump.bin"
python3 -I -B build.py check "$ADS_FACTORY"
```

Put `clang`, `llvm-mc`, `llvm-nm`, `llvm-objdump` and `llvm-objcopy` together in `LLVM_BIN` or on `PATH`. Set `LD_LLD` to the full path to `rust-lld` or `ld.lld`. With the tested Homebrew LLVM and a Rust toolchain containing `rust-lld`, the following selects the host tools.

```sh
export LLVM_BIN="/opt/homebrew/opt/llvm@20/bin"
host="aarch64-apple-darwin"
export LD_LLD="$HOME/.rustup/toolchains/stable-$host/lib/rustlib/$host/bin/rust-lld"
test -x "$LLVM_BIN/llvm-mc" && test -x "$LD_LLD"
python3 -I -B build.py build "$ADS_FACTORY"
python3 -I -B test_build.py -v
```

The first command below creates a new private file. It refuses an existing destination, including a dangling symlink. Use local storage with hard-link support. Do not run the export on removable media. The second command verifies the exported file against both pinned digests.

```sh
python3 -I -B build.py build "$ADS_FACTORY" --output ./trial.bcl1
python3 -I -B build.py verify ./trial.bcl1
```

| G10E output | Bytes | SHA-256 |
| --- | ---: | --- |
| Decoded application | 6,329,576 | `4e876f6a483552b79b3516589db0b27b2303fe27959a20209ee4c52e32e977dc` |
| Packed BCL1 application | 3,162,880 | `c9059fd01be0d8bf9d563d3cfbf16cdc9d738bcfacbe87dbfc2d0c68c489a894` |

The packed file contains vendor application data reconstructed locally. Do not upload it in releases, issues, logs or pull requests. A matching digest identifies the file. It cannot verify the hardware or prove how the device booted.

## How the modification works

- [Session](src/session.c) and [layer control](src/layers.S) check the frame buffers and video state before revealing live video. The two outputs have separate overlays. The LCD and HDMI menus use different orientations of the graphics buffer.
- [Display routing](src/display.S) retains one source frame while scaling to both local outputs. USB keeps its own preview stream. The route stays fixed during capture.
- [Photo preview](src/photo.S) changes the selected view geometry. [Capture and remount hooks](src/remount.S) keep the still dimensions separate and reopen local storage after an eligible card session.
- [USB control](src/control.c), [rate selection](src/rate.S) and [storage return](src/storage.S) implement the optional [host protocol](USB.md).
- [The patcher](patch.py) compiles the hooks, shortens several help messages to make space and places the new sections at fixed decoded offsets. It uses [llvm-mc](https://llvm.org/docs/CommandGuide/llvm-mc.html) and [llvm-objcopy](https://llvm.org/docs/CommandGuide/llvm-objcopy.html) for assembly and section extraction. The fixed offsets apply only to the exact supported input.
- [The codec](bcl.py) reuses the stock compression choices outside the intervals in [layout.txt](src/layout.txt). The map contains only hexadecimal interval starts, spans and relative match offsets, lengths and distances. All literals come from the locally rebuilt application. The builder verifies every match, fixes the two checksums and decodes the result again. The map pins this release and is unsuitable for arbitrary firmware edits.

## Reproduction checks

`python3 -I -B test_build.py -v` runs ten synthetic tests. With `ADS_FACTORY` set it also checks rejected changes to protected regions, rebuilds the package, tests an unrelated synthetic tail and exercises the trial directory check. The two integration tests report a skip when the image is absent.

If a check fails, report the step, exception, Python version and compiler versions. Remove personal paths and identifiers. Never attach a dump, generated package or private photographs.
