# Outdoor preview brightness

The camera uses a window-local SDR brightness override when automatic
brightness is enabled, the camera is resumed and focused, the ambient light
reaches 10,000 lux, and power saving and thermal checks permit it. The override
is released below 6,000 lux or when focus is lost. No global setting is written.
The light sensor is unregistered on focus loss, pause and destruction.

Tested on OnePlus 8T (KB2003, SDK 37) on 2026-12-06:

- Two physical flashlight trials triggered and released the override:
  09:54:36.821 to 09:54:43.421 (6.600 seconds);
  09:55:00.222 to 09:55:05.021 (4.799 seconds).
- Display returned to automatic brightness after illumination ended.
- Back navigation unregistered the light sensor; reopening registered it again.
- System screen_brightness_mode, screen_auto_brightness_adj and
  screen_brightness were unchanged across the exit.
- No crash was observed in these test windows; 32 repository tests passed.

This is maximum normal SDR window brightness, not hardware HBM.
The on-change light sensor determines when the controller reevaluates
power-saving, thermal and automatic-brightness conditions; these changes
have not been independently tested under steady illumination. Exit while
the boost is active, screen flash interaction, 9R hardware and other ROMs
also remain to be tested. The thresholds are initial tuning values.
