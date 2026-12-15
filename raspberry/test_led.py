"""Étape 15, premier test sur la Raspberry Pi : fait clignoter la LED 5 fois.

Câblage : broche 11 (GPIO 17) -> résistance 220 ohms -> patte longue de la LED ;
patte courte de la LED -> broche 9 (GND).

    python3 test_led.py              # LED sur GPIO 17
    python3 test_led.py --broche 27  # si la LED est sur une autre broche GPIO
"""
import argparse
from time import sleep

from gpiozero import LED

p = argparse.ArgumentParser()
p.add_argument("--broche", type=int, default=17, help="numéro GPIO (et non numéro de broche physique)")
led = LED(p.parse_args().broche)

for k in range(1, 6):
    print(f"{k}/5 allumée")
    led.on()
    sleep(0.5)
    print(f"{k}/5 éteinte")
    led.off()
    sleep(0.5)
print("Test terminé. Si la LED a clignoté 5 fois, le câblage est bon.")
