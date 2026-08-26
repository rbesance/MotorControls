#this file defines most of the major configuration params for a circular and helical scan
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