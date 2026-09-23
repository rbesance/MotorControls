#the aim of this script is to run a circular scan using a slate of customizable parameters;
#crucially, readout has to happen every 2 degrees, capturing both position and time

import sys
import time
import threading
import csv

from datetime import datetime
from galil_controller import GalilController
from config import CONTROLLER_ADDRESS

from params import SCAN_LENGTH_MM, SCAN_DEGREES, COUNTS_PER_DEG, COUNTS_PER_MM, MOTOR_TYPE_A 
from params import MOTOR_TYPE_B, ACDC_TBL, ACDC_Z, AXIS_A_SPEED, AXIS_B_SPEED

class Axis:
    def __init__(self, name, motor_type, counts_per_unit, accel, speed, target):
        self.name = name
        self.motor_type = motor_type
        self.counts_per_unit = counts_per_unit
        self.accel = accel*self.counts_per_unit
        self.speed = speed
        self.target = target
    
    def read_pos(self, controller: GalilController) -> float:
        axis_obj = controller.axis(self.name)
        return float(axis_obj.get_step_position()/self.counts_per_unit)

def configure_controller(controller: GalilController, axes: list) -> None:
    controller.command(f"CN 1,1")
    controller.command('XQ #TRIG')
    for ax in axes:
        controller.command(f"MT{ax.name}={ax.motor_type}")
        
def run_circular_scan(controller: GalilController, range: float) -> threading.Thread:

    controller.command(f"ACA={ACDC_TBL}")
    controller.command(f"DCA={ACDC_TBL}")
    controller.command(f"SPA={AXIS_A_SPEED}")
    controller.command(f"PRA={range*COUNTS_PER_DEG}")
    controller.command(f"SHA")
    controller.command("BGA")  #start tabletop
    controller.command("MCA")
        
        
#begin MAIN
RANGE = 360.0
AXES = [Axis("A", MOTOR_TYPE_A, COUNTS_PER_DEG, ACDC_TBL, AXIS_A_SPEED, RANGE), 
        Axis("B", MOTOR_TYPE_B, COUNTS_PER_MM, ACDC_Z, AXIS_B_SPEED, 0)]

program = """
#TRIG
AR (N + 10000)
SB 4
trig_t= TIME
trig_ang = _TPA
trig_z = _TPB
frame_ct = (frame_ct + 1)
N = N + 10000
WT 50
CB 4
JP #TRIG
EN
"""

steps_between_frames = 2.0 * (COUNTS_PER_DEG)  # how many steps between each frame

controller = GalilController(CONTROLLER_ADDRESS) #initialize controller object
controller.connect()


controller.command(f"step={int(steps_between_frames)}")
controller.command(f"N=0")
controller.command(f"frame_ct=0")
controller.command("trig_ang=0")
controller.command("trig_z=0")
controller.command("trig_t=0")
controller.program_download(program) #load trigger program onto controller

configure_controller(controller, AXES)

run_circular_scan(controller, SCAN_DEGREES)  #start the scan

controller.command(f"MG frame_ct")
