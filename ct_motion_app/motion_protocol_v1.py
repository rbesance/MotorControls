
"""
This is a more modular version of the original test_protocol_motion.py
"""

import sys
import time
import threading
import csv

from datetime import datetime
from galil_controller import GalilController
from config import CONTROLLER_ADDRESS


# --- Scan parameters ---
SCAN_LENGTH_MM  = 100.0   # how far Z travels
SCAN_DEGREES    = 360.0  # how far the table rotates

# --- Parameters from Accuray_software_backup.dmc ---
COUNTS_PER_DEG  = 5000    # axis A: counts per degree
COUNTS_PER_MM   = 3937    # axis B: counts per mm

MOTOR_TYPE_A    = -2.5      # MT for axis A (stepper, reversed polarity)
MOTOR_TYPE_B    = -2    # MT for axis B (stepper)

ACDC_TBL        = 1000    # table accel/decel in deg/sec²  → counts: *5000
ACDC_Z          = 15000   # Z accel/decel in mm/sec²       → counts: *3937

SPEED_FACTOR    = 6       #this will multiplicatively scale the speed (counts/sec)
AXIS_A_SPEED = COUNTS_PER_DEG * SPEED_FACTOR     #(counts/sec)
AXIS_B_SPEED = COUNTS_PER_MM * (SCAN_LENGTH_MM / SCAN_DEGREES) * SPEED_FACTOR  #(counts/sec)

target_b = int(SCAN_LENGTH_MM  * COUNTS_PER_MM)
target_a = int(SCAN_DEGREES    * COUNTS_PER_DEG)

steps_between_frames = 0.5 * (COUNTS_PER_DEG)  # how many steps between frames (0.5 deg)

#define the trigger program for the DMC
program = """
#TRIG
AP N
SB 1
trig_t= TIME
trig_ang = _TPA
trig_z = _TPB
frame_ct = frame_ct + 1
N = N + step
JP #TRIG
EN
"""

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

AXES = [Axis("A", MOTOR_TYPE_A, COUNTS_PER_DEG, ACDC_TBL, AXIS_A_SPEED, target_a), 
        Axis("B", MOTOR_TYPE_B, COUNTS_PER_MM, ACDC_Z, AXIS_B_SPEED, target_b)]

def _collect_metadata(controller: GalilController, metadata: list, stop_event: threading.Event):
    last_frame = -1
    while not stop_event.is_set():
        try:
            frame_ct = int(float(controller.command("MG frame_ct")))
            print(f"Frame count: {frame_ct}")
            if frame_ct > last_frame:
                raw = controller.command("MG trig_ang, trig_z, trig_t")
                angle, z, t = [float(x) for x in raw.strip().split()]
                entry = {
                    "frame":     frame_ct,
                    "angle_deg": angle / COUNTS_PER_DEG,
                    "z_mm":      z / COUNTS_PER_MM,
                    "time_ms":   t,
                }
                metadata.append(entry)
                print(f"Frame {frame_ct:4d}  {entry['angle_deg']:7.2f}°  {entry['z_mm']:6.3f}mm  {t:.1f}ms")
                last_frame = frame_ct
        except Exception as e:
            print(f"Metadata poll error: {e}")
        time.sleep(0.01)  # 20ms poll — adjust to taste

def configure_controller(controller: GalilController, axes: list) -> None:
    controller.command(f"CN 1,1")
    controller.command('XQ #TRIG')
    for ax in axes:
        controller.command(f"MT{ax.name}={ax.motor_type}")
        

def run_helical_scan(controller: GalilController, axes: list) -> threading.Thread:
    for ax in axes:
        controller.command(f"AC{ax.name}={ax.accel}")
        controller.command(f"DC{ax.name}={ax.accel}")
        controller.command(f"SP{ax.name}={ax.speed}")
        controller.command(f"PR{ax.name}={ax.target}")
        controller.command(f"SH{ax.name}")
    controller.command("BGAB")  # start both axes simultaneously
    thread = threading.Thread(
        target=_poll_motion_status, 
        args=(controller, on_complete),
        daemon=True
    )
    thread.start()
    return thread

def _poll_motion_status(controller: GalilController, on_complete):
    filename = f"log_motion_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "theta_deg", "z_mm"])  # header
        
        while float(controller.command("MG _BGA")) or float(controller.command("MG _BGB")):
            theta_counts = float(controller.command("MG _TPA"))
            z_counts = float(controller.command("MG _TPB"))
            
            theta_deg = theta_counts / float(COUNTS_PER_DEG)
            z_mm = z_counts / float(COUNTS_PER_MM)
            
            timestamp = time.time()
            
            writer.writerow([(timestamp-start_time), f"{theta_deg:.4f}", f"{z_mm:.4f}"])
            f.flush()  # write to disk immediately, not just the buffer
            
            print(f"Motion status: theta={theta_deg:.2f}°, z={z_mm:.3f}mm")
            time.sleep(0.01)
    
    on_complete()

def on_complete():
    print("Helical scan complete.")
    

# beginning of main code block
controller = GalilController(CONTROLLER_ADDRESS) #initialize controller object
controller.connect()

metadata = []
stop_event = threading.Event()

# host_time_ns = time.perf_counter_ns()
# controller_time_ns = int(controller.command("MG TIME")) * 1_000

controller.command(f"N=0")
controller.command(f"step={int(steps_between_frames)}")
controller.command(f"frame_ct=0")
controller.command("trig_ang=0")
controller.command("trig_z=0")
controller.command("trig_t=0")
controller.program_download(program) #load trigger program onto controller

start_time = time.time()

configure_controller(controller, AXES) #configure controller according to axes
thread = run_helical_scan(controller, AXES) #run scan and start polling for motion status
meta_thread = threading.Thread(
    target=_collect_metadata,
    args=(controller, metadata, stop_event),
    daemon=True
    )
meta_thread.start()    
thread.join() #wait for scan to complete

stop_event.set()        # signal metadata thread to stop
meta_thread.join()

# idx = controller.command("MG frame_ct") % 256
# result = controller.command(f'MG trig_ang, trig_z, trig_t')
# angle_count, z_count, trig_time = [float(x) for x in result.strip().split()]
# print(f"Final frame: angle={angle_count}, z={z_count}, time={trig_time}")


#SUPER BAD WAY TO POLL: EVENTUALLY, USE AN ARRAY BUFFER TO STORE VALUES
for m in metadata:
    print(f"Frame {m['frame']:4d}  {m['angle_deg']:7.2f}°  {m['z_mm']:6.3f}mm  {m['time_ms']:.1f}ms")

with open("scan_results.csv", "w", newline="", encoding="utf-8") as csvfile:
    writer = csv.DictWriter(csvfile, fieldnames=["frame", "angle_deg", "z_mm", "time_ms"])
    writer.writeheader()
    writer.writerows(metadata)