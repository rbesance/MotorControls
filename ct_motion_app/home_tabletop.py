"""""
This program quickly homes the tabletop system
"""""
import time

from galil_controller import GalilController
from config import CONTROLLER_ADDRESS

# --- Parameters from Accuray_software_backup.dmc ---
COUNTS_PER_DEG  = 5000    # axis A: counts per degree
COUNTS_PER_MM   = 3937    # axis B: counts per mm

MOTOR_TYPE_A    = -2      # MT for axis A (stepper, reversed polarity)
MOTOR_TYPE_B    = -2.5    # MT for axis B (stepper)

ACDC_TBL        = 1000    # table accel/decel in deg/sec²  → counts: *5000
ACDC_Z          = 15000   # Z accel/decel in mm/sec²       → counts: *3937

SPEED_FACTOR    = 12       #this will multiplicatively scale the speed (counts/sec)
AXIS_A_SPEED = COUNTS_PER_DEG * SPEED_FACTOR     #(counts/sec)
AXIS_B_SPEED = COUNTS_PER_MM * SPEED_FACTOR  #(counts/sec)


axes = [
    {"name": "A", 
     "motor_type": MOTOR_TYPE_A,
     "counts_per_unit": COUNTS_PER_DEG, 
     "accel": ACDC_TBL, 
     "speed": AXIS_A_SPEED
     },
    {"name": "B", 
     "motor_type": MOTOR_TYPE_B,
     "counts_per_unit": COUNTS_PER_MM, 
     "accel": ACDC_Z, 
     "speed": AXIS_B_SPEED
     }
]

def home_tabletop(controller: GalilController) -> None:
    controller.connect()
    for ax in axes:
        accel = ax["accel"] * ax["counts_per_unit"]
        controller.command(f"SH{ax['name']}")
        controller.command(f"MT{ax['name']}={ax['motor_type']}")
        controller.command(f"AC{ax['name']}={ax['accel']}")
        controller.command(f"DC{ax['name']}={ax['accel']}")
        controller.command(f"SP{ax['name']}={ax['speed']}")
        controller.command(f"HV 10000, 5000")
    controller.command("HMAB")
    controller.command("BGAB")
    
    time.sleep(0.5) #prevent race condition
    while float(controller.command("MG _BGA")) or float(controller.command("MG _BGB")):
        time.sleep(0.01)
    print("Tabletop homed.")
    
    controller.command("MO")
    controller.command("DE 0,0")
    controller.command("DP 0,0")
    controller.command("SHAB")
    
home_tabletop(GalilController(CONTROLLER_ADDRESS))