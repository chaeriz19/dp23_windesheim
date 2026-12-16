from machine import Pin, PWM, time_pulse_us
import time

STATUS_VER = 150
STATUS_DICHTBIJ = 50

trig = Pin(5, Pin.OUT)
echo = Pin(6, Pin.IN)
spinner = PWM(Pin(7), freq=50)

def run():
    global IS_CLOSE, PREV_IS_CLOSE, COUNT
    if afstand_cm() <= STATUS_DICHTBIJ:
        PREV_IS_CLOSE = IS_CLOSE
        IS_CLOSE = not IS_CLOSE
        COUNT += 1
        print(COUNT)

def afstand_cm():
    trig.off()
    time.sleep_us(2)
    trig.on()
    time.sleep_us(10)
    trig.off()
    duur = time_pulse_us(echo, 1, 30000)
    if duur < 0:
        return None
    return duur / 58

print('Startup')

while True:
    time.sleep(0.25)
    run()