from machine import Pin, PWM, time_pulse_us
import time

STATUS_VER = 50
STATUS_DICHTBIJ = 20
# thuis is plafond niet zo hoog dus VER is 50/60. 

IS_CLOSE = False
WAS_DICHTBIJ = False
TUSSEN_METINGEN = 0
OMDRAAI_METINGEN = 8   # 8 x 60 ms = ca. 0,5 s tussen 50 en 150 cm = omgedraaid
DEBUG = False          # zet op True om elke meting te printen
COUNT = 0
GESLOTEN = False

trig = Pin(5, Pin.OUT)
echo = Pin(6, Pin.IN)
spinner = PWM(Pin(7), freq=50)

MEDEWERKERS = 1
GRENS_GEEL = 80
WACHTRIJGRENS = 160
HEROPEN = 150

led_groen = Pin(39, Pin.OUT)
led_geel = Pin(2, Pin.OUT)
led_rood = Pin(4, Pin.OUT)
knop = Pin(1, Pin.IN, Pin.PULL_UP)

SEGMENTEN = {
    "a": Pin(35, Pin.OUT),
    "b": Pin(34, Pin.OUT),
    "c": Pin(15, Pin.OUT),
    "d": Pin(14, Pin.OUT),
    "e": Pin(13, Pin.OUT),
    "f": Pin(37, Pin.OUT),
    "g": Pin(38, Pin.OUT),
    "dp": Pin(16, Pin.OUT),
}

CIJFERS = {
    0: "abcdef",
    1: "bc",
    2: "abdeg",
    3: "abcdg",
    4: "bcfg",
    5: "acdfg",
    6: "acdefg",
    7: "abc",
    8: "abcdefg",
    9: "abcdfg",
}

def run():
    global IS_CLOSE, WAS_DICHTBIJ, COUNT, GESLOTEN, TUSSEN_METINGEN
    d = afstand_cm()
    if DEBUG:
        print("afstand:", d)
    IS_CLOSE = d is not None and d <= STATUS_DICHTBIJ
    IS_WEG = d is None or d > STATUS_VER

    # Teldiagram: iemand telt pas als hij eerst dichtbij was (< 50 cm)
    # en daarna helemaal uit beeld is (> 150 cm of geen echo) = de rij in gelopen.
    # Gaat hij van dichtbij terug naar 50-150 cm, dan is hij omgedraaid: telt niet.
    if IS_CLOSE:
        WAS_DICHTBIJ = True
        TUSSEN_METINGEN = 0
    elif IS_WEG:
        if WAS_DICHTBIJ and not GESLOTEN:
            COUNT += 1
            print("aantal:", COUNT)
            check_wachtrij(COUNT)
        WAS_DICHTBIJ = False
        TUSSEN_METINGEN = 0
    else:
        # Tussen 50 en 150 cm. Wie snel weggaat, komt hier heel even langs (1-3 metingen).
        # Pas als iemand hier ca. 0,5 s blijft, is hij echt omgedraaid: dan niet tellen.
        TUSSEN_METINGEN += 1
        if TUSSEN_METINGEN >= OMDRAAI_METINGEN:
            WAS_DICHTBIJ = False

    if COUNT >= WACHTRIJGRENS and not GESLOTEN and not IS_CLOSE:
        slagboom(True)
        GESLOTEN = True
        print("slagboom dicht")

def slagboom(dicht):
    spinner.duty_ns(1_500_000 if dicht else 500_000)
    time.sleep_ms(400)
    spinner.duty_ns(0)

def wachttijd_min(aantal, medewerkers):
    boten = (aantal + 5) // 6
    seconden = boten * (32 // medewerkers)
    return (seconden + 59) // 60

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

def toon_cijfer(cijfer, punt=False):
    for letter in "abcdefg":
        SEGMENTEN[letter].value(letter in CIJFERS[cijfer])
    SEGMENTEN["dp"].value(punt)

def toon_wachttijd(aantal):
    minuten = wachttijd_min(aantal, MEDEWERKERS)
    print("wachttijd:", minuten, "min")
    if minuten > 9:
        toon_cijfer(9, True)
    else:
        toon_cijfer(minuten)

def check_wachtrij(COUNT):
    toon_wachttijd(COUNT)
    groen = COUNT < GRENS_GEEL
    rood = COUNT >= WACHTRIJGRENS or GESLOTEN
    geel = not groen and not rood
    led_groen.value(groen)
    led_geel.value(geel)
    led_rood.value(rood)

def boot_vertrekt():
    global COUNT, GESLOTEN
    COUNT = max(0, COUNT - 6)
    print("boot vertrokken, aantal:", COUNT)
    if GESLOTEN and COUNT <= HEROPEN:
        slagboom(False)
        GESLOTEN = False
        print("slagboom open")
    check_wachtrij(COUNT)

print('Startup')
toon_cijfer(0)
led_groen.on()
slagboom(False)
vorige_boot = time.ticks_ms()
vorige_knop = 1
laatste_druk = time.ticks_ms()

while True:
    time.sleep_ms(60)
    run()

    knop_nu = knop.value()
    if knop_nu == 0 and vorige_knop == 1 and time.ticks_diff(time.ticks_ms(), laatste_druk) > 200:
        laatste_druk = time.ticks_ms()
        MEDEWERKERS = 2 if MEDEWERKERS == 1 else 1
        print("medewerkers:", MEDEWERKERS)
        check_wachtrij(COUNT)
    vorige_knop = knop_nu

    if time.ticks_diff(time.ticks_ms(), vorige_boot) >= 32000 // MEDEWERKERS:
        vorige_boot = time.ticks_ms()
        boot_vertrekt() 