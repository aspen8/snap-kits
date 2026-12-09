"""
Turret test (2026-12-09): after joint test 3 both turrets snapped on but would not turn, because of
their shapes (the dorsal's base followed the curved roof; the tail turret's square front corners hit
the fairing). Now the dorsal turret sits flat on a flat seat ring and the tail turret is round in
plan. Cut from the built kit parts, as each stands on the plate.

Run after the colour build:  python turret_test.py KIT_OUT_DIR [project_settings_template.json]

Plate 1 (the kit's wing-plate settings):
  fuselage_rear bottom 24 mm        the dorsal turret's seat ring, roof hole and snap boss
  fuselage_tail top 22 mm           the tail turret's floor, snap boss and the fairing in front
Plate 2 (the kit's own settings):   turret_dorsal, turret_tail
Everything in black. Writes KIT_OUT_DIR/halifax_turret_test.3mf.

What to check: each turret snaps on with a firm push, then turns all the way round by hand
without catching, and does not lift off. The guns from joint test 3 still fit their slots.
"""
import sys
from pathlib import Path

from joint_test3 import make

SLICES = [  # (test name, kit part, from top?, thickness)
    ("t_dorsal_seat", "fuselage_rear", False, 24.0),
    ("t_tail_floor", "fuselage_tail", True, 22.0),
]
WHOLE = [("turret_dorsal", "turret_dorsal"), ("turret_tail", "turret_tail")]

if __name__ == "__main__":
    out = Path(sys.argv[1])
    template = sys.argv[2] if len(sys.argv) > 2 else str(Path(__file__).with_name("project_settings_template.json"))
    make(out, template, SLICES, WHOLE,
         [("Turret seats", [n for n, *_ in SLICES]), ("Turrets", [n for n, _ in WHOLE])],
         "halifax_turret_test.3mf", "Halifax turret test")
