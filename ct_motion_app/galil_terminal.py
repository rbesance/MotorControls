#!/usr/bin/env python3
"""
galil_terminal.py - Interactive terminal for Galil DMC 4020 motor controller.

Usage:
    python galil_terminal.py [IP_ADDRESS]

If IP_ADDRESS is omitted, CONTROLLER_ADDRESS from config.py is used.
Type Galil commands at the prompt. Type 'quit' or 'exit' to disconnect.

Special commands:
    quit / exit     Disconnect and close
    help            Print a quick reference of common Galil commands
    tc              Query the controller error code (TC1)
"""

import sys

import gclib

# Enable command history with arrow keys if readline is available (Linux/macOS).
# On Windows, install pyreadline3 for the same effect: pip install pyreadline3
try:
    import readline  # noqa: F401
except ImportError:
    pass

QUICK_REFERENCE = """
Common Galil Commands
─────────────────────────────────────────────────────────────────────
  MG expression    Print/query a value         e.g.  MG _TPA
  TP               Tell Position (encoder)      e.g.  TPA  TPB
  TD               Tell Dual Position (stepper) e.g.  TDA
  SP x=n           Set speed                    e.g.  SPA=400
  AC x=n           Set acceleration             e.g.  ACA=10000
  DC x=n           Set deceleration             e.g.  DCA=10000
  MT x=n           Set motor type (2=stepper)   e.g.  MTA=2
  SH x             Servo Here / enable axis      e.g.  SHA
  MO x             Motor Off / disable axis      e.g.  MOA
  PA x=n           Position Absolute            e.g.  PAA=1000
  PR x=n           Position Relative            e.g.  PRA=500
  JG x=n           Jog at speed                 e.g.  JGA=200
  BG x             Begin motion                 e.g.  BGA
  ST x             Stop axis                    e.g.  STA
  AB               Abort motion (all axes)
  HM x             Home routine                 e.g.  HMA
  DP x=n           Define Position              e.g.  DPA=0
  DE x=n           Define Encoder               e.g.  DEA=0
  TC1              Tell Error Code (with text)
  RS               Reset controller
  WH               Who am I (firmware/model info)
─────────────────────────────────────────────────────────────────────
"""


def connect(address: str) -> gclib.py:
    g = gclib.py()
    print(f"Connecting to DMC 4020 at {address} ...")
    g.GOpen(address)
    info = g.GInfo()
    print(f"Connected: {info.strip()}")
    return g


def send_command(g: gclib.py, cmd: str) -> None:
    try:
        response = g.GCommand(cmd)
        if response and response.strip():
            print(f"  {response.strip()}")
    except gclib.GclibError as exc:
        print(f"  ERROR: {exc}")
        # Fetch the controller's error description automatically.
        try:
            tc = g.GCommand("TC1")
            if tc and tc.strip() not in ("", "0"):
                print(f"  Controller error (TC1): {tc.strip()}")
        except Exception:
            pass


def main() -> None:
    # Resolve IP address: CLI arg takes priority, then config.py.
    if len(sys.argv) > 1:
        address = sys.argv[1]
    else:
        try:
            from config import CONTROLLER_ADDRESS  # type: ignore
            address = CONTROLLER_ADDRESS
        except ImportError:
            print("No IP address provided and config.py not found.")
            print("Usage: python galil_terminal.py <IP_ADDRESS>")
            sys.exit(1)

    try:
        g = connect(address)
    except gclib.GclibError as exc:
        print(f"Connection failed: {exc}")
        sys.exit(1)

    print("Type a Galil command and press Enter. 'help' for quick reference, 'quit' to exit.\n")

    try:
        while True:
            try:
                raw = input("DMC> ")
            except (EOFError, KeyboardInterrupt):
                print()
                break

            cmd = raw.strip()
            if not cmd:
                continue

            lower = cmd.lower()
            if lower in ("quit", "exit"):
                break
            elif lower == "help":
                print(QUICK_REFERENCE)
                continue
            elif lower == "tc":
                cmd = "TC1"

            send_command(g, cmd)

    finally:
        print("\nClosing connection ...")
        try:
            g.GClose()
        except Exception:
            pass
        print("Disconnected.")


if __name__ == "__main__":
    main()
