
"""""
test_protocol_motion.py

This file drives the Z and Theta axes at a fixed rate, allowing us to experiment with various 
drive speeds. These rates must be in interpretsable human units.

Motor configuration (from .dmc):
    Axis A (rotation table): MT=-2  (stepper, reversed), 5000 counts/degree
    Axis B (Z stage):        MT=-2.5 (stepper),          3937 counts/mm
    Limit switches:          CN 1,1  (active-high)

"""
import sys
import time

from galil_controller import GalilController
from config import CONTROLLER_ADDRESS

# --- Scan parameters ---
SCAN_LENGTH_MM  = 100.0   # how far Z travels
SCAN_DEGREES    = 360.0  # how far the table rotates

# --- Parameters from Accuray_software_backup.dmc ---
COUNTS_PER_DEG  = 5000    # axis A: counts per degree
COUNTS_PER_MM   = 3937    # axis B: counts per mm

MOTOR_TYPE_A    = -2      # MT for axis A (stepper, reversed polarity)
MOTOR_TYPE_B    = -2.5    # MT for axis B (stepper)

ACDC_TBL        = 1000    # table accel/decel in deg/sec²  → counts: *5000
ACDC_Z          = 15000   # Z accel/decel in mm/sec²       → counts: *3937

SPEED_FACTOR    = 6       #this will multiplicatively scale the speed (counts/sec)
AXIS_A_SPEED = COUNTS_PER_DEG * SPEED_FACTOR     #(counts/sec)
AXIS_B_SPEED = COUNTS_PER_MM * (SCAN_LENGTH_MM / SCAN_DEGREES) * SPEED_FACTOR  #(counts/sec)

target_b = int(SCAN_LENGTH_MM  * COUNTS_PER_MM)
target_a = int(SCAN_DEGREES    * COUNTS_PER_DEG)

# axes = [
#     {"name": "A", 
#      "motor_type": MOTOR_TYPE_A,
#      "counts_per_unit": COUNTS_PER_DEG, 
#      "accel": ACDC_TBL, 
#      "speed": AXIS_A_SPEED, 
#      "target": int(SCAN_DEGREES * COUNTS_PER_DEG)
#      },
#     {"name": "B", 
#      "motor_type": MOTOR_TYPE_B,
#      "counts_per_unit": COUNTS_PER_MM, 
#      "accel": ACDC_Z, 
#      "speed": AXIS_B_SPEED, 
#      "target": int(SCAN_LENGTH_MM * COUNTS_PER_MM)
#      }
# ]


controller = GalilController(CONTROLLER_ADDRESS)
controller.connect()

"""Apply motor type and limit switch polarity from the .dmc file."""
controller.command(f"MTA={MOTOR_TYPE_A}")
controller.command(f"MTB={MOTOR_TYPE_B}")
controller.command(f"CN 1,1")           # limit switches active-high (from .dmc)

axis = "A"
accel = int(ACDC_TBL * COUNTS_PER_DEG)    
controller.command(f"AC{axis}={accel}")
controller.command(f"DC{axis}={accel}")
controller.command(f"SP{axis}={AXIS_A_SPEED}")         # set axis speed
controller.command(f"PR{axis}={int(SCAN_DEGREES * COUNTS_PER_DEG)}")
controller.command(f"SH{axis}")

axis = "B"
accel = int(ACDC_Z * COUNTS_PER_MM)
controller.command(f"AC{axis}={accel}")
controller.command(f"DC{axis}={accel}")
controller.command(f"SP{axis}={AXIS_B_SPEED}")         # set axis speed
controller.command(f"PR{axis}={-int(SCAN_LENGTH_MM * COUNTS_PER_MM)}")
controller.command(f"SH{axis}")

controller.command("BGAB")

while float(controller.command("MG _BGA")) or float(controller.command("MG _BGB")):
    time.sleep(0.01)

print("Helical scan complete.")
