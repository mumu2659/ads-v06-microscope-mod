# Optional G10E host controls

A standard UVC viewer can display the video. These additional vendor requests are only for the matching, deliberately modified ADS-V06. Do not probe unrelated cameras. The builder sends no USB requests.

## Identify the running application

Close the video stream and wait for the encoder to idle. Hold exclusive access to a single known camera on its expected port. The reference camera reported `0603:8612` with `bcdDevice 0x0901`. These descriptors alone do not identify G10E.

Camera requests use `bmRequestType=0xC0` and `wLength=12`. A valid reply starts with `41 44 53 05` in hex. Separate control transfers by at least 250 ms on the reference setup. Stop on a short reply, bad tag, busy state, session change or timeout. Never repeat an uncertain write or mode change automatically.

| Operation | bRequest | wValue | wIndex | Expected reply |
| --- | --- | --- | --- | --- |
| Query quality and version | `0xD1` | `0x3952` | `0` | Two little-endian 32-bit words after the tag |
| Set target while idle | `0xD1` | `0x3952` | `60`, `80` or `100` decimal | Requested target in bytes, then status |
| Read local clock | `0xD0` | `0x5341` | `0x3606` | Calendar fields and idle state |
| Request card access | `0xD2` | `0x534D` | `0x3544` | Final byte `5` indicates a queued request |

For `0xD1`, the first word must be 61,440, 81,920 or 102,400. The second must satisfy `(status & ~0x3f) == 0xa500`. Bit 0 indicates a secondary layout. If clear, the low six bits must all be zero. Bits 1–5 report the low five display-control bits when the second layout is active. Confirm a moving image on HDMI separately. After a quality change, query again before reopening preview.

## Clock

The clock reply is a little-endian 16-bit year followed by single-byte month, day, hour, minute, second and state. State `3` is idle. State `0` means defer. Keep the host's local wall time in the range 2000–2099. The camera stores no time zone in this exchange.

When idle and a correction is necessary, freeze one valid timestamp. Encode it as follows.

```python
request = 0xD4 + (hour >> 4)
value = ((year - 2000) << 9) | (month << 5) | day
index = ((hour & 15) << 12) | (minute << 6) | second
```

Send the prepare request. Require the exact same calendar fields and state `1`. After the transfer gap, commit with `request + 2` and the identical value and index. Send no intervening requests. Abort if the timestamp is 1.5 seconds old or the session changed. Require final byte `2`, then read back the date and time. An acknowledgement by itself does not prove clock retention across power loss.

## Card session

1. Stop video and require two idle clock replies before requesting card access. Wait for the reader to appear on the same port. The reference reader reported `0603:8611` with `bcdDevice 0x0601`.
2. Confirm the reader and its volume belong to the intended microscope. Finish all writes and safely eject the **whole medium** through the operating system. Confirm no volumes remain mounted and the same reader session is still present.
3. Only then send one reader request with `bmRequestType=0x40`, `bRequest=0xD8`, `wValue=0x3652`, `wIndex=0x4350` and no data. Interface teardown can interrupt the response. Observe re-enumeration without resending.
4. Recheck the new camera session on the same port and the G10E version before opening video. If any check fails, preserve the current state. Never format a card in response to a failed mount.
