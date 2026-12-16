from machine import Pin
import time

PINNEN = [13, 14, 15, 16, 38, 37, 35, 34]
segmenten = [Pin(p, Pin.OUT, value=0) for p in PINNEN]

while True:
    for nummer, pin in zip(PINNEN, segmenten):
        print("nu aan: GPIO", nummer)
        pin.on()
        time.sleep(1)
        pin.off()
    print("--- opnieuw ---")
