"""
Can the Vulcan be put together, does it stay together, and does it stand on its wheels?
Run after every geometry build (about 30 s):

  .venv/bin/python vulcan/tools/check_assembly.py BUILD_DIR        (the folder vulcan.py wrote)

goes on:   each part, moved back along its path in steps, never overlaps what it is fitted to
stays on:  a part that should be caught does hit something when it is pulled straight off
balance:   the centre of gravity on the wheels, for 1.1 mm shells and 15 % infill, the
           nose nearly solid (colour.py OBJECT_SETTINGS) and the ballast in its pockets. An estimate.
Exit code 1 if anything fails.
"""
import glob
import math
import os
import sys

import manifold3d as mf
import numpy as np
import trimesh

D = sys.argv[1].rstrip("/") + "/assembled/"
K3 = 0.75 ** 3
BALLAST_G, BALLAST_X = 20.0, 86.0         # steel balls in the nose section's pockets
WHEELS_AFT = 252.7                        # the rear main axle: the model tips back about it
NOSE_WHEEL = 123.2
NOSE_LOAD = (0.05, 0.20)                  # share of the weight on the nose wheel, as real aircraft carry it
bad = 0


def L(*names):
    out = mf.Manifold()
    for n in names:
        t = trimesh.load(D + n + ".stl")
        me = mf.Mesh(t.vertices.astype("float32"), t.faces.astype("uint32"))
        me.merge()
        out = out + mf.Manifold(me)
    return out


def overlap(mov, fixed, d, s):
    return (mov.translate([s * c for c in d]) ^ fixed).volume()


def goes_on(name, mov, fixed, d, steps=(0, .5, 1, 2, 3, 5, 8, 12, 16, 20, 26), allow=0.6):
    global bad
    v = [overlap(mov, fixed, d, s) for s in steps]
    ok = max(v) <= allow
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} goes on   {name:44s} worst overlap {max(v):6.1f} mm3 (limit {allow:g})", flush=True)


def stays_on(name, mov, fixed, d, s=2.0, least=2.0):
    global bad
    v = overlap(mov, fixed, d, s)
    ok = v >= least
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} stays on  {name:44s} pulled {s:g} mm: catches {v:6.1f} mm3 (at least {least:g})", flush=True)


cu, cl = L("centre_upper"), L("centre_lower")
centre = cu + cl
nose, tail, radome = L("front"), L("tail"), L("radome")
fin = L("fin_stbd", "fin_port")
UP, FWD, AFT, DOWN = (0, 0, 1), (-1, 0, 0), (1, 0, 0), (0, 0, -1)
for s, sg in (("stbd", 1), ("port", -1)):
    wing = L(f"wing_{s}_upper", f"wing_{s}_lower")
    t = math.radians(3.7)
    goes_on(f"closed {s} wing, laid into the lower shell", wing, cl, UP)
    goes_on(f"centre upper shell, down over the {s} wing", cu, wing, UP)
    stays_on(f"{s} wing, pulled outboard", wing, centre, (0, sg * math.cos(t), -math.sin(t)))
    leg = L(f"main_gear_{s}_a", f"main_gear_{s}_b")
    goes_on(f"{s} main leg, up into the wing", leg, wing, DOWN)
    goes_on(f"{s} main leg, through its door frame", leg, L(f"doors_open_main_{s}"), DOWN, (0, 2, 5, 10, 15, 20, 25, 30, 35, 40, 46))
    goes_on(f"centre upper shell, over the {s} engine faces", cu, L(f"engine_face_{s}_inner", f"engine_face_{s}_outer"), UP, allow=1.0)
leg = L("nose_gear_a", "nose_gear_b")
goes_on("nose leg, up into the centre", leg, centre, DOWN)
goes_on("nose leg, through its door frame", leg, L("doors_open_nose"), DOWN, (0, 2, 5, 10, 15, 20, 25, 30, 35, 40, 46))
goes_on("bay roof, down into the lower shell", L("bomb_bay_roof"), cl, UP)
# the clips' barbs flex inwards on the way: only they may overlap (their whole volume is under 60 mm3)
goes_on("nose section on its clip", nose, centre, FWD, (0,), 0.3)
goes_on("nose section, barbs flexing", nose, centre, FWD, allow=70)
stays_on("nose section, pulled forward", nose, centre, FWD)
goes_on("tail cone on its clip", tail, centre, AFT, (0,), 0.3)
goes_on("tail cone, barbs flexing", tail, centre, AFT, allow=70)
stays_on("tail cone, pulled aft", tail, centre, AFT)
goes_on("radome on its crush ribs", radome, nose, FWD, allow=14)
stays_on("radome, gripped by its ribs", radome, nose, FWD, 1.0, 1.0)
goes_on("fin, down into its slot", fin, cu + tail, UP)

M, P = BALLAST_G, BALLAST_G * BALLAST_X
for f in sorted(glob.glob(D + "*.stl")):
    n = os.path.basename(f)[:-4]
    if n.startswith(("key_", "stand", "door_", "blue")) and n != "door_bomb":
        continue
    t = trimesh.load(f)
    t.merge_vertices()
    wall, infill = (1.6, 0.95) if n in ("front", "radome") else (1.6, 0.15)
    shell = min(t.volume, t.area * wall * 0.9)
    inner = t.volume - shell
    cs = float((t.triangles_center[:, 0] * t.area_faces).sum() / t.area)
    ci = (t.volume * t.center_mass[0] - shell * cs) / inner if inner > 1 else cs
    g = K3 * 1.24e-3
    M += g * (shell + infill * inner)
    P += g * (shell * cs + infill * inner * ci)
cg = P / M
share = (WHEELS_AFT - cg) / (WHEELS_AFT - NOSE_WHEEL)
ok = NOSE_LOAD[0] <= share <= NOSE_LOAD[1]
bad += not ok
print(f"{'ok  ' if ok else 'FAIL'} balance   centre of gravity x {cg:.1f}, {0.75 * (WHEELS_AFT - cg):.0f} mm ahead of the rear wheels as printed; "
      f"{100 * share:.0f} % of about {M:.0f} g on the nose wheel (want {100 * NOSE_LOAD[0]:.0f} to {100 * NOSE_LOAD[1]:.0f} %), with {BALLAST_G:g} g of ballast")
print("all good" if not bad else f"{bad} FAILED")
sys.exit(bool(bad))
