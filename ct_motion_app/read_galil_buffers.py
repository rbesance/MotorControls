"""
read_galil_buffers.py

Run this script after a scan is complete to upload the six trigger/position/time
arrays from the Galil controller and save them to a timestamped CSV file.

Expected arrays on the controller (set by #INITTRG / #TRIGANG):
    Group 1: trigLOG1, timeLOG1, zPOS1   (3500 entries, samples 1–3500)
    Group 2: trigLOG2, timeLOG2, zPOS2   (3500 entries, samples 3501–7000)

Column units:
    trigLOG_deg  — table angle in degrees  (_TPA / 2000)
    zPOS_mm      — Z position in mm        (_TPB / 1575)
    timeLOG      — raw Galil TIME counter
"""

import csv
import sys
from datetime import datetime
from pathlib import Path

import gclib

from config import CONTROLLER_ADDRESS

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

ARRAY_SIZE   = 3500          # entries per group
OUTPUT_DIR   = Path("./Logging_Outputs")     # folder where the CSV will be saved


# ---------------------------------------------------------------------------
# Core function
# ---------------------------------------------------------------------------

def read_buffers_to_csv(g: gclib.py, output_path: Path) -> None:
    """Upload all six arrays from the controller and write them to *output_path*."""

    def upload(name: str) -> list:
        print(f"  Uploading {name} ...", end=" ", flush=True)
        data = g.GArrayUpload(name, 0, ARRAY_SIZE - 1)
        print(f"{len(data)} values")
        return data

    print("--- Group 1 ---")
    trig1 = upload("trigLOG1")
    time1 = upload("timeLOG1")
    zpos1 = upload("zPOS1")

    print("--- Group 2 ---")
    trig2 = upload("trigLOG2")
    time2 = upload("timeLOG2")
    zpos2 = upload("zPOS2")

    print(f"\nWriting CSV → {output_path}")
    with open(output_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["sample_count", "group", "trigLOG_deg", "zPOS_mm", "timeLOG"])

        for i in range(ARRAY_SIZE):
            writer.writerow([i + 1,              1, trig1[i], zpos1[i], time1[i]*61/1000000])

        for i in range(ARRAY_SIZE):
            writer.writerow([i + ARRAY_SIZE + 1, 2, trig2[i], zpos2[i], time2[i]*61/1000000])

    print(f"Done — {ARRAY_SIZE * 2} rows written.\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    # Guard: make sure both groups finished filling before reading
    print(f"Connecting to Galil at {CONTROLLER_ADDRESS} ...")
    g = gclib.py()
    try:
        g.GOpen(CONTROLLER_ADDRESS)
        print("Connected.\n")

        a1 = float(g.GCommand("MG a1Stat"))
        a2 = float(g.GCommand("MG a2Stat"))
        print(f"a1Stat = {a1:.0f},  a2Stat = {a2:.0f}")

        if a1 < 2 or a2 < 2:
            print(
                "\nWarning: data collection does not appear to be complete "
                f"(a1Stat={a1:.0f}, a2Stat={a2:.0f}).\n"
                "The arrays may be partially filled. Continue anyway? [y/N] ",
                end="",
            )
            if input().strip().lower() != "y":
                print("Aborted.")
                sys.exit(0)

        timestamp   = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = OUTPUT_DIR / f"scan_result_{timestamp}.csv"

        read_buffers_to_csv(g, output_path)

    except gclib.GclibError as e:
        print(f"\nGalil error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        g.GClose()
        print("Connection closed.")


if __name__ == "__main__":
    main()