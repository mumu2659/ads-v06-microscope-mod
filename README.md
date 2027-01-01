# ADS-V06 USB microscope firmware mod for three-screen viewing

The original firmware turned the LCD blue in USB camera mode. Manual focusing meant waiting for the Mac preview to catch up. Connecting an HDMI monitor also disabled the LCD preview.

**G10E shows live video on all three screens at once.** You can focus using the LCD while the HDMI monitor and Mac show the same scene.

## Firmware changes

| Build | What changed |
| --- | --- |
| G2–G3 | Re-enabled LCD refresh during USB streaming. The firmware waits for frames to advance before hiding the blue overlay. |
| G4–G9 | Added USB clock sync, switching between video and microSD access, and three MJPEG quality settings. Separated the full-width photo preview from the saved image dimensions. |
| G10 | Kept the LCD on display controller IDE1 and routed HDMI to IDE2. The drawing routine takes one frame, scales it for both displays, and releases it once. |
| G10B | HDMI showed a menu over blue while the LCD and Mac showed video. The HDMI output had its own overlay, so the firmware now controls both overlays independently. |
| G10C–G10D | Fixed a 90° menu rotation by keeping the LCD’s rotated menu buffer and using the original, unrotated buffer for HDMI. |
| G10E | Fixed the sideways shutdown image by basing rotation on the display that actually receives the image. |

## Verification

We disabled both the temporary boot file and the update file on the microSD card. With HDMI connected at power-on, the microscope booted G10E from onboard flash. All three screens tracked a moving target. Both menus and the LCD shutdown image were upright. The Mac received 1080p MJPEG, with intermittent USB and decoding errors.

*Independent modification of one ADS-V06 board originally running `ADS-210926V1.2`. G2 through G10E are project build labels.*
