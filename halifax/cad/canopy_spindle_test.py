"""
Canopy seat and turret spindle test (2026-12-20), before the next full print.

- The turrets now snap over loose spindles (SPINDLE) pressed into D-shaped holes in their floors:
  the bosses printed sideways on the fuselage had a lip in mid-air.
- The canopy seat on the nose: the glazing bosses' aft ends are cut back at 45 deg, the step under
  the side-window piece has a 45 deg wedge inside the skin, and the glazing's recesses have crush ribs.

Run after `python halifax.py GEO fuselage_nose fuselage_rear fuselage_tail canopy turret_spindle`
(it writes GEO/print/*.stl):  python canopy_spindle_test.py GEO [project_settings_template.json]

One plate (each part keeps its kit layer height: 0.24 for the fuselage slices, 0.12 for the rest):
the nose's canopy seat (roof only, from its rear joint face up past the windscreen), fuselage_rear
bottom 24 mm (dorsal seat and spindle hole), fuselage_tail top 22 mm (tail floor and spindle hole),
canopy, canopy_side, canopy_rear and three spindles.
All black. Writes GEO/halifax_canopy_spindle_test.3mf. The turrets are unchanged: use the ones from
the turret test.

What to check: the canopy seat's step and bosses print clean; each glazing piece presses on and
stays put upside down; each spindle presses into its hole and stays when the turret is pulled; the
turrets snap on and turn.
"""
import shutil
import sys
from pathlib import Path

from joint_test3 import make

NOSE_ROOF = (27.0, 60.0)    # across the plate's x: the nose stands on its rear face, roof to +x
SLICES = [  # (test name, kit part, from top?, thickness[, (x from, x to)])
    ("t_canopy_seat", "fuselage_nose", False, 58.0, NOSE_ROOF),
    ("t_dorsal_seat", "fuselage_rear", False, 24.0),
    ("t_tail_floor", "fuselage_tail", True, 22.0),
]
WHOLE = [("canopy", "canopy"), ("canopy_side", "canopy_side"), ("canopy_rear", "canopy_rear")] + \
        [(f"turret_spindle_{i}", f"turret_spindle_{i}") for i in (1, 2, 3)]

if __name__ == "__main__":
    out = Path(sys.argv[1])
    template = sys.argv[2] if len(sys.argv) > 2 else str(Path(__file__).with_name("project_settings_template.json"))
    if not (out / "stl").exists():
        shutil.copytree(out / "print", out / "stl")
    make(out, template, SLICES, WHOLE,
         [("Canopy seat, turret floors, glazing and spindles", [n for n, *_ in SLICES] + [n for n, _ in WHOLE])],
         "halifax_canopy_spindle_test.3mf", "Halifax canopy and spindle test")
