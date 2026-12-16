from machine import Pin, PWM, time_pulse_us
import time

TRIG = 5
ECHO = 6
SERVO = 7
LED_ROOD = 8
LED_GEEL = 9
LED_GROEN = 10
KNOP = 11
SEG_PINS = (12, 13, 14, 15, 16, 17, 18, 21)

PER_BOOMSTAM = 6
INTERVAL_MS = 32000
GRENS_GEEL = 80
WACHTRIJGRENS = 160
HEROPEN = 150
VER = 150
DICHTBIJ = 50
MEETCYCLUS_MS = 60
DEBOUNCE_MS = 200

OPSTARTEN = "Opstarten"
GROEN = "Groen"
GEEL = "Geel"
ROOD_WACHT = "Rood: wacht op vrije doorgang"
ROOD_DICHT = "Rood: gesloten"

# segmenten a, b, c, d, e, f, g
CIJFERS = {
    0: (1, 1, 1, 1, 1, 1, 0),
    1: (0, 1, 1, 0, 0, 0, 0),
    2: (1, 1, 0, 1, 1, 0, 1),
    3: (1, 1, 1, 1, 0, 0, 1),
    4: (0, 1, 1, 0, 0, 1, 1),
    5: (1, 0, 1, 1, 0, 1, 1),
    6: (1, 0, 1, 1, 1, 1, 1),
    7: (1, 1, 1, 0, 0, 0, 0),
    8: (1, 1, 1, 1, 1, 1, 1),
    9: (1, 1, 1, 1, 0, 1, 1),
}

class Wachtrij:
    def __init__(self):
        self.trig = Pin(TRIG, Pin.OUT)
        self.echo = Pin(ECHO, Pin.IN)
        self.servo = PWM(Pin(SERVO), freq=50)
        self.led_rood = Pin(LED_ROOD, Pin.OUT)
        self.led_geel = Pin(LED_GEEL, Pin.OUT)
        self.led_groen = Pin(LED_GROEN, Pin.OUT)
        self.knop = Pin(KNOP, Pin.IN, Pin.PULL_UP)
        self.segmenten = [Pin(p, Pin.OUT) for p in SEG_PINS]
        self.toestand = OPSTARTEN
        self.tel_toestand = "leeg"
        self.aantal = 0
        self.medewerkers = 1

    def afstand_cm(self):
        self.trig.off()
        time.sleep_us(2)
        self.trig.on()
        time.sleep_us(10)
        self.trig.off()
        duur = time_pulse_us(self.echo, 1, 30000)
        if duur < 0:
            return None
        return duur / 58

    def slagboom(self, dicht):
        self.servo.duty_ns(1_500_000 if dicht else 500_000)
        time.sleep_ms(400)
        self.servo.duty_ns(0)

    def toon(self, cijfer, punt=False):
        for pin, aan in zip(self.segmenten, CIJFERS[cijfer] + (1 if punt else 0,)):
            pin.value(aan)

    def interval_ms(self):
        return INTERVAL_MS // self.medewerkers

    def wachttijd_min(self):
        boomstammen = (self.aantal + PER_BOOMSTAM - 1) // PER_BOOMSTAM
        seconden = boomstammen * self.interval_ms() // 1000
        return (seconden + 59) // 60

    def toon_wachttijd(self):
        minuten = self.wachttijd_min()
        if minuten > 9:
            self.toon(9, True)
        else:
            self.toon(minuten)

    def exit(self, toestand, nieuw):
        if toestand == GROEN:
            self.led_groen.off()
        elif toestand == GEEL:
            self.led_geel.off()
        elif toestand == ROOD_WACHT and nieuw == GEEL:
            self.led_rood.off()
        elif toestand == ROOD_DICHT:
            self.slagboom(False)
            self.led_rood.off()

    def entry(self, toestand):
        if toestand == GROEN:
            self.led_groen.on()
        elif toestand == GEEL:
            self.led_geel.on()
        elif toestand == ROOD_WACHT:
            self.led_rood.on()
        elif toestand == ROOD_DICHT:
            self.tel_toestand = "leeg"
            self.slagboom(True)

    def ga_naar(self, nieuw):
        self.exit(self.toestand, nieuw)
        self.toestand = nieuw
        self.entry(nieuw)
        print("toestand:", nieuw, "| aantal:", self.aantal)

    def tel(self, d):
        if d is None or d > VER:
            geteld = self.tel_toestand == "dichtbij"
            self.tel_toestand = "leeg"
            return geteld
        if d > DICHTBIJ:
            self.tel_toestand = "ver"
        elif self.tel_toestand == "ver":
            self.tel_toestand = "dichtbij"
        return False

    def afstand_gemeten(self, d):
        if self.toestand == ROOD_DICHT:
            return
        if self.tel(d):
            self.aantal += 1
            print("aantal:", self.aantal)
            self.toon_wachttijd()
            if self.toestand == GROEN and self.aantal >= GRENS_GEEL:
                self.ga_naar(GEEL)
            elif self.toestand == GEEL and self.aantal >= WACHTRIJGRENS:
                self.ga_naar(ROOD_WACHT)
        if self.toestand == ROOD_WACHT and (d is None or d > DICHTBIJ):
            self.ga_naar(ROOD_DICHT)

    def boomstam_vertrokken(self):
        self.aantal = max(0, self.aantal - PER_BOOMSTAM)
        print("boomstam vertrokken, aantal:", self.aantal)
        self.toon_wachttijd()
        if self.toestand == GEEL and self.aantal < GRENS_GEEL:
            self.ga_naar(GROEN)
        elif self.toestand in (ROOD_WACHT, ROOD_DICHT) and self.aantal <= HEROPEN:
            self.ga_naar(GEEL)

    def knop_ingedrukt(self):
        self.medewerkers = 2 if self.medewerkers == 1 else 1
        print("medewerkers:", self.medewerkers)
        self.toon_wachttijd()

    def opstarten(self, start):
        self.toestand = OPSTARTEN
        self.aantal = 0
        self.medewerkers = 1
        self.tel_toestand = "leeg"
        self.led_rood.off()
        self.led_geel.off()
        self.led_groen.off()
        self.slagboom(False)
        self.toon(0)
        self.aantal = start
        self.toon_wachttijd()
        if start >= WACHTRIJGRENS:
            self.ga_naar(ROOD_WACHT)
        elif start >= GRENS_GEEL:
            self.ga_naar(GEEL)
        else:
            self.ga_naar(GROEN)

    def run(self, start=0):
        self.opstarten(start)
        nu = time.ticks_ms()
        volgende_meting = nu
        vorige_boomstam = nu
        laatste_druk = nu
        vorige_knop = 1
        while True:
            nu = time.ticks_ms()

            knop = self.knop.value()
            if knop == 0 and vorige_knop == 1 and time.ticks_diff(nu, laatste_druk) > DEBOUNCE_MS:
                laatste_druk = nu
                self.knop_ingedrukt()
            vorige_knop = knop

            if time.ticks_diff(nu, vorige_boomstam) >= self.interval_ms():
                vorige_boomstam = nu
                self.boomstam_vertrokken()

            if time.ticks_diff(nu, volgende_meting) >= 0:
                volgende_meting = time.ticks_add(nu, MEETCYCLUS_MS)
                self.afstand_gemeten(self.afstand_cm())

            time.sleep_ms(5)
