"""
slow_drive_test.py

Drives a single axis slowly in one direction for ~10 seconds, then stops.
Setup parameters are taken from the Accuray_software_backup.dmc file.

Motor configuration (from .dmc):
    Axis A (rotation table): MT=-2  (stepper, reversed), 5000 counts/degree
    Axis B (Z stage):        MT=-2.5 (stepper),          3937 counts/mm
    Limit switches:          CN 1,1  (active-high)

Usage:
    python slow_drive_test.py          # drives Z axis (B) by default
    python slow_drive_test.py A        # drives rotation axis (A)
    python slow_drive_test.py B -1     # drives Z in reverse (negative direction)
"""

import sys
import time

from galil_controller import GalilController
from config import CONTROLLER_ADDRESS

# --- Parameters from Accuray_software_backup.dmc ---
COUNTS_PER_DEG  = 5000    # axis A: counts per degree
COUNTS_PER_MM   = 3937    # axis B: counts per mm

MOTOR_TYPE_A    = -2      # MT for axis A (stepper, reversed polarity)
MOTOR_TYPE_B    = -2    # MT for axis B (stepper)

ACDC_TBL        = 1000    # table accel/decel in deg/sec²  → counts: *5000
ACDC_Z          = 15000   # Z accel/decel in mm/sec²       → counts: *3937

# --- Test parameters ---
AXIS            = sys.argv[1].upper() if len(sys.argv) > 1 else "B"
DIRECTION       = int(sys.argv[2]) if len(sys.argv) > 2 else 1   # 1 = forward, -1 = reverse
DURATION_SEC    = 10

# Slow test speed: 0.5 deg/sec for A, 1 mm/sec for B
SLOW_SPEED_A    = int(0.5 * COUNTS_PER_DEG)   # 2500 counts/sec
SLOW_SPEED_B    = int(1.0 * COUNTS_PER_MM)    # 3937 counts/sec


def configure_axis(controller: GalilController, axis: str) -> None:
    """Apply motor type, accel/decel, and limit switch polarity from the .dmc file."""
    if axis == "A":
        controller.command(f"MTA={MOTOR_TYPE_A}")
        accel = int(ACDC_TBL * COUNTS_PER_DEG)
        speed = SLOW_SPEED_A
    else:
        controller.command(f"MTB={MOTOR_TYPE_B}")
        accel = int(ACDC_Z * COUNTS_PER_MM)
        speed = SLOW_SPEED_B

    controller.command(f"CN 1,1")           # limit switches active-high (from .dmc)
    controller.command(f"AC{axis}={accel}")
    controller.command(f"DC{axis}={accel}")
    controller.command(f"SH{axis}")         # enable axis


def main() -> None:
    if AXIS not in {"A", "B"}:
        print(f"Invalid axis '{AXIS}'. Use A or B.")
        return

    axis_label = "Rotation (A)" if AXIS == "A" else "Z stage (B)"
    speed      = SLOW_SPEED_A if AXIS == "A" else SLOW_SPEED_B
    jog_speed  = speed * DIRECTION

    controller = GalilController(CONTROLLER_ADDRESS)
    controller.connect()
    print(f"Connected. Driving {axis_label} at "
          f"{'forward' if DIRECTION >= 0 else 'reverse'} jog for {DURATION_SEC}s.\n"
          f"Press a limit switch to stop immediately via the #LIMSWI subroutine.\n")

    try:
        configure_axis(controller, AXIS)

        # Jog at slow speed
        controller.command(f"JG{AXIS}={jog_speed}")
        controller.command(f"BG{AXIS}")

        # # Drive for DURATION_SEC, printing position every second
        # for i in range(DURATION_SEC):
        #     time.sleep(1)
        #     axis_obj = controller.axis(AXIS)
        #     pos_counts = axis_obj.get_step_position()
        #     if AXIS == "A":
        #         pos_human = f"{pos_counts / COUNTS_PER_DEG:.3f} deg"
        #     else:
        #         pos_human = f"{pos_counts / COUNTS_PER_MM:.3f} mm"
        #     print(f"  t={i+1:2d}s  position: {pos_counts} counts  ({pos_human})")

        # # Stop
        # controller.command(f"ST{AXIS}")
        # controller.g.GMotionComplete(AXIS)
        # print("\nStopped.")



        controller.command(f"BG{AXIS}")
        for i in range(DURATION_SEC):
            controller.command(f"JG{AXIS}={jog_speed}")
            time.sleep(1)
            controller.command(f"JG{AXIS}={jog_speed*-1}")
            time.sleep(1)

        # Stop
        controller.command(f"ST{AXIS}")
        controller.g.GMotionComplete(AXIS)
        print("\nStopped.")


        # Final position
        axis_obj = controller.axis(AXIS)
        pos_counts = axis_obj.get_step_position()
        if AXIS == "A":
            pos_human = f"{pos_counts / COUNTS_PER_DEG:.3f} deg"
        else:
            pos_human = f"{pos_counts / COUNTS_PER_MM:.3f} mm"
        print(f"Final position: {pos_counts} counts  ({pos_human})")

    except KeyboardInterrupt:
        print("\nInterrupted by user.")
        controller.command(f"ST{AXIS}")

    finally:
        controller.command(f"MO{AXIS}")     # disable axis
        controller.close()
        print("Disconnected.")


if __name__ == "__main__":
    main()
