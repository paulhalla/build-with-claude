"""Exercise the on-board hardware on a freshly-flashed M5Stack.

Useful both as a functional test and as model identification: the
I2C bus scan is the cleanest way to distinguish a Basic (only 0x75
IP5306) from a Gray (adds 0x68/0x69 IMU) from a FIRE (also 0x34 AXP).
Core2 and CoreS3 have different chipsets still — see
references/hardware_signatures.md.
"""

from __future__ import annotations

import argparse
import time

import mpy_repl


SMOKE_SCRIPT = """
import M5
import os
import time
from machine import I2C, Pin

M5.begin()

# Internal I2C bus pins differ by board. The classic Core uses
# SDA=21/SCL=22, but GPIO22 does not physically exist on the ESP32-S3
# (pins 22-25 are not bonded out), so those pins raise "invalid pin"
# on any S3 board. Pick by os.uname().machine so one smoke test covers
# the whole family. Match specific board families, NOT a broad "S3"
# substring — the Cardputer and CoreS3 are both S3 but use different
# internal buses, so a catch-all would mis-scan the CoreS3.
#
#   Board                       (SDA, SCL)  Notes
#   Classic Core (ESP32)        (21, 22)    Basic/Gray/Fire/Core2 internal bus
#   Cardputer / Cardputer-Adv   (8,  9)     hosts TCA8418 keyboard (0x34); the
#                                           Adv adds the IMU (0x69) + sensors.
#                                           Verified on a Cardputer-Adv.
#   CoreS3 / CoreS3 SE          (12, 11)    from M5Stack docs; NOT verified here.
I2C_PINS = (
    ('Cardputer', (8, 9)),
    ('CoreS3', (12, 11)),
    ('Core S3', (12, 11)),
)
try:
    machine_id = os.uname().machine
except Exception:
    machine_id = ''
_sda, _scl = 21, 22
for _key, _pins in I2C_PINS:
    if _key in machine_id:
        _sda, _scl = _pins
        break
try:
    i2c = I2C(0, sda=Pin(_sda), scl=Pin(_scl), freq=100000)
    devs = i2c.scan()
    print('I2C', [hex(d) for d in devs], 'pins', (_sda, _scl), repr(machine_id))
except Exception as e:
    print('I2C-FAIL', e, 'pins', (_sda, _scl), repr(machine_id))

# LCD test — fill 3 colors briefly.
try:
    M5.Lcd.fillScreen(0xF800)  # red
    time.sleep_ms(250)
    M5.Lcd.fillScreen(0x07E0)  # green
    time.sleep_ms(250)
    M5.Lcd.fillScreen(0x001F)  # blue
    time.sleep_ms(250)
    M5.Lcd.fillScreen(0x0000)
    M5.Lcd.setCursor(10, 10)
    M5.Lcd.print('M5 SMOKE TEST OK')
    print('LCD-OK')
except Exception as e:
    print('LCD-FAIL', e)

# Speaker beep.
try:
    M5.Speaker.tone(1000, 150)
    print('SPK-OK')
except Exception as e:
    print('SPK-FAIL', e)

# Buttons — just read state, don't wait.
try:
    a = M5.BtnA.isPressed()
    b = M5.BtnB.isPressed()
    c = M5.BtnC.isPressed() if hasattr(M5, 'BtnC') else None
    print('BTN', a, b, c)
except Exception as e:
    print('BTN-FAIL', e)

print('SMOKE-DONE')
"""


def main() -> int:
    ap = argparse.ArgumentParser(description="Smoke-test an M5Stack.")
    ap.add_argument("--port", required=True)
    args = ap.parse_args()

    s = mpy_repl.open_port(args.port)
    try:
        mpy_repl.interrupt_to_repl(s)
        out = mpy_repl.exec_and_capture(s, SMOKE_SCRIPT, settle=3.0)
        out = mpy_repl.collect_until(s, out, "SMOKE-DONE", timeout=15.0)
    finally:
        s.close()
    print(mpy_repl.strip_paste_echo(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
