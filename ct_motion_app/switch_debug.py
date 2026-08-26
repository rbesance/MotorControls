"""
switch_debug.py

Prints the raw TS bitmask for each axis whenever it changes.
Use this to verify which bits correspond to which physical switches.
Press P + Enter to stop.
"""

import sys
import time
import threading

from galil_controller import GalilController
from config import CONTROLLER_ADDRESS

AXES = {"A": "Theta", "B": "Z"}

stop_event = threading.Event()


def _listen_for_p() -> None:
    try:
        import msvcrt
        while not stop_event.is_set():
            if msvcrt.kbhit():
                if msvcrt.getwch().lower() == "p":
                    stop_event.set()
            time.sleep(0.05)
    except ImportError:
        for line in sys.stdin:
            if line.strip().lower() == "p":
                stop_event.set()
                break


def main() -> None:
    controller = GalilController(CONTROLLER_ADDRESS)
    controller.connect()
    print("Connected. Printing TS bitmask on change — press P to stop.\n")
    print(f"  {'Axis':<10} {'Raw':>4}   Bits")
    print(f"  {'-'*10} {'-'*4}   {'--------'}")

    threading.Thread(target=_listen_for_p, daemon=True).start()

    prev = {axis: None for axis in AXES}

    try:
        while not stop_event.is_set():
            for axis, label in AXES.items():
                raw = int(float(controller.command(f"TS{axis}")))
                if raw != prev[axis]:
                    print(f"  {label:<10} {raw:>4}   {raw:08b}")
                    prev[axis] = raw
            time.sleep(0.05)
    finally:
        controller.close()
        print("\nDisconnected.")


if __name__ == "__main__":
    main()
