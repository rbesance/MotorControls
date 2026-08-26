import sys
import time
import threading
import csv

from datetime import datetime
from galil_controller import GalilController
from config import CONTROLLER_ADDRESS

#testing programming function for controller

# program = """
# #READPOS
# pos = MG _TPA
# step = -2000
# next_pos = pos + step
# AP next_pos
# SB 4
# WT 500
# CB 4
# JP #READPOS
# EN
# """

program = """
#READPOS
SB 4
WT 50
CB 4
WT 50
JP #READPOS
EN
"""

angular_dist = 90.0

controller = GalilController(CONTROLLER_ADDRESS)
controller.connect()
controller.command(f"CN 1,1")
controller.program_download(program)
controller.command(f"MTA=-2")
controller.command(f"ACA=1000")
controller.command(f"DCA=1000")
controller.command(f"SPA=(5000*6)")
controller.command(f"PRA=(5000*{angular_dist})")
controller.command(f"SHA")
controller.command(f"BGA")
controller.command('XQ #READPOS')
controller.command('MG _TPA')
