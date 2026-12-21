"""
Spindle and turret test (2026-12-21). In the canopy and spindle test the spindles just fell out of
their holes (0.1 a side on the flats, nothing gripped). Now they carry crush ribs on one flat, in
three trial heights, and the user could not get the turret-test turrets off their old seats.

Run after `python halifax.py GEO turret_dorsal turret_tail turret_spindle` (it writes
GEO/print/*.stl):  python spindle_test.py GEO [project_settings_template.json]

One plate, all black (each part with its kit settings): turret_dorsal, turret_tail and three
spindles. Use the fuselage slices from the canopy and spindle test. The spindles are told apart by
nicks in the top edge of the foot:
  1 nick   ribs 0.36 mm   about 0.16 mm crush
  2 nicks  ribs 0.48 mm   about 0.28 mm crush
  3 nicks  ribs 0.60 mm   about 0.40 mm crush

What to check: which spindle presses into its hole by hand (ribbed flat either way round) and
stays in when the fuselage is turned over and when the turret is pulled off; then the turrets snap
on and turn.
"""
import shutil
import sys
from pathlib import Path

from joint_test3 import make

WHOLE = [("turret_dorsal", "turret_dorsal"), ("turret_tail", "turret_tail")] + \
        [(f"turret_spindle_{i}", f"turret_spindle_{i}") for i in (1, 2, 3)]

if __name__ == "__main__":
    out = Path(sys.argv[1])
    template = sys.argv[2] if len(sys.argv) > 2 else str(Path(__file__).with_name("project_settings_template.json"))
    if not (out / "stl").exists():
        shutil.copytree(out / "print", out / "stl")
    make(out, template, [], WHOLE, [("Turrets and ribbed spindles", [n for n, _ in WHOLE])],
         "halifax_spindle_test.3mf", "Halifax spindle test")
