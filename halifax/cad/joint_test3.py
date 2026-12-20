"""
Joint test 3 (2026-11-29): the fixes after joint test 2, cut from the built kit parts (as each part
stands on the plate) so every slot, rail and boss prints as in the kit.

Run after the colour build:  python joint_test3.py KIT_OUT_DIR [project_settings_template.json]

Plate 1 (the kit's wing-plate settings):
  wing_inner_stbd bottom 34 mm      the rail slot under the wing, now with 45 deg sides
  fuselage_rear bottom 24 mm        the dorsal turret's roof hole and its new snap boss
  fuselage_tail top 22 mm           the tail turret's new snap boss
Plate 2 (the kit's own settings for each):
  nacelle1_stbd_inboard / _outboard (whole: the six-sided rail), turret_dorsal, turret_tail,
  the four gun pieces (one stacked pair each)
Everything in black. Writes KIT_OUT_DIR/halifax_joint_test3.3mf.

What to check: the nacelle halves close round the rail and slide onto the wing slice to the leading
edge (and the slot's upper side prints clean); each turret snaps on with a firm push, turns freely
and does not lift off; each pair of gun pieces sits in its turret's slot.
"""
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh

import colour as C
import kitlib as K

SLICES = [  # (test name, kit part, from top?, thickness)
    ("t_wing_nacelle", "wing_inner_stbd", False, 34.0),
    ("t_dorsal_boss", "fuselage_rear", False, 24.0),
    ("t_tail_boss", "fuselage_tail", True, 22.0),
]
WHOLE = [  # (test name, kit part)
    ("nacelle1_stbd_inboard", "nacelle1_stbd_inboard"),
    ("nacelle1_stbd_outboard", "nacelle1_stbd_outboard"),
    ("turret_dorsal", "turret_dorsal"),
    ("turret_tail", "turret_tail"),
    ("guns_dorsal_stbd", "guns_dorsal_stbd"),
    ("guns_dorsal_port", "guns_dorsal_port"),
    ("guns_tail_stbd", "guns_tail_stbd"),
    ("guns_tail_port", "guns_tail_port"),
]


def load(path):
    t = trimesh.load(path)
    return mf.Manifold(mf.Mesh(t.vertices.astype(np.float32), t.faces.astype(np.uint32)))


def make(out, template, slices, whole, groups, filename, title):
    """Cut `slices` and take `whole` parts from out/stl; groups: [(plate name, [test names])]."""
    stl = out / "stl"
    pieces = {}
    for name, part, top, t, *xcut in slices:   # xcut: optional (from, to) across the plate's x
        P = load(stl / f"{part}.stl")
        x0, y0, z0, x1, y1, z1 = P.bounding_box()
        a, b = (z1 - t, z1) if top else (z0, z0 + t)
        xa, xb = (x0 + xcut[0][0], x0 + xcut[0][1]) if xcut else (x0 - 1, x1 + 1)
        S, dropped = K.largest_piece(P ^ K.box(xa, xb, y0 - 1, y1 + 1, a, b))
        if dropped:
            print(f"  {name}: dropped loose bits {[round(v, 2) for v in dropped]}")
        pieces[name] = (S, part)
    for name, part in whole:
        pieces[name] = (load(stl / f"{part}.stl"), part)
    objects, names = [], []
    for pi, (gname, group) in enumerate(groups):
        items = []
        for n in group:
            S = pieces[n][0]
            x0, y0, z0, *_ = S.bounding_box()
            S = S.translate([-x0, -y0, -z0])
            pieces[n] = (S, pieces[n][1])
            bb = S.bounding_box()
            items.append((n, (bb[3], bb[4])))
        packed = K.pack(sorted(items, key=lambda it: -it[1][0] * it[1][1]), C.BED, 12.0)
        assert len(packed) == 1, gname
        names.append(gname)
        for n, x, y, rot in packed[0]:
            S, kit = pieces[n]
            if rot:
                w = S.bounding_box()[4]
                S = S.rotate([0, 0, 90]).translate([w, 0, 0])
            st = C.object_settings(kit)
            if n.startswith("t_"):                  # a short slice needs no tall brim
                st = {k: v for k, v in st.items() if k not in ("brim_type", "brim_width")}
            objects.append({"name": n, "placement": (pi, x + C.BED_X0, y + C.BED_Y0), "settings": st,
                            "volumes": [(C.BLACK, *K.mesh_of(S))]})
            print(f"plate {pi + 1}: {n:24} from {kit:24} {st}")
    path = out / filename
    K.write_3mf(path, objects, names, template, C.FILAMENTS, title, C.PRINT_OVERRIDES)
    print("wrote", path)


def main():
    out = Path(sys.argv[1])
    template = sys.argv[2] if len(sys.argv) > 2 else str(Path(__file__).with_name("project_settings_template.json"))
    groups = [("Joint slices", [n for n, *_ in SLICES]), ("Nacelle, turrets and guns", [n for n, _ in WHOLE])]
    make(out, template, SLICES, WHOLE, groups, "halifax_joint_test3.3mf", "Halifax joint test 3")


if __name__ == "__main__":
    main()
