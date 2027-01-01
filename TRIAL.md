# Compatibility and temporary boot

## Check the unit first

The reference unit had an **ADS-V06** board label, an **ADS-210926V1.2** application, an **LD655** loader and **4 MiB** SPI NOR. Its USB camera appeared as `0603:8612`. Rebranded products can share these markings. Confirm the display, sensor, board configuration and recovery options independently. Stop if any are uncertain.

Use the verified, unmodified full dump from your own unit. Keep it outside the project with a private checksum record. If you already have a verified backup, use it. This kit cannot acquire a backup over USB, UART or microSD. The reference backup was obtained with the flash removed and the contents compared across independent reads. A reliable way to restore your own unit is a prerequisite for a hardware experiment.

`python3 -I -B build.py check /path/to/factory-dump.bin` requires a 4,194,304-byte regular file. The end offset in each row is exclusive.

| Region | Expected value |
| --- | --- |
| `0x000000–0x004000` | SHA-256 `f163867e8a3a4fe7a11eb50ad2d4cf2922ba1a172206e25dd967551c1cba1600` |
| `0x004000–0x308232` | SHA-256 `ff79bbb519b189acceaf7a0689f978a03c0d7c528a055684bc0208cf16999f7d` |
| `0x308232–0x308300` | 206 zero bytes |
| `0x308300–0x309000` | 3,328 bytes of `FF` |
| `0x309000–0x400000` | Outside the build input. The builder skips this region. |
| Decoded factory application | SHA-256 `11a038f961f5131d829ae18f3611d9a61062f5e3268cf225424b8d8862c02fd1` |

A mismatch means **stop**. Retain the dump as read. Editing padding, changing the expected hashes or borrowing another microscope's image defeats the compatibility check. The checked application and loader cannot certify the unexamined tail, calibration or physical board.

## Prepare a reversible trial

**The filename determines the loader path.** On this LD655 build, `LDADS.BIN` and `FWADS.BIN` take priority and can program flash. Neither belongs on a trial card. A working onboard loader is required. This procedure cannot recover a missing flash chip or a damaged loader.

1. Use a dedicated card already known to be readable by the microscope. Preserve other data elsewhere. The reference device used a 100 MiB first FAT partition. The offline tests used MBR with a FAT32 first partition. Other layouts remain unverified.
2. After a successful [build and verification](README.md), manually place a copy of the verified **packed application** in the first partition's root as **`FW96655T.BIN`**. It must be the only BIN entry. Never copy the full 4 MiB dump or a decoded image. Check the real extension and avoid long-name aliases and hidden sidecar files.
3. Safely eject, remount read-only and run the command below on that root. Verify the intended removable volume independently. The check inspects visible filenames and file contents only. It cannot validate FAT short-name aliases, the partition table, electrical conditions or the loader's actual selection. If anything is uncertain, stop.

```sh
python3 -I -B build.py check-root "/path/to/remounted/card"
```

4. Safely eject again. With the microscope fully off, insert the card. Keep the monitor connected and powered before startup. Use stable power. Select USB Camera when the menu appears. If an update message or unexpected write appears, maintain power and do not remove media or restart during a possible write.
5. Confirm G10E with the [idle status query](USB.md) when available. Open a 1920 × 1080 MJPEG preview on the host. Move an asymmetric target and check motion and orientation separately on the LCD, HDMI and host. Check both menus and the LCD shutdown graphic. A version response alone cannot identify the boot source.

## Return to the onboard application

Stop preview and finish all card operations. Confirm there is no update or pending write. Fully power down before removing the trial card. Start without it and verify the original behavior. Keep the trial card separate or remove the trial entry offline before normal use. If an installation was triggered, removing the card does not undo it.

The model loaded the exact G10E package from contiguous and fragmented FAT32 data, set handoff flag `4` and recorded zero erase or page-program operations. It rejected a corrupted file. Booting with no card or no trial entry returned to the factory application in the model. A damaged file still present can halt startup. The model substitutes ROM decompression and peripherals. It cannot establish power-loss recovery or guarantee behavior on a different board.
