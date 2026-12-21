"""
Handley Page Halifax B Mk II Series IA, 1:60 scale (500 mm span) snap kit.

Run:  python halifax.py OUT_DIR
Writes every kit part as an STL in print orientation (OUT_DIR/print/) and in
assembled position (OUT_DIR/assembled/), plus a STEP assembly.

Axes (assembled): X = distance aft of the nose tip, Y = span (+ = starboard),
Z = up. All units mm at model scale.

Kit layout (no supports needed except where noted):
  fuselage    4 full-width sections printed on end (nose, front, rear, tail), keyed, camo painted
              on above the line
  nose        clear perspex nose (Series IA)
  canopy      cockpit glazing, drops into the roof
  turrets     dorsal (Type A) and tail (Type E) + separate gun packs
  wings       inner, mid and outer (tip) panel per side, flat underside, keyed joints
  nacelles    halves below the wing, sliding aft onto a dovetail rail (the top is part of the wing)
  props       4 x 3-blade, spin on a 1.75 mm filament axle
  tail        tailplane in two halves (keyed inside the fuselage slot), fins with dovetail rods
"""
import math
import os
import sys
from pathlib import Path

import cadquery as cq
import numpy as np

import kitlib as K
import manifold3d as mf  # noqa: E402

# ============================================================
# PARAMETERS
# ============================================================
SPAN = 500.0                 # mm, tip to tip
SCALE = 30120.0 / SPAN       # ~1:60.2

# --- Fit and printing
FIT = 0.15                   # mm, sliding clearance per side (X2D, PLA)
# Printed connector keys (flat, printed lying down). (length across the split,
# width, thickness) in mm; slots get KEY_FIT per side and END_GAP at each end.
KEY_FIT = 0.15               # mm, press fit per side (fit test on the X2D)
KEY_END_GAP = 0.3            # mm, slot is this much deeper than half a key
KEY_LR = (8.0, 10.0, 2.4)    # fuselage port/starboard halves (width along x)
KEY_FR = (12.0, 6.0, 2.4)    # front/rear fuselage joint (width along z)
KEY_NAC = (11.0, 6.0, 3.0)   # nacelle lock: upright (length z), straddles the halves (thickness y),
                             # top 4 mm in a pocket in the wing underside, 7 mm down into the nacelle
NACELLE_TAIL_FROM = (0.70, 0.62)   # where the lower tail fairing starts, fraction of nacelle length
NACELLE_TAIL_START = ((10.0, 8.0), (7.0, 7.0))   # its depth below the wing and half-width there
NACELLE_KEY_AT = (0.30, 0.06)   # chord fraction of the lock for each nacelle (deep wing and nacelle body)
KEY_NAC_OUTER = (8.0, 6.0, 3.0)  # the outer nacelles are shallower: 3.5 mm up into the wing, 4.5 mm down
NACELLE_KEY_UP = (4.0, 3.5)      # how far each lock goes up into the wing
NOSE_KEY_X = 10.5            # nose key (KEY_NAC) across the nacelle split, this far behind the nose, on
                             # the centreline: holds the halves at the front (test plate round 3)
NOSE_KEY_FIT = 0.1           # per side: a touch tighter than KEY_FIT (round 3 fit test)
# Nacelles after print 1 (2026-11-16): the clamshell halves could not go on at all (the wing runs
# through both), and a loose key between the halves never held them tight. Now the nacelle splits
# at the wing's flat underside: everything of it above the underside and behind the leading edge
# is printed with the wing; the rest (the nose ahead of the LE, and everything below the wing)
# slides aft onto the wing on a dovetail rail centred on the halves' split. The rail's undercuts
# hold the halves together; the nose stops on the wing's leading edge. A bow-tie key pushed into
# the nose's back face holds the nose halves; the wing traps it there once the nacelle is on.
NAC_RAIL = (8.0, 1.5, 3.0)   # width at the underside, undercut each side, height into the wing.
                             # Six-sided (joint test 2, 2026-11-29): the sides flare out at 45 deg to
                             # the widest point at mid-height, then close at 45 deg. The wing prints on
                             # end, so the old dovetail's upper flank was a 3 mm overhang 18 deg off flat
                             # and printed rough; at 45 deg both flanks hold themselves up
NAC_RAIL_LEN = (34.0, 15.0)  # inner, outer: from the leading edge aft (the outer nacelle narrows fast)
NAC_RAIL_FIT = 0.15          # per side, as the fin rods (tail test 3)
BOWTIE_FIT = 0.10            # per side, round a bow-tie key in its pocket
BOWTIE_NAC = (10.0, 3.0, 5.0, 3.0)   # nose key: length across the split, neck and end width, thickness
BOWTIE_NAC_Z = 6.0           # its centre above the wing underside, in the nose's back face
FIN_POCKET_FIT = FIT         # per side, round the tailplane tip in its pocket
# Fin to tailplane, from tail test 2 (2026-11-10): a tab and pocket were never enough. Each fin
# carries a dovetail rod on its inner face that slides 16 mm into a slot in its tailplane half.
# The rod's underside is part of the tailplane's flat underside (the slot is open there, so the
# rod can use the full thickness); it is wider at the top, so it can't drop out. A slit down its
# free end makes two springy prongs with a tooth on each side that clicks into a recess.
FIN_ROD_X = (312.0, 322.0)   # x at the rod's top (the wide face): where the tip is >= 3.3 mm thick
FIN_ROD = (2.3, 1.0, 16.0)   # height above the floor, undercut each side, length into the tailplane
FIN_ROD_FIT = 0.15           # per side (sides and top) in the tailplane slot. Tail test 3: 0.10 and 0.15
                             # both held once the teeth clicked; 0.15 squeezes in more easily
FIN_ROD_SLIT = (1.2, 10.0)   # width, length in from the rod's free end
FIN_ROD_TOOTH = (0.3, 2.5, 1.8)   # proud of each side, centre from the free end, length along the rod
# The tailplane is two halves (each prints on end, root down, like the wings) joined on the
# centreline inside the fuselage slot by one flexing key where the root is thickest.
TAIL_KEY = (20.0, 6.0, 1.8)  # (the flat key until print 1: held the halves in line, not together)
TAIL_KEY_X = 311.0           # key centre: the root is >= 3.9 mm thick over 308-314
TAIL_KEY_FIT = 0.10
# Print 1 (2026-11-16): the halves pulled apart at the middle. A bow-tie key pushed up into a pocket
# open on the underside, across the root joint: its wide ends can't pass the neck, so the halves
# can't separate; the fuselage slot's floor keeps it in.
BOWTIE_TAIL = (20.0, 4.0, 7.0, 2.2)   # length across the joint, neck and end width (x), thickness

AXLE_HOLE_TIGHT = 3.05       # mm, printed 2.5 mm pins grip here (fit-test clearance +0.55)
AXLE_HOLE_LOOSE = 3.35       # mm, ...and spin freely here (fit-test clearance +0.85)
WALL = 1.6                   # mm, nose spigot inset from the skin

# --- Fuselage stations: (x, half_width, z_top, z_bottom, squareness)
# squareness: 2 = ellipse, higher = flatter sides (Halifax is slab-sided)
FUSE_STATIONS = [            # measured from the Revell Srs IA side and plan views
    (0.0,   0.6, -20.0, -21.3, 2.0),   # perspex nose dome: rounded tip, parabolic in plan (Revell plan view)
    (0.3,   1.6, -18.3, -22.4, 2.0),
    (0.7,   2.5, -16.6, -23.2, 2.0),
    (1.2,   3.3, -15.1, -23.8, 2.1),
    (2.5,   4.6, -12.6, -25.9, 2.2),
    (4.9,   6.0,  -9.8, -28.0, 2.3),
    (8.6,   7.7,  -7.2, -30.7, 2.5),
    (12.3,  8.6,  -5.4, -32.8, 2.6),
    (18.4,  9.7,  -3.5, -34.9, 2.8),
    (25.7, 11.0,  -1.5, -36.0, 3.8),   # nose sections boxier towards the canopy: flat sides up to
                                       # a tight shoulder on the camo line (photos; it looked pinched)
    (32.9, 12.0,  -0.2, -36.5, 4.8),
    (42.1, 12.65,  1.5, -36.6, 5.8),
    (46.7, 12.83,  2.5, -36.6, 6.2),   # straight nose deck into the windscreen's angle
    (49.3, 12.92,  3.0, -36.6, 6.3),
    (51.3, 13.0,   3.5, -36.6, 6.3),   # windscreen base
    (54.3, 13.1,   6.7, -36.6, 5.2),
    (57.4, 13.2,   9.5, -36.6, 4.3),
    (60.4, 13.3,  10.5, -36.7, 3.8),
    (63.5, 13.3,  11.1, -36.7, 3.8),
    (67.0, 13.3,  11.4, -36.7, 3.8),   # roof line
    (160.0, 13.3, 11.4, -36.7, 3.8),
    (179.0, 13.1, 11.4, -35.4, 3.8),
    (199.0, 12.9, 11.4, -33.6, 3.7),
    (226.0, 12.4, 11.4, -31.0, 3.6),
    (248.0, 12.0, 11.4, -28.0, 3.5),
    (272.0, 11.5, 11.4, -24.2, 3.3),
    (297.0, 11.0, 11.3, -20.4, 3.1),
    (321.0, 10.4, 11.0, -17.5, 2.9),
    (344.0,  9.5, 10.2, -14.0, 2.6),
    (352.0,  9.0,  9.6, -13.0, 2.5),
]
FUSE_END_X = 352.0
WINDSCREEN_KINK_X = 51.3     # station where the windscreen meets the nose deck at an angle
NOSE_SPLIT_X = 12.8          # perspex nose dome ends at this frame (Revell)
NOSE_GLASS_TOP = 50.0        # mm, dome covers the full section
NOSE_SPIGOT_BOX = (4.0, 4.5, -26.0, -16.0)   # length, half-width, z0, z1 of the dome's plug
FUSE_SPLIT_X = 184.0         # front / rear fuselage joint: ahead of the dorsal turret's ring (187-203).
                             # It was 196, through the turret, which then couldn't turn (print 1). The
                             # wing root's last 8 mm now sits against the rear section
# Further joints (2026-11-08) so no section stands taller than ~105 mm on the wing plate: half the
# layers, so half the colour swaps. 102: behind the rear glazing, ahead of the D/F loop.
# 297.5: behind the serial (ends 295), ahead of the tailplane slot (301.5): every marking stays
# on fuselage_rear.
FUSE_CUTS = (102.0, FUSE_SPLIT_X, 297.5)
FUSE_SECTIONS = ("fuselage_nose", "fuselage_front", "fuselage_rear", "fuselage_tail")
FUSE_CUT_KEYS = ("key_fuselage_nose", "key_fuselage_joint", "key_fuselage_tail")
FUSE_KEY_LEN = (30.0, 30.0, 30.0)   # key length across each joint (half in each piece); was 18 and
                             # too short (print 1). Clear of the wing tongues (to x 160) and, at the
                             # tail, under the tailplane slot; the code-letter sockets are gone
FUSE_KEY_FIT = (0.10, KEY_FIT, 0.10)   # per side; joint tests 1-2: nose and tail wanted tighter than KEY_FIT
# Fuselage printed Lancaster-style: full-width black sections on end, with the camouflaged
# spine as separate single-colour pieces sitting on the demarcation line.
SPINE_LINE = [(0, -10.05), (60.7, 1.4), (290, 1.4),  # NP-G: level at the side-window bottom back from the front
              # side pane's corner (x 60.7), then straight to the nose (2.4 mm below the top at the glazing)
              (299, 4.0), (360, 4.0)]   # x, z: body/spine split (tail: the tailplane floor)
NOSE_KEEL = (13.5, 61.6, 5.0, 1.5)   # (to the rear end: the piece stands on it)
CANOPY_FLOOR = 0.2           # side-window piece's flat floor: below the camo line (user's sketch)
CANOPY_STEP = (61.6, 3.5)     # front glazing piece: back to here, on a level floor at this z; its bottom
                             # edge is where the surface crosses that level (seen from ahead: level),
                             # meeting the windscreen's angle on the centreline
CANOPY_FRONT_KEY = (54.5, 60.0, 2.5, 2.0)   # boss on the nose spine piece under the front glazing
SPINE_WAVE = (0.7, 7.5, 85.0, 290.0)    # scallop amplitude, period, from x, to x
# spine pieces (painted camo, printed on end). Cut where the colours start mixing and stood with
# that end down, so the mixed-colour layers of all the pieces stack low on the plate: 49 mm of
# mixed height against 66 mm before, so fewer purges, with 6 pieces (8 bought only 0.5 mm more).
# Cuts keep clear of the canopy, rear glazing, D/F socket, turret ring and fuselage joint (one
# piece spans it) and the tailplane slot.
SPINE_CUTS = [(13.0, 61.6, "camo"), (72.8, 114.0, "camo"), (114.0, 176.5, "camo"),
              (176.5, 243.5, "camo"), (243.5, 295.5, "camo"), (295.5, 360.0, "camo")]
SPINE_FRONT_DOWN = [False, True, True, False, True, True]  # which end stands on the bed
SPINE_PIECES = False         # False: the camo is painted onto the fuselage sections (2026-11-07);
                             # True: the old separate clip-on spine pieces
SPINE_SLANT = {}             # square cuts (the colour is painted, so the joins needn't follow it)
SPINE_REF_Z = 6.5            # height at which the boundary x values are measured
SPINE_GAP = 0.1              # mm, end clearance between neighbouring spine pieces
KEY_CAP = (7.0, 6.0, 2.0)    # (old loose spine keys; sizes the peg spacing)
SPINE_PEG = (3.5, 0.5, 3.0, 2.4)   # spine pegs on the body: base half-width, tip half-width, height, thickness
JOINT_LIP = 7.0              # mm, length of the internal joining lip
NOSE_SPIGOT = 5.0            # mm

# Alignment bosses between port/starboard halves: (x, "top"|"bottom")
FUSE_BOSSES = [              # connector key positions between port/starboard halves
    (40, "top"), (140, "top"), (208, "top"), (235, "top"), (280, "top"),
    (40, "bottom"), (100, "bottom"), (190, "bottom"),
    (235, "bottom"), (290, "bottom"), (318, "bottom"),
]

# --- Cockpit canopy hump: (x, half_width, z_top)
CANOPY_CUT = (47.0, 72.8, 2.0)          # x0 (ahead of where the deck rises through the level), x1, (unused)
CANOPY_KEY = (63.0, 71.0, 3.0, 2.5)      # boss under the side-window piece: x0, x1, half-width, height
CANOPY_REAR = (72.8, 91.8, 7.0)          # rear roof glazing (Revell plan): x0, x1, z floor
CANOPY_REAR_KEY = (76.0, 82.0, 3.0, 2.0)  # its locating boss
H2S_RADOME = False           # ventral H2S blister (Revell GR.II only; not on the B.II Srs IA)
RADOME = [(202.0, 6.0, 0.5), (206.0, 8.5, 5.0), (211.0, 9.8, 8.8), (217.0, 10.0, 10.3),
          (224.0, 9.4, 9.8), (231.0, 7.6, 7.5), (238.0, 5.0, 3.8), (243.0, 2.5, 1.0),
          (246.0, 0.8, 0.2)]   # x, half-width, depth below the fuselage (Revell side + plan)
WHEEL_UP_X = 147.0           # retracted main wheel, protruding below the nacelle (stand display)
WHEEL_UP_PROUD = 6.0         # mm below the housing
WHEEL_UP_PLUG = (4.0, 9.0, 5.0)   # x, y, depth of the plug into the housing
GEAR_BATH = [(104.0, -27.5, 6.5), (110.0, -33.0, 8.0), (115.0, -34.5, 8.5),
             (157.0, -34.5, 8.5), (160.5, -31.5, 8.0), (163.5, -26.5, 6.5)]  # x, bottom z, half-width: flat-bottomed slab-sided box (Revell side view)

# --- Turrets
DORSAL_X = 195.0             # Boulton Paul Type A Mk VIII (Revell side view)
DORSAL_R = 8.0               # mm, hole radius in the roof
DORSAL_DOME_R = 9.0
DORSAL_DOME_DROP = 0.3       # sphere centre below the base: ~7.5 mm tall above the roof
DORSAL_HEIGHT = 10.5         # mm above its base: cylinder with a rounded top edge
DORSAL_TOP_R = 5.0           # mm, rounding of the top edge (more domed, photo of LL505)
DORSAL_COLLAR = 2.5          # mm, cylindrical collar under the dome: taller turret (photos)
DORSAL_GUN_Z = 3.0           # mm, gun pack height above the turret base
TAIL_TURRET_R = 9.0          # (old hemisphere turret, unused)
TAIL_TURRET_Z = -2.2
# Boulton Paul Type E rear turret (Revell side and plan views): a tall glazed turret on a flat
# floor, on top of the lower fuselage, which carries on underneath as a tapering cone
TT_X0, TT_REAR, TT_FLOOR, TT_TOP, TT_HW = 345.0, 362.3, -3.0, 14.4, 8.4
TT_PIVOT = TT_REAR - TT_HW              # centre of the rounded rear: pin position
TT_TOP_R = 11.0                         # rounded rear-top edge (side view)
TT_GUN_Z = 3.8                          # gun pack height
TT_TOP_FILLET = 5.5                     # rounding of the turret's top edges (6.0 fails on the round plan)
TT_BOSS = (9.0, 3.0)                    # diameter, height of the boss the turret presses over (no pin)
# Turrets turn (print 1, 2026-11-16): each snaps over a sprung boss, as the props do. The boss (on
# the fuselage) is a neck and a wider head, split by a slot so its two prongs squeeze in as the
# turret's lip rides over the head; the turret then spins on the neck and can't lift off.
# Joint test 2 (2026-11-29): the dorsal turret went on hard and would not turn; the tail turret would
# not go on. Squeezing the prongs only narrows the head across the slot: along the slot it stayed
# 7.5 mm wide against a 7.1 mm lip, so the turret's lip had to stretch (the tail turret's, in a solid
# base, could not). And the head's 45 deg underside reached down into the lip's height with ~0.05 mm
# to spare, so it bound. Now: the head is cut flat along the slot (flat_w), clear of the lip; it holds
# only across the slot, 0.4 a side, and closes 0.4 below the lip to pass (the Hawk's snap margin);
# a wider slot and longer prongs; `play` of end float between the lip and the head; a 45 deg
# chamfer round the lip's mouth (it is on the turret's first layer, which prints squashed).
TURRET_SNAP = dict(neck_d=6.5, head_d=8.1, head_l=1.2, lip_t=1.0, play=0.4, spin=0.4, cav=0.3,
                   flat_w=6.9, slot_w=1.6, slot_below=6.0, mouth=0.4)
# Joint test 3 (2026-12-09): both turrets snapped on but would not turn, because of their shapes.
# The dorsal turret's base was cut to the curved roof, a saddle that jams once turned: now it has a
# flat base on a flat seat (DORSAL_SEAT), the roof cut down to it at the crest and built up to it at
# the sides. The tail turret's square front corners swept out to r 12 into the fairing (8.7 from the
# pivot): now its plan is a circle round the pivot (TT_HW, the same width), 0.3 clear of the fairing.
# Full-print prep (2026-12-20, user): the snap bosses printed sideways on the fuselage (it stands on
# end), and the head's flats stood past the round neck below it: a lip in mid-air. Each turret now
# snaps over a loose spindle (SPINDLE) pressed into a D-shaped hole in the floor. The spindle prints
# lying on one of its flats, so the head and its 45 deg underside face sideways and the prongs flex
# along the layers.
SPINDLE = dict(flat=5.5,     # mm across the flats, whole spindle (head and neck 8.1 / 6.5 round)
               shank=5.5,    # below the turret's underside: the tail cone is only ~8.8 deep there
               solid=1.2,    # shank below the slot
               fit_flat=0.1, # per side on the flats: the grip (they don't bear on the prongs' flex)
               fit_round=0.3,  # per side round the sides: the prongs flex freely inside the hole
               count=3,      # one each and a spare
               # Spindle test (2026-12-21): with 0.1 a side on the flats they just fell out. Crush
               # ribs along the shank on the flat that prints on top (two, one on each prong's flat
               # strip): rib_h stands off the flat, so it crushes rib_h - 2 fit_flat once the spindle
               # sits against the other flat. Trial heights, one per spindle, told apart by 1-3
               # nicks in the foot's top edge.
               rib_w=0.6, rib_y=1.25, rib_h=0.36)   # user: 0.36 (1 nick) held well; trials 0.48, 0.6
# Canopy seat on the nose (prints on end, nose up; user, 2026-12-20): the faces looking aft printed
# in mid-air. The bosses' aft ends are cut back at 45 deg, and the step between the front glazing's
# floor and the side windows' gets a 45 deg wedge under it, kept CANOPY_WEDGE_INSET inside the skin
# so nothing shows; the side-window piece is cut to match. Crush ribs in the glazing's recesses grip
# the bosses.
CANOPY_WEDGE_INSET = 1.0
CANOPY_RIB = (0.6, 0.2)      # width along x, how far it stands into the recess (FIT is 0.15: 0.05 grip)
DORSAL_SEAT_DROP = 1.2       # mm, seat plane below the roof crest (the turret's old base height)
DORSAL_SEAT_R = 9.6          # mm, the flat ring the turret sits on (dome 9.0)
DORSAL_SEAT_CLEAR = 0.3      # mm, round the dome where the roof stands above the seat (fore and aft)
DORSAL_PLUG_FIT = 0.3        # per side, the dorsal turret's plug in the roof hole (printed on its
                             # side, its top sags; FIT 0.15 bound in joint test 2)
TAIL_CONE = [(344.0, 9.5, 2.0, -14.0, 2.6), (352.0, 9.0, 1.0, -13.0, 2.5), (356.0, 8.4, 0.0, -10.5, 2.4),
             (359.0, 7.2, -1.0, -8.0, 2.3), (361.0, 5.2, -1.6, -5.4, 2.1), (362.0, 2.8, -2.2, -4.0, 2.0)]
TT_FAIRING = [(336.0, 2.5, 10.8, 6.0, 2.2), (341.0, 4.5, 12.6, 6.0, 2.4), (345.2, 6.0, 14.0, 6.0, 2.6)]
GUN_D = 1.2                  # mm, barrel diameter (printable minimum)
GUN_LEN = 13.0               # mm, exposed barrel length
GUN_PITCH = 3.0              # mm, vertical spacing of each stacked pair: each barrel touches the block's
                             # top or bottom face, so each half of the split pack prints with its barrels
                             # lying on the bed (was 2.4: the barrels hung in the air)
GUN_SIDE = 3.2               # mm, each pair this far either side of the centreline
GUN_BLOCK = (4.0, 2 * (GUN_SIDE + GUN_D / 2), 4.2)   # breech block x, y, z (two stacked pairs). Its
                             # sides are flush with the barrels' outer edges, so each side's piece
                             # prints lying on its outer side with both barrels on the bed
# Gun packs (user, 2026-11-16): two pieces, one per side, each a stacked pair, so the pairs look as
# if they could travel up and down in the turret. Was split top/bottom with pegs (2026-11-11)

# --- Wing planform (projected): (y, x_leading_edge, chord)
# Measured from the Revell 1/72 Halifax B/GR II Srs IA plan views, scaled to span:
# LE straight across the centre section, then swept; TE straight to the panel joint.
PLANFORM = [(0.0, 109.3, 82.7), (70.0, 109.8, 82.2), (80.0, 111.4, 80.6),
            (244.0, 137.9, 34.9), (248.0, 140.5, 30.0), (250.0, 145.0, 22.0)]
OUTER_SEG = 2                # PLANFORM index where the outer panel starts
WING_ROOT_Y = 13.3           # wing root face (fuselage side)
WING_JOINT_Y = 80.0          # inner/outer panel joint (TE kink)
DIHEDRAL = 5.0               # deg, outer panels
Z_FLOOR = -16.6              # flat underside of the inner panels
TC_INNER = 0.19             # nominal; the flattened underside takes ~3% off
TC_OUTER = [(80.0, 0.185), (244.0, 0.13), (250.0, 0.12)]
WING_FLAT_FROM = 0.15        # underside is flat from 15% chord to the TE
WING_TE = 0.8                # mm, trailing-edge thickness
WING_INCIDENCE = 2.0         # deg, root chord to fuselage datum (rigging: 2 deg)
WING_PITCH_X = 140.0         # mm, wing is pitched about this x (main spar)
# Spar tongues into the fuselage (x range), port forward / starboard aft
ROOT_TONGUE = {-1: (128.0, 142.0), 1: (146.0, 160.0)}
ROOT_TONGUE_Z = (0.0, 4.0)   # above the floor: flush with the flat underside, so it prints on the bed
JOINT_TONGUE = (0.26, 0.54, 4.3, 7.7, 12.0)  # joint key: chord fr. start/end, z0, z1 (mid-thickness: >=3.4 mm wall), depth each side
WING_SPLIT_Y = 145.0         # plan y of the outer panel's mid joint (2026-11-08): between the outer nacelle
                             # (to 137) and the roundel (from 147.5); halves its height on end
WING_SPLIT_FIT = 0.10       # per side; joint test 2: KEY_FIT (0.15) was a touch loose
WING_SPLIT_KEY = (0.20, 0.55, 2.0, 5.0, 12.0)  # key: chord fr. start/end, z0, z1 above the floor, depth each
                             # side. Joint test 1: at 0.10-0.29 x 8 deep it peeled open from the
                             # trailing edge; now across the middle of the chord and as deep as
                             # the inner/outer key. It runs under the roundel, whose back is
                             # notched over the slot (colour.inlays_for), as the Spitfire's
WING_POSE = os.environ.get("HALIFAX_WING_POSE", "end")    # wings stand on their joint faces ('flat' kept for reference:
                                                           # it leaves the leading-edge undersides rough)

# --- Nacelles: (y_centre, z_centre, x_front, length)
NACELLES = [
    (61.0,  -15.7, 77.1, 93.0),      # inner (spinner tip 41 mm ahead of the LE)
    (126.0, -11.0, 88.2, 62.0),      # outer
]
NACELLE_W = 22.0             # mm, max width
NACELLE_H = 21.0             # mm, max height of the body (oval)
RADIATOR_X = 1.5             # mm, chin radiator starts right behind the spinner (photos)
RADIATOR_LEN = 30.0
RADIATOR_R = 6.0
NACELLE_PROFILE = [(0.0, 0.30), (0.02, 0.62), (0.06, 0.86), (0.13, 0.98), (0.25, 1.0),
                   (0.45, 0.95), (0.70, 0.70), (0.90, 0.35), (1.0, 0.08)]

# --- Propellers: Rotol 3-blade, 12 ft 9 in
PROP_D = 3886.0 / SCALE      # ~64.5 mm
PROP_GAP = 1.2               # mm, prop backplate to nacelle front (thrust collar sits here)
# Printed prop shaft (after PB94): flange captured inside the nacelle halves,
# thrust collar outside, hex boss that the prop presses onto. Spins freely.
SHAFT_D, BORE_D = 3.2, 3.9         # mm (2.4 mm snapped; bore keeps the +0.7 spin clearance)
FLANGE_D, FLANGE_T, CAVITY_D = 5.2, 1.2, 6.1
COLLAR_D, COLLAR_T = 6.0, 0.8
HEX_AF, HEX_LEN, HEX_SOCKET_AF = 3.6, 2.5, 4.0   # socket: press fit, scaled from the pin test
PIN_D = 2.5                  # mm, printed axle pins (1.8 mm snapped coming off the plate)

# --- Exhausts (after PB94: a separate bar of stacks plugged into a side slot)
EXH_X0 = 5.0                 # mm behind the nacelle front
EXH_LEN = 26.0               # mm, flame-damper shroud running back to the wing leading edge
EXH_H = 2.6                  # mm, bar height
EXH_Z = 0.8                  # mm above the nacelle centreline
EXH_DEPTH = 2.0              # mm into the nacelle
EXH_SHROUD_D = 3.4             # mm, flame-damper tube diameter (Halifax II photos)
EXH_PROUD = 0.5              # mm proud of the widest nacelle point
EXH_STUBS = 0                # (stub stacks replaced by a shroud tube)
EXHAUST_SEPARATE = False     # False: printed as part of the nacelle half (it faces up when the half
                             # prints on its split face); True: separate parts in sockets
# --- Radiator intake (recess + vanes at the front of each chin radiator)
RAD_INTAKE = (5.0, 3.6, 3.0, 2.4)        # depth, half-width, below/above centre: intake under the prop
RAD_VANES = (0.9, 2.3)                   # |y| of the vanes, either side of centre
RAD_VANE_T = 0.5
# --- Astrodome (clear, plugs into the roof) and D/F loop fairing (moulded on)
ASTRODOME = (87.6, 4.6)                  # x, radius (Revell side view)
DF_LOOP = (117.3, 14.1, 4.0, 4.5)        # nose x, length, width, depth of the teardrop housing (Revell side)
DF_MAST = (0.41, 2.8, 2.0)              # mast position (fraction of length from the nose), x-length, width
DF_PROFILE = [(0.0, 0.05), (0.04, 0.55), (0.12, 0.85), (0.3, 1.0), (0.55, 0.85), (0.8, 0.45), (1.0, 0.04)]
DF_TOP = 7.9                 # mm, fairing top above the roof (stalk + housing)
PIN_HEAD = (5.5, 1.0)        # head diameter, thickness
SPINNER_LEN = 7.5
SPINNER_R = 4.8
# prop retention (after the A6M Zero kit card): a mushroom boss on the nacelle nose, split with the
# nacelle halves; the prop's rear lip is trapped behind the head when the halves close, and the prop
# spins on the thick neck. No thin spindle, no loose shaft.
PROP_BOSS = dict(neck_r=2.3, head_r=3.2, lip_r=2.75, cav_r=3.5, lip_t=1.2, head_l=1.5, gap=0.4,
                 slot_w=1.2, slot_depth=5.0)   # sprung: a slot splits head and neck into two prongs
                                                # so the prop pushes on (and off) after assembly
                                                # test print 1: neck 2.4 / gap 0.3 turned but stiffly
BLADE_T = 1.2                # mm
BLADE_ROOT_W, BLADE_MAX_W, BLADE_TIP_W = 3.6, 5.2, 3.4

# --- Tailplane and fins
TAIL_ROOT = (301.6, 40.0)    # x_le, chord at centreline (Revell plan)
TAIL_TIP = (307.9, 34.0)     # at the fin inner face
TAIL_FLOOR = 4.0             # mm, flat underside of the tailplane
TAIL_TC = 0.11
TAIL_NOSE_RAMP = 45.0        # deg: the tailplane prints flat, so no underside flatter than this
FIN_Y = 76.0                 # mm, fin mid-plane
FIN_X_LE = 305.0
FIN_CHORD = 36.0
FIN_Z_BOTTOM = -23.0
FIN_Z_TOP = 42.5             # ~31 mm above the roof line (side profile)
FIN_T = 3.6
FIN_CORNER_R = 9.0
FIN_POCKET = 1.2             # mm, tailplane tip sits this deep in the fin (seats it; the tab holds it).
                             # Was 0.6 printed face down: its roof bridged the whole tip chord and
                             # printed badly (tail test 1); the fins now print outer face down

# --- Landing gear (Messier main legs either side of the wheel; castoring tailwheel)
MAIN_AXLE_X = 120.0          # mm, just aft of the radiator (Revell side view)
MAIN_AXLE_Z = -51.0          # mm
MAIN_WHEEL_D = 26.0          # mm (~1.57 m)
MAIN_WHEEL_W = 9.0
MAIN_LEG = (8.0, 3.5)        # leg section: x (fore-aft), y; chunkier than scale for the 5 mm stub axle
MAIN_PLUG = (8.0, 6.0)       # plug y-width, depth into the nacelle socket
TAIL_AXLE_X = 334.0
TAIL_LEG_DROP = 9.0          # mm, axle below the fuselage bottom
TAIL_WHEEL_D = 9.0
TAIL_WHEEL_W = 4.5
TAIL_LEG = (5.8, 2.2)        # leg section at the foot; slimmer (3 mm stub, as the Spitfire tail wheel)
TAIL_PLUG = (5.0, 5.0)
# axles: a stub printed on one fork half (2-piece forks, after the PB94 Spitfire tail wheel) instead
# of loose 2.5 mm pins, which were brittle: main, tail diameters
AXLE_STUB = {"main": 5.0, "tail": 3.0}
GEAR_TOP_W = {8.0: 14.0, 5.8: 7.5}   # leg width where it meets the nacelle / fuselage (by leg x size)
STUB_GRIP, STUB_SPIN = 0.2, 0.85    # diameter clearances: hole in the other half grips, wheel bore spins
                                    # (test print 1: +0.55 didn't grip, main or tail; +0.85 spins freely)
GEAR_PLUG_FIT = 0.08                # mm per side round the gear plug, measured from the closed fork
                                    # (test print 1: the main gear fell out of its socket at FIT 0.15,
                                    # plus the split gap between the halves)

# --- Display stand (in-flight pose, gear removed)
STAND_X = 165.0              # mm, socket under the fuselage, at the printed model's CG
STAND_KEY = 6.0              # mm, square key into the fuselage socket
STAND_KEY_DEPTH = 9.0
STAND_PITCH = 5.0            # deg, nose-up display attitude
STAND_HEIGHT = 95.0          # mm, fuselage bottom to base top
STAND_BASE = (150.0, 95.0, 10.0)    # mm: length (x), width (y), thickness; display plinth (was 190 x 120)
STAND_BASE_DX = 20.0         # base centre is this far aft of STAND_X (balances the blade)
STAND_BASE_R = 12.0          # plan corner radius
STAND_BASE_BEVEL = 3.5       # underside chamfer (the base looks like it floats)
STAND_FOOT_DX = 60.0         # blade foot this far aft of STAND_X: a swept "swan neck"
STAND_BLADE = (18.0, 9.0, 7.0)    # blade width at the foot, at the top; thickness (y)
STAND_TENON = (12.0, 4.0, 9.0)    # blade tenon into the base: x, y, depth
STAND_BOSS = (34.0, 16.0, 3.0)    # raised stadium around the blade foot: length, width, height

OUT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("out")

# ============================================================
# HELPERS
# ============================================================
V = cq.Vector
W = cq.Workplane


def wp(shape):
    return W().add(shape)


def box(x0, x1, y0, y1, z0, z1):
    return W().box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def interp(table, x):
    """Linear interpolation (with end extrapolation) of a list of tuples on col 0."""
    for a, b in zip(table, table[1:]):
        if x <= b[0] or b is table[-1]:
            t = (x - a[0]) / (b[0] - a[0])
            return tuple(pa + t * (pb - pa) for pa, pb in zip(a, b))
    return table[-1]


def superellipse_wire(x, hw, z_top, z_bot, n, pts=48, n_bot=None):
    """Superellipse section; n_bot (if given) shapes the lower half separately."""
    zc, hh = (z_top + z_bot) / 2, (z_top - z_bot) / 2
    p = []
    for i in range(pts):
        t = 2 * math.pi * i / pts
        c, s = math.cos(t), math.sin(t)
        k = n if s >= 0 or n_bot is None else n_bot
        p.append(V(x, hw * math.copysign(abs(c) ** (2 / k), c),
                   zc + hh * math.copysign(abs(s) ** (2 / k), s)))
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(p, periodic=True)])


def revolve_profile(pts):
    """Solid of revolution about X from a list of (x, r) points."""
    return (W("XY").moveTo(pts[0][0], 0).lineTo(*pts[0])
            .spline(pts[1:], includeCurrent=True)
            .lineTo(pts[-1][0], 0).close()
            .revolve(360, (0, 0, 0), (1, 0, 0)))


def cyl(p, d, length, axis):
    """Cylinder starting at point p, along axis 'x'|'y'|'z' (negative length ok)."""
    ax = {"x": V(1, 0, 0), "y": V(0, 1, 0), "z": V(0, 0, 1)}[axis]
    if length < 0:
        ax, length = ax * -1, -length
    return wp(cq.Solid.makeCylinder(d / 2, length, V(*p), ax))


# ============================================================
# FUSELAGE
# ============================================================
# lower half of the nose sections keeps its rounder shape (boxing it in too made the chin bulbous)
FUSE_LOWER_N = [(18.4, 2.8), (25.7, 3.0), (32.9, 3.2), (42.1, 3.4), (46.7, 3.5), (49.3, 3.55),
                (51.3, 3.6), (54.3, 3.7), (57.4, 3.8)]


def fuse_wire(s):
    x = s[0]
    lo = FUSE_LOWER_N
    nb = interp(lo, x)[1] if lo[0][0] <= x <= lo[-1][0] else None
    return superellipse_wire(*s, n_bot=nb)


def fuselage_solid(offset=0.0, x0=None, x1=None):
    """Outer fuselage loft, or an inward offset of it (for shells and lips)."""
    st = FUSE_STATIONS
    if offset:
        x0 = 19.0 if x0 is None else x0
        x1 = FUSE_END_X - 3.0 if x1 is None else x1
        st = ([interp(st, x0)] + [s for s in st if x0 < s[0] < x1] + [interp(st, x1)])
        st = [(x, hw - offset, t - offset, b + offset, n) for x, hw, t, b, n in st]
    # windscreen: a sharp angle where it meets the nose deck (Revell), not a radius, so the nose
    # and the rest are lofted separately and joined at that station
    nose = [s for s in st if s[0] <= WINDSCREEN_KINK_X]
    rest = [s for s in st if s[0] >= WINDSCREEN_KINK_X]
    if len(nose) >= 2 and len(rest) >= 2 and nose[-1][0] == WINDSCREEN_KINK_X:
        a = wp(smooth_loft([fuse_wire(s) for s in nose]))
        b = wp(smooth_loft([fuse_wire(s) for s in rest]))
        return a.union(b).clean()
    return wp(smooth_loft([fuse_wire(s) for s in st]))


def smooth_loft(wires):
    """Loft with centripetal parametrisation. The default (chord length) oscillated once the
    nose had closely spaced tip stations: the roof dropped 10 mm at x 100-125."""
    from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
    from OCP.Approx import Approx_ParametrizationType
    t = BRepOffsetAPI_ThruSections(True, False, 1e-6)
    for w in wires:
        t.AddWire(w.wrapped)
    t.SetParType(Approx_ParametrizationType.Approx_Centripetal)
    t.CheckCompatibility(False)
    t.Build()
    return cq.Solid(t.Shape())


def key_slots(points, axis, split, key, width_axis):
    """Slots for a printed key across the split plane at each point (see kitlib)."""
    return K.key_slots(points, axis, split, key, width_axis, KEY_FIT, KEY_END_GAP)


def connector_key(key):
    if key[0] == "bowtie":
        return bowtie_key(*key[1])
    return K.connector_key(key)


KEY_COUNTS = {}              # filled by the part builders: name -> (key, count)


def radome():
    secs = []
    for x, hw, d in RADOME:
        _, _, _, bot, _ = interp(FUSE_STATIONS, x)
        secs.append(superellipse_wire(x, hw, bot + 3.0, bot - d, 2.4))
    return wp(cq.Solid.makeLoft(secs, ruled=False))


def spine_z(x):
    """Height of the body/spine split (the camouflage demarcation line) at x.
    Rounded scallops (sin^2): no cusps for the B-rep booleans."""
    xs, zs = zip(*SPINE_LINE)
    amp, period, w0, w1 = SPINE_WAVE
    x = np.asarray(x, float)
    wave = amp * np.sin(np.pi * x / period) ** 2 * ((x > w0) & (x < w1))
    return np.interp(x, xs, zs) + wave


def canopy_zone(x0, x1, lift=0.0):
    """The canopy's footprint, in two flat-floored pieces split at the step: the front glazing
    on a level floor, the side windows lower down (both silver and black only)."""
    sx, sz = CANOPY_STEP
    return (box(x0, sx, -30, 30, sz + lift, 40.0)
            .union(box(sx, x1, -30, 30, CANOPY_FLOOR + lift, 40.0)))


def canopy_boss_z():
    """Bottom and top of the canopy's locating boss (on the flat floor)."""
    return CANOPY_FLOOR - 0.5, CANOPY_FLOOR + CANOPY_KEY[3]


def split_floor(x):
    """Underside of the spine at x: the camo line, or the nose piece's keel bottom."""
    k0, k1, depth, _ = NOSE_KEEL
    z = float(spine_z(x))
    return z - depth if k0 <= x <= k1 else z


def spine_upper():
    """Solid region above the split line (a smooth spline, extruded across the whole width)."""
    pts = [(float(x), float(spine_z(x))) for x in np.arange(-6.0, 401.0, 1.0)]
    return (W("XZ").moveTo(*pts[0]).spline(pts[1:], includeCurrent=True)
            .lineTo(400.0, 80.0).lineTo(-6.0, 80.0).close().extrude(60, both=True))


def spine_end_pose(piece):
    """Pose that stands a spine piece on one of its flat (possibly slanted) end faces:
    whichever leaves less overhang."""
    m = mesh(piece)
    n, a = m.face_normals, m.area_faces
    best = None
    for sgn in (-1, 1):                # front (-x) or rear (+x) end
        sel = (n[:, 0] * sgn > 0.8)
        if not sel.any():
            continue
        # the end plane is the biggest group of faces sharing one slant (ignore slot walls etc.)
        ang = np.degrees(np.arctan2(n[sel, 2], np.abs(n[sel, 0])))
        bins = np.round(ang)
        vals = np.unique(bins)
        main = vals[np.argmax([a[sel][bins == v].sum() for v in vals])]
        grp = np.zeros(len(n), bool)
        grp[np.where(sel)[0][np.abs(ang - main) < 1.5]] = True
        nrm = (n[grp] * a[grp, None]).sum(0)
        nrm /= np.linalg.norm(nrm)
        th = math.degrees(math.atan2(nrm[2], nrm[0]))
        for t in [th + 90, th - 90, -th + 90, -th - 90]:
            M = K.pose_matrix(lambda w, t=t: rot(w, "y", t))
            if (M[:3, :3] @ nrm)[2] > -0.99:
                continue
            pm = m.copy()
            pm.apply_transform(M)
            zmin = pm.bounds[0][2]
            pn, pc = pm.face_normals, pm.triangles_center
            over = pm.area_faces[(pn[:, 2] < -0.64) & (pc[:, 2] > zmin + 0.3)].sum()
            bed = pm.area_faces[(pn[:, 2] < -0.98) & (pc[:, 2] < zmin + 0.2)].sum()
            score = over - 0.2 * bed
            if best is None or score < best[0]:
                best = (score, t)
    return lambda w, t=best[1]: rot(w, "y", t)


def fuselage_parts(wing_tongues):
    """Full-width black body sections (printed on end) and single-colour spine pieces."""
    outer = fuselage_solid()
    body = outer

    # sockets and slots
    cx0, cx1, cz = CANOPY_CUT
    rx0, rx1, rz = CANOPY_REAR
    if H2S_RADOME:
        outer = outer.union(radome())
        body = outer
    # rear: turret seat (flat floor), lower tail cone under the turret, fairing up into its front
    body = body.cut(box(TT_X0, 400, -30, 30, TT_FLOOR, 40))   # cone and fairing are added as meshes below
    _, _, top_d, _, _ = interp(FUSE_STATIONS, DORSAL_X)
    body = body.cut(canopy_zone(cx0, cx1))                                   # canopy
    body = body.cut(box(rx0, rx1, -30, 30, rz, 30))                          # rear roof glazing
    # (the glazing's locating bosses are added as meshes below: canopy_boss)
    seat = top_d - DORSAL_SEAT_DROP          # dorsal turret: flat seat, roof cut down or built up to it
    body = body.union(cyl((DORSAL_X, 0, seat - 4.0), 2 * DORSAL_SEAT_R, 4.0, "z"))
    body = body.cut(cyl((DORSAL_X, 0, seat), 2 * (DORSAL_DOME_R + DORSAL_SEAT_CLEAR), 20, "z"))
    body = body.cut(cyl((DORSAL_X, 0, top_d - 3.0), 2 * DORSAL_R, 20, "z"))  # and the hole for its plug
    for c in tailplane_slot_cuts():
        body = body.cut(c)
    body = body.cut(df_plug(grow=KEY_FIT))   # D/F loop pops in here
    for pocket in wing_tongues:
        body = body.cut(pocket)
    _, _, _, bot_t, _ = interp(FUSE_STATIONS, TAIL_AXLE_X)
    body = body.cut(gear_socket(TAIL_AXLE_X, 0, bot_t, TAIL_LEG, TAIL_PLUG, TAIL_WHEEL_W))
    _, _, _, bot_s, _ = interp(FUSE_STATIONS, STAND_X)
    k = STAND_KEY / 2 + FIT
    body = body.cut(box(STAND_X - k, STAND_X + k, -k, k, bot_s - 1, bot_s + STAND_KEY_DEPTH + 0.3))
    # nose locator: a wide peg standing out of the fuselage nose face; the glazing slots over it
    # (the fuselage prints on end, so the peg builds straight up; the glazing prints flat-back down)
    sl, shw, sz0, sz1 = NOSE_SPIGOT_BOX
    glass_zone = box(-5, NOSE_SPLIT_X, -50, 50, -60, NOSE_GLASS_TOP)
    body = body.cut(glass_zone)
    body = body.union(box(NOSE_SPLIT_X - sl, NOSE_SPLIT_X + 0.5, -shw, shw, sz0, sz1))

    # spine (camo) pieces above the split line; full-width black body below it.
    # The split is done with mesh booleans (manifold3d): OCC fails on this cut.
    def M(w):
        return K.to_manifold(mesh(w))

    def T(man):
        import trimesh
        V, F = K.mesh_of(man)
        return trimesh.Trimesh(V, F)

    def mbox(x0, x1, y0, y1, z0, z1):
        return K.box(x0, x1, y0, y1, z0, z1)

    B = M(body) + M(tail_cone()) + M(tail_fairing())        # OCC's union of these isn't watertight
    # turrets snap over loose spindles (SPINDLE) pressed into D-shaped holes in their floors
    for bx, zb in turret_pivots():
        B = B - spindle_hole(bx, zb)
    B = B + canopy_boss(CANOPY_REAR_KEY, rz) + canopy_step_wedge(outer)
    pts = [(float(x), float(spine_z(x))) for x in np.arange(-6.0, 401.0, 0.5)] + [(400.0, 80.0), (-6.0, 80.0)]
    upper = K.prism_y(K.cs([np.array(pts)]))
    cap, Bb = B ^ upper, B - upper
    # the canopy's locating boss rises above the split line where there is no spine piece
    # (the canopy fills that gap), so it stays on the body
    Bb = Bb + canopy_boss(CANOPY_KEY, CANOPY_FLOOR)
    # front glazing's boss stands on the nose spine piece
    cap = cap + canopy_boss(CANOPY_FRONT_KEY, CANOPY_STEP[1])
    # nose spine piece: a hidden keel (inset from the skin, so the visible join stays on the camo line)
    # gives the thin nose strip some depth; front end at 45 deg so the pocket prints on end
    q0, q1, qd, qi = NOSE_KEEL
    sz = lambda x: float(spine_z(x))
    keel_sec = K.cs([np.array([(q0, sz(q0) + 0.5), (q0 + qd, sz(q0 + qd) - qd), (q1, sz(q1) - qd), (q1, sz(q1) + 0.5)])])
    keel = K.prism_y(keel_sec) ^ M(fuselage_solid(offset=qi, x0=q0 - 1.0, x1=q1 + 1.0))
    keel_hole = K.prism_y(keel_sec.offset(FIT, mf.JoinType.Miter)) ^ M(fuselage_solid(offset=qi - FIT, x0=q0 - 1.0, x1=q1 + 1.0))
    cap = cap + keel
    Bb = Bb - keel_hole
    if not SPINE_PIECES:
        # one solid section each side of the joint; the camo is painted on above the line
        # (colour.py). The front glazing's boss stands on the nose deck.
        whole = B + canopy_boss(CANOPY_KEY, CANOPY_FLOOR) + canopy_boss(CANOPY_FRONT_KEY, CANOPY_STEP[1])
    # keys on each joint face, below the spine line: one tall key each side (it replaced three
    # small ones a side: fewer fiddly parts)
    fr_holes = None
    joints = (zip(FUSE_CUTS, FUSE_CUT_KEYS, FUSE_KEY_LEN, FUSE_KEY_FIT) if not SPINE_PIECES else
              [(FUSE_SPLIT_X, "key_fuselage_joint", KEY_FR[0], KEY_FIT)])
    for xc, kname, klen, kfit in joints:
        _, hw, top, bot, _ = interp(FUSE_STATIONS, xc)
        zs = float(spine_z(xc))
        key_fr = (klen, round(zs - bot - 6.0, 1), KEY_FR[2])
        fr = [(0, y, (bot + zs) / 2) for y in (-hw / 2, hw / 2)]
        h = M(K.key_slots(fr, "x", xc, key_fr, "z", kfit, KEY_END_GAP))
        fr_holes = h if fr_holes is None else fr_holes + h
        KEY_COUNTS[kname] = (key_fr, len(fr))
    # spine-to-body keys: one or two per piece, clear of the tailplane tunnel
    cap_holes = K.box(0, 0.001, 0, 0.001, 0, 0.001)
    pegs = K.box(0, 0.001, 0, 0.001, 0, 0.001)
    n_keys = 0

    def spine_peg(x, z, grow=0.0):
        """Tapered peg on the body (both sides 45 deg: prints on end), or its socket (grow)."""
        hb, ht, h, t = SPINE_PEG
        top = h + (KEY_END_GAP if grow else 0.0)
        sec = K.cs([np.array([(x - hb - 1.0, z - 1.0), (x + hb + 1.0, z - 1.0),
                              (x + ht, z + h), (x - ht, z + h)])])
        if grow:
            sec = sec.offset(grow, mf.JoinType.Miter)
            sec = sec ^ K.cs([np.array([(x - 50, z - 5), (x + 50, z - 5), (x + 50, z + top), (x - 50, z + top)])])
        return K.prism_y(sec) ^ mbox(x - 50, x + 50, -t / 2 - grow, t / 2 + grow, z - 5, z + 20)
    def thick(x):
        return interp(FUSE_STATIONS, x)[2] - split_floor(x)
    tail = (TAIL_ROOT[0] - 3 - KEY_CAP[1] / 2, TAIL_ROOT[0] + TAIL_ROOT[1] + 3 + KEY_CAP[1] / 2)
    for x0, x1, _ in (SPINE_CUTS if SPINE_PIECES else []):
        n = 2 if x1 - x0 >= 45 else 1
        for i in range(n):           # in each share of the piece, the thickest spot clear of the tail
            a = x0 + (x1 - x0) * i / n + KEY_CAP[1] + 6 * SPINE_SLANT.get(x0, 0.0)
            b = x0 + (x1 - x0) * (i + 1) / n - KEY_CAP[1] - 6 * SPINE_SLANT.get(x1, 0.0)
            cand = [x for x in np.linspace(a, b, 25)
                    if not tail[0] < x < tail[1] and x < TT_X0 - SPINE_PEG[0] - 3.0   # clear of the turret
                    and all(abs(x - e) > SPINE_PEG[0] + 2.5 for e in NOSE_KEEL[:2])]   # and the keel's ends
            if not cand:
                continue
            x = max(cand, key=thick)
            z = split_floor(x)
            print(f"spine peg at x {x:.1f} (piece {x0:.0f}-{x1:.0f})", flush=True)
            pegs = pegs + spine_peg(x, z)
            cap_holes = cap_holes + spine_peg(x, z, grow=KEY_FIT)
            n_keys += 1

    parts = {}
    if not SPINE_PIECES:
        ends = (-5.0,) + FUSE_CUTS + (400.0,)
        for i, sec_name in enumerate(FUSE_SECTIONS):
            parts[sec_name] = T(K.largest_piece((whole ^ mbox(ends[i], ends[i + 1], -50, 50, -60, 60))
                                                - fr_holes)[0])
    for sec_name, (a, b) in (("front", (-5, FUSE_SPLIT_X)), ("rear", (FUSE_SPLIT_X, 400))):
        if not SPINE_PIECES:
            break
        parts[f"fuselage_{sec_name}"] = T(K.largest_piece(((Bb + pegs) ^ mbox(a, b, -50, 50, -60, 60))
                                                          - fr_holes)[0])
    def behind(xb, gap):
        """Half-space aft of the slanted boundary plane x = xb + k (z - ref) (+ gap)."""
        k = SPINE_SLANT.get(xb, 0.0)
        z0, z1 = -100.0, 100.0
        x = lambda z: xb + gap + k * (z - SPINE_REF_Z)
        return K.prism_y(K.cs([np.array([(x(z0), z0), (500.0, z0), (500.0, z1), (x(z1), z1)])]))

    for i, (x0, x1, col) in enumerate(SPINE_CUTS if SPINE_PIECES else []):
        piece = (cap ^ behind(x0, SPINE_GAP / 2)) - behind(x1, -SPINE_GAP / 2) - cap_holes
        parts[f"spine_{i + 1:02d}_{col}"] = T(K.largest_piece(piece)[0])

    # perspex chin dome with a plug into the front section
    parts["nose_glazing"] = (outer.intersect(glass_zone)
                             .cut(box(NOSE_SPLIT_X - sl - 0.4, NOSE_SPLIT_X + 1, -shw - KEY_FIT, shw + KEY_FIT,
                                      sz0 - KEY_FIT, sz1 + KEY_FIT)))

    # glazing: drop-ins with flat bottoms (print flat), recessed over the fuselage bosses
    def recess(key, z):
        k0, k1, khw, kh = key
        return box(k0 - FIT, k1 + FIT, -khw - FIT, khw + FIT, z - 1, z + kh + 0.3)
    cb0, cb1 = canopy_boss_z()
    k0, k1, khw, _ = CANOPY_KEY
    sx, sz = CANOPY_STEP
    f0, f1, fhw, fh = CANOPY_FRONT_KEY
    parts["canopy"] = (outer.intersect(box(cx0 + FIT, sx - FIT / 2, -30, 30, sz + FIT, 40.0))
                       .cut(box(f0 - FIT, f1 + FIT, -fhw - FIT, fhw + FIT, sz - 1, sz + fh + 0.3))
                       .union(recess_ribs(CANOPY_FRONT_KEY, sz)))
    side_w = (outer.intersect(box(sx + FIT / 2, cx1 - FIT, -30, 30, CANOPY_FLOOR + FIT, 40.0))
              .cut(box(k0 - FIT, k1 + FIT, -khw - FIT, khw + FIT, cb0 - 1, cb1 + 0.3))
              .union(recess_ribs(CANOPY_KEY, CANOPY_FLOOR)))
    import trimesh
    parts["canopy_side"] = trimesh.Trimesh(*K.mesh_of(K.largest_piece(
        K.to_manifold(mesh(side_w)) - canopy_step_wedge(outer, grow=FIT))[0]))
    parts["canopy_rear"] = (outer.intersect(box(rx0 + FIT, rx1 - FIT, -30, 30, rz + FIT, 30))
                            .cut(recess(CANOPY_REAR_KEY, rz)).union(astrodome_dome())
                            .union(recess_ribs(CANOPY_REAR_KEY, rz)))
    return parts


# ============================================================
# TURRETS AND GUNS
# ============================================================
def gun_pack():
    """Breech block with four barrels: a vertically stacked pair either side (Boulton Paul)."""
    bx, by, bz = GUN_BLOCK
    g = box(0, bx, -by / 2, by / 2, 0, bz)
    for y in (-GUN_SIDE, GUN_SIDE):
        for z in (bz / 2 - GUN_PITCH / 2, bz / 2 + GUN_PITCH / 2):
            g = g.union(cyl((bx - 0.2, y, z), GUN_D, GUN_LEN + 0.2, "x"))
    return g


def gun_side(side):
    """One side of a gun pack (side +1: +y): half the breech block and its stacked pair of barrels.
    The two sides sit together in the turret's slot."""
    bx, by, bz = GUN_BLOCK
    g = gun_pack()
    return g.intersect(box(-1, bx + GUN_LEN + 2, 0, by, -1, bz + 1) if side > 0
                       else box(-1, bx + GUN_LEN + 2, -by, 0, -1, bz + 1))


def gun_slot(at, direction):
    """Slot that receives a gun pack breech block. direction: +1 aft, -1 fwd."""
    bx, by, bz = GUN_BLOCK
    x, y, z = at
    if direction > 0:
        return box(x - bx - FIT, x + 2, y - by / 2 - FIT, y + by / 2 + FIT, z - FIT, z + bz + FIT)
    return box(x - 2, x + bx + FIT, y - by / 2 - FIT, y + by / 2 + FIT, z - FIT, z + bz + FIT)


def snap_boss(x, y, z0, zb):
    """Sprung boss standing on the floor at z0, for a turret whose underside is at zb."""
    b = TURRET_SNAP
    dr = (b["head_d"] - b["neck_d"]) / 2
    zc = zb + b["lip_t"] + b["play"]                      # head's 45 deg underside starts here
    zn = zc + dr                                          # full head width from here
    neck = cyl((x, y, z0 - 0.5), b["neck_d"], zn - z0 + 0.5, "z")
    head = cyl((x, y, zn), b["head_d"], b["head_l"], "z").faces(">Z").edges().chamfer(0.5)
    # 45 deg underside: the boss prints sideways (the fuselage stands on end), and a square step
    # under the head started in mid-air (Bambu: "floating regions", and its tree supports clashed
    # with the next part)
    cone = wp(cq.Solid.makeCone(b["neck_d"] / 2, b["head_d"] / 2, dr, cq.Vector(x, y, zc), cq.Vector(0, 0, 1)))
    boss = neck.union(cone).union(head)
    hf = b["flat_w"] / 2                                   # flats along the slot: no lip stretch
    boss = boss.intersect(box(x - hf, x + hf, y - b["head_d"], y + b["head_d"], z0 - 1, zn + b["head_l"] + 1)
                          .union(cyl((x, y, z0 - 1), b["neck_d"], zc - z0 + 1, "z")))
    return boss.cut(box(x - b["head_d"], x + b["head_d"], y - b["slot_w"] / 2, y + b["slot_w"] / 2,
                        z0 - b["slot_below"], zn + b["head_l"] + 1))


def snap_boss_slot(x, y, z0):
    """The slot carried on below the floor, so the prongs are long enough to flex."""
    b = TURRET_SNAP
    return box(x - b["neck_d"] / 2 + 0.6, x + b["neck_d"] / 2 - 0.6, y - b["slot_w"] / 2, y + b["slot_w"] / 2,
               z0 - b["slot_below"], z0 + 0.01)


def turret_pivots():
    """(x, turret underside z) for the dorsal and tail turrets."""
    _, _, top, _, _ = interp(FUSE_STATIONS, DORSAL_X)
    return ((DORSAL_X, top - 3.0 + FIT), (TT_PIVOT, TT_FLOOR))


def _spindle_section(grow_flat=0.0, grow_round=0.0):
    """The spindle's D-section (neck circle between two flats across x) at the origin."""
    b, s = TURRET_SNAP, SPINDLE
    r, h = b["neck_d"] / 2 + grow_round, s["flat"] / 2 + grow_flat
    return mf.CrossSection.circle(r, 64) ^ mf.CrossSection.square([2 * h, 4 * r], True)


def turret_spindle(rib_h=0.0, nicks=0):
    """Loose spindle (model frame, at the origin, turret underside at z 0): the sprung snap head
    and neck over a D-shaped shank, slotted down to SPINDLE solid above its foot, flats across x.
    rib_h: crush ribs on the -x flat (on top as it prints); nicks: ID notches at the foot."""
    b, s = TURRET_SNAP, SPINDLE
    head = K.to_manifold(mesh(snap_boss(0, 0, 0, 0)))       # head, 45 deg underside and neck above z 0
    shank = _spindle_section().extrude(s["shank"] + 0.5).translate([0, 0, -s["shank"]])
    hf = s["flat"] / 2
    p = (head + shank) ^ K.box(-hf, hf, -10, 10, -s["shank"], 20)
    slot = K.box(-10, 10, -b["slot_w"] / 2, b["slot_w"] / 2, -s["shank"] + s["solid"], 20)
    p = p - slot
    z0, z1 = -s["shank"] + 0.3, -0.3                       # 45 deg lead-in at the foot end
    if rib_h > 0:
        x0 = -hf + 0.05                                    # a touch into the flat, so they fuse
        prof = K.prism_y(K.cs([np.array([(x0, z0), (x0, z1), (-hf - rib_h, z1), (-hf - rib_h, z0 + rib_h)])]))
        for yc in (-s["rib_y"], s["rib_y"]):
            p = p + (prof ^ K.box(-10, 10, yc - s["rib_w"] / 2, yc + s["rib_w"] / 2, -20, 20))
    for i in range(nicks):
        yc = (i - (nicks - 1) / 2) * 0.8
        p = p - K.box(-hf - 1, -hf + 0.4, yc - 0.2, yc + 0.2, -s["shank"] - 1, -s["shank"] + 0.4)
    return K.largest_piece(p)[0]


def spindle_hole(x, zb):
    """D-shaped hole for a spindle whose turret sits at zb: tight on the flats, clear round."""
    s = SPINDLE
    sec = _spindle_section(s["fit_flat"], s["fit_round"])
    return sec.extrude(s["shank"] + 6.0).translate([x, 0, zb - s["shank"]])


def canopy_boss(key, z0):
    """A glazing's locating boss on its floor at z0, its aft end cut back at 45 deg (the nose
    prints on end, nose up, so a square aft end started in mid-air)."""
    k0, k1, khw, kh = key
    aft = K.prism_y(K.cs([np.array([(k1, z0), (k1 + 50, z0), (k1 + 50, z0 + 50), (k1 - 50, z0 + 50)])]))
    return K.box(k0, k1, -khw, khw, z0 - 0.5, z0 + kh) - aft


def canopy_step_wedge(outer, grow=0.0):
    """45 deg wedge under the step between the glazing floors, inside the skin (CANOPY_WEDGE_INSET).
    grow > 0: the cut it makes in the side-window piece (clearance grow on the slope)."""
    sx, sz = CANOPY_STEP
    d, g = sz - CANOPY_FLOOR, grow * math.sqrt(2)
    e = 1.0 if grow else 0.01
    tri = K.cs([np.array([(sx - e, CANOPY_FLOOR - e), (sx + d + g + e, CANOPY_FLOOR - e), (sx - e, sz + g + e)])])
    o = K.to_manifold(mesh(outer)) ^ K.box(sx - 3, sx + d + 3, -30, 30, CANOPY_FLOOR - 3, sz + 3)
    return K.prism_y(tri) ^ K.inner_core(o, CANOPY_WEDGE_INSET - grow)


def recess_ribs(key, z):
    """Crush ribs on the long walls of a glazing's recess over a boss (key; floor at z): two a
    side, upright as the glazing prints, standing CANOPY_RIB[1] in from the wall."""
    k0, k1, khw, kh = key
    w, t = CANOPY_RIB
    wall = khw + FIT
    ribs = None
    for xc in (k0 + (k1 - k0) * 0.25, k0 + (k1 - k0) * 0.6):
        for sg in (1, -1):
            yi = sg * (wall - t)
            r = box(xc - w / 2, xc + w / 2, min(yi, sg * (wall + 0.3)), max(yi, sg * (wall + 0.3)), z + FIT, z + kh + 0.3)   # from the piece's floor
            ribs = r if ribs is None else ribs.union(r)
    return ribs


def snap_socket(x, y, zb):
    """Socket in a turret's underside (at zb): a lip the neck spins in, a wider cavity over the head,
    and a 45 deg mouth under the lip."""
    b = TURRET_SNAP
    dl = b["neck_d"] + 2 * b["spin"]
    lip = cyl((x, y, zb - 1.0), dl, b["lip_t"] + 1.0, "z")
    m = b["mouth"]
    mouth = wp(cq.Solid.makeCone(dl / 2 + m + 1.0, dl / 2, m + 1.0, cq.Vector(x, y, zb - 1.0), cq.Vector(0, 0, 1)))
    dr = (b["head_d"] - b["neck_d"]) / 2
    cav = cyl((x, y, zb + b["lip_t"]), b["head_d"] + 2 * b["cav"], b["play"] + dr + b["head_l"] + b["cav"], "z")
    return lip.union(mouth).union(cav)


def dorsal_turret():
    _, _, top, _, _ = interp(FUSE_STATIONS, DORSAL_X)
    base_z = top - DORSAL_SEAT_DROP          # flat base on the flat seat: turns freely
    # near-vertical sides and a flattish top with a rounded edge (photos), not a dome
    dome = cyl((DORSAL_X, 0, base_z), 2 * DORSAL_DOME_R, DORSAL_HEIGHT, "z")
    dome = dome.faces(">Z").edges().fillet(DORSAL_TOP_R)
    plug = cyl((DORSAL_X, 0, top - 3.0 + FIT), 2 * (DORSAL_R - DORSAL_PLUG_FIT), base_z - top + 3.0, "z")
    t = dome.union(plug)
    # guns point aft out of a slot at the back of the dome
    t = t.cut(gun_slot((DORSAL_X + DORSAL_DOME_R - 2.0, 0, base_z + DORSAL_GUN_Z), +1))
    # the plug turns in the roof hole, snapped over the boss in its floor
    return t.cut(snap_socket(DORSAL_X, 0, top - 3.0 + FIT))


def tail_cone():
    """Lower rear fuselage carried on under the turret, flat on top (the turret floor)."""
    secs = [superellipse_wire(x, hw, top, bot, n) for x, hw, top, bot, n in TAIL_CONE]
    cone = wp(cq.Solid.makeLoft(secs, ruled=True))      # ruled: no bulge below the fuselage line
    return cone.intersect(box(TAIL_CONE[0][0], 400, -30, 30, -40, TT_FLOOR))


def tail_fairing():
    """Fairing from the spine up into the turret front."""
    secs = [superellipse_wire(x, hw, top, bot, n) for x, hw, top, bot, n in TT_FAIRING]
    return wp(cq.Solid.makeLoft(secs, ruled=False))


def tail_turret():
    """Type E turret: plan = a circle round the pivot (it turns), side = rounded rear-top; sits on
    the tail cone floor."""
    plan = cyl((TT_PIVOT, 0, TT_FLOOR - 1), 2 * TT_HW, TT_TOP - TT_FLOOR + 2, "z")
    r = TT_TOP_R
    side = (W("XZ").moveTo(TT_PIVOT - TT_HW - 1, TT_FLOOR).lineTo(TT_REAR + 1, TT_FLOOR)
            .lineTo(TT_REAR + 1, TT_TOP - r).threePointArc((TT_REAR - r * (1 - 0.7071) + 0.6, TT_TOP - r * (1 - 0.7071)),
                                                       (TT_REAR - r + 1, TT_TOP))
            .lineTo(TT_PIVOT - TT_HW - 1, TT_TOP).close().extrude(30, both=True))
    t = plan.intersect(side)
    t = t.faces(">Z").edges().fillet(TT_TOP_FILLET)   # domed top all round (photos)
    t = t.cut(gun_slot((TT_REAR - 1.5, 0, TT_GUN_Z), +1))
    t = t.cut(snap_socket(TT_PIVOT, 0, TT_FLOOR))         # snaps over the boss and turns on it
    return t


# ============================================================
# WINGS
# ============================================================
def flat_bottom_section(tc, chord, n=40, ramp=None):
    """NACA 230xx rotated so the underside is flat from max depth to the TE.

    Returns (nose_pts, flat_start, te_lower, te_upper) in local (x, z),
    floor at z = 0, leading edge near x = 0.
    """
    m, k1 = 0.2025, 15.957
    up, lo = [], []
    for i in range(n + 1):
        x = (1 - math.cos(math.pi * i / n)) / 2
        yt = 5 * tc * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x**2
                       + 0.2843 * x**3 - 0.1036 * x**4) + x * (WING_TE / 2) / chord
        if x < m:
            yc = k1 / 6 * (x**3 - 3 * m * x**2 + m**2 * (3 - m) * x)
            dyc = k1 / 6 * (3 * x**2 - 6 * m * x + m**2 * (3 - m))
        else:
            yc, dyc = k1 * m**3 / 6 * (1 - x), -k1 * m**3 / 6
        th = math.atan(dyc)
        up.append(((x - yt * math.sin(th)) * chord, (yc + yt * math.cos(th)) * chord))
        lo.append(((x + yt * math.sin(th)) * chord, (yc - yt * math.cos(th)) * chord))
    # rotate so the line from the lower surface at WING_FLAT_FROM to the TE is
    # horizontal, then flatten the underside onto it: prints flat, no supports
    k = min(range(1, len(lo) - 1), key=lambda i: abs(lo[i][0] / chord - WING_FLAT_FROM))
    xt, zt = lo[-1]
    a = -math.atan2(zt - lo[k][1], xt - lo[k][0])
    ca, sa = math.cos(a), math.sin(a)

    def rot(p):
        x, z = p[0] - xt, p[1] - zt
        return (xt + x * ca - z * sa, x * sa + z * ca)
    up = [rot(p) for p in up]
    lo = [(x, max(z, 0.0)) for x, z in (rot(p) for p in lo[:k + 1])]
    lo[-1] = (lo[-1][0], 0.0)
    if ramp is not None:
        # fill under the nose so the underside is nowhere flatter than `ramp` degrees: a part
        # printed flat would otherwise hang its leading edge over a ~7 degree slope
        xl, zl = lo[0]
        t = math.tan(math.radians(ramp))
        lo = [lo[0]] + [(x, min(z, max(0.0, zl - (x - xl) * t))) for x, z in lo[1:]]
        k0 = next(i for i, (_, z) in enumerate(lo) if z <= 0.0)
        lo = lo[:k0] + [(xl + zl / t, 0.0)] if lo[k0][0] > xl + zl / t else lo[:k0 + 1]
    nose = list(reversed(up)) + lo[1:]
    return nose, lo[-1], (xt, 0.0), up[-1]


def section_wire(tc, chord, place, ramp=None):
    nose, flat0, te_lo, te_up = flat_bottom_section(tc, chord, ramp=ramp)
    pts = [place(*p) for p in nose]
    e1 = cq.Edge.makeSpline(pts)
    e2 = cq.Edge.makeLine(place(*flat0), place(*te_lo))
    e3 = cq.Edge.makeLine(place(*te_lo), place(*te_up))
    return cq.Wire.assembleEdges([e1, e2, e3])


def panel(stations, z_floor=None, ramp=None):
    """stations: (y_local, x_le, chord, tc), flat underside at z_floor. ramp: see
    flat_bottom_section."""
    zf = Z_FLOOR if z_floor is None else z_floor
    wires = [section_wire(tc, c, lambda px, pz, x=x, y=y: V(x + px, y, zf + pz), ramp)
             for y, x, c, tc in stations]
    solid = cq.Solid.makeLoft(wires, ruled=True)
    if solid.Volume() < 0:                       # loft came out inside-out
        solid = cq.Solid.makeLoft(list(reversed(wires)), ruled=True)
    return wp(solid)


def outer_planform(y_local):
    """Planform/thickness of the outer panel at a local (unrotated) span."""
    cd = math.cos(math.radians(DIHEDRAL))
    yp = WING_JOINT_Y + (y_local - WING_JOINT_Y) * cd
    seg = PLANFORM[OUTER_SEG:]
    if yp < WING_JOINT_Y:            # extrapolate the outer leading edge inward
        a, b = PLANFORM[OUTER_SEG], PLANFORM[OUTER_SEG + 1]
        t = (yp - a[0]) / (b[0] - a[0])
        _, x, c = (0, a[1] + t * (b[1] - a[1]), a[2] + t * (b[2] - a[2]))
    else:
        _, x, c = interp(seg, yp)
    return x, c, interp(TC_OUTER, max(yp, WING_JOINT_Y))[1]


def wing_parts(side):
    """Inner panel, outer panel and the root tongue for one side (side=+1 stbd)."""
    cd = math.cos(math.radians(DIHEDRAL))
    # inner panel: built to y=+90 then trimmed at the joint bisector
    st_in = []
    for y in (WING_ROOT_Y - 4, PLANFORM[1][0], WING_JOINT_Y + 5):  # root trimmed to fuselage
        _, x, c = interp(PLANFORM, y)
        st_in.append((y, x, c, TC_INNER))
    inner = panel(st_in)

    st_out = []
    for yp in [WING_JOINT_Y - 5] + [p[0] for p in PLANFORM[OUTER_SEG + 1:]]:
        yl = WING_JOINT_Y + (yp - WING_JOINT_Y) / cd
        x, c, tc = outer_planform(yl)
        st_out.append((yl, x, c, tc))
    outer = panel(st_out)

    # inner/outer joint: flat faces at the dihedral bisector and a printed connector key
    # (flat ends let both panels print standing on end)
    fs, fe, z0, z1, depth = JOINT_TONGUE
    x, c, _ = outer_planform(WING_JOINT_Y)
    slot = box(x + fs * c - KEY_FIT, x + fe * c + KEY_FIT,
               WING_JOINT_Y - depth - KEY_END_GAP, WING_JOINT_Y + depth + KEY_END_GAP,
               Z_FLOOR + z0 - KEY_FIT, Z_FLOOR + z1 + KEY_FIT)
    KEY_COUNTS["key_wing"] = ((2 * depth, round((fe - fs) * c, 1), z1 - z0), 2)
    pivot = ((0, WING_JOINT_Y, Z_FLOOR), (1, WING_JOINT_Y, Z_FLOOR))
    slot = slot.rotate(*pivot, DIHEDRAL / 2)
    outer = outer.rotate(*pivot, DIHEDRAL)
    half = box(-100, 400, WING_JOINT_Y, WING_JOINT_Y + 300, Z_FLOOR - 50, Z_FLOOR + 50)
    half = half.rotate(*pivot, DIHEDRAL / 2)
    inner = inner.cut(half).cut(slot)
    outer = outer.intersect(half).cut(slot)

    # root tongue into the fuselage
    tx0, tx1 = ROOT_TONGUE[side]
    reach = WING_ROOT_Y - WALL - 0.4           # stops short of the far wall
    z0, z1 = Z_FLOOR + ROOT_TONGUE_Z[0], Z_FLOOR + ROOT_TONGUE_Z[1]
    root_tongue = box(tx0, tx1, -reach, WING_ROOT_Y + 10, z0, z1)
    root_pocket = box(tx0 - FIT, tx1 + FIT, -reach - 0.5, WING_ROOT_Y + 10, z0 - FIT, z1 + FIT)

    # pitch the whole wing to the rigged incidence
    ax, d = pitch_axis(), -wing_pitch()
    inner, outer = inner.rotate(*ax, d), outer.rotate(*ax, d)
    root_tongue, root_pocket = root_tongue.rotate(*ax, d), root_pocket.rotate(*ax, d)
    inner = inner.cut(fuselage_solid()).union(root_tongue)

    if side < 0:
        inner, outer = inner.mirror("XZ"), outer.mirror("XZ")
        root_pocket = root_pocket.mirror("XZ")
    return inner, outer, root_pocket


def pitch_axis():
    return (WING_PITCH_X, 0, Z_FLOOR), (WING_PITCH_X, 1, Z_FLOOR)


def wing_pitch():
    """Nose-down rotation (deg) that brings the root chord to WING_INCIDENCE.

    Flattening the underside tilts the chord nose-up relative to the flat."""
    _, _, c = interp(PLANFORM, WING_ROOT_Y)
    nose, _, te_lo, te_up = flat_bottom_section(TC_INNER, c)
    le = min(nose, key=lambda p: p[0])
    te = ((te_lo[0] + te_up[0]) / 2, (te_lo[1] + te_up[1]) / 2)
    return math.degrees(math.atan2(le[1] - te[1], te[0] - le[0])) - WING_INCIDENCE


def wing_split(side, slot_top=None):
    """(tip_zone, key_slot) in world coordinates for the outer panel's mid joint: a flat cut square
    to the outer panel's span at WING_SPLIT_Y, and one flexing key across it. slot_top (above the
    floor) makes the slot that tall: the roundel's notch."""
    cd = math.cos(math.radians(DIHEDRAL))
    yl = WING_JOINT_Y + (WING_SPLIT_Y - WING_JOINT_Y) / cd
    x, c, _ = outer_planform(yl)
    fs, fe, z0, z1, depth = WING_SPLIT_KEY
    slot = box(x + fs * c - WING_SPLIT_FIT, x + fe * c + WING_SPLIT_FIT, yl - depth - KEY_END_GAP, yl + depth + KEY_END_GAP,
               Z_FLOOR + z0 - WING_SPLIT_FIT, Z_FLOOR + (slot_top if slot_top else z1) + WING_SPLIT_FIT)
    KEY_COUNTS["key_wing_split"] = ((2 * depth, round((fe - fs) * c, 1), z1 - z0), 2)
    zone = box(-100, 400, yl, yl + 300, Z_FLOOR - 50, Z_FLOOR + 50)
    pivot = ((0, WING_JOINT_Y, Z_FLOOR), (1, WING_JOINT_Y, Z_FLOOR))
    ax, d = pitch_axis(), -wing_pitch()
    zone, slot = [w.rotate(*pivot, DIHEDRAL).rotate(*ax, d) for w in (zone, slot)]
    if side < 0:
        zone, slot = zone.mirror("XZ"), slot.mirror("XZ")
    return zone, slot


# ============================================================
# NACELLES AND PROPS
# ============================================================
def gear_bath(y, zc):
    secs = [superellipse_wire(x, hw, zc, bot, 4.0) for x, bot, hw in GEAR_BATH]
    return wp(cq.Solid.makeLoft(secs, ruled=True)).translate((0, y, 0))


def nacelle_body(zc, x0, length):
    r = NACELLE_W / 2
    body = revolve_profile([(x0 + f * length, k * r) for f, k in NACELLE_PROFILE])
    m = cq.Matrix([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, NACELLE_H / NACELLE_W, 0]])
    body = wp(body.val().transformGeometry(m))
    rad_pts = [(0.0, 0.25), (0.15, 0.85), (0.5, 1.0), (0.85, 0.85), (1.0, 0.2)]
    rad = (revolve_profile([(x0 + RADIATOR_X + f * RADIATOR_LEN, k * RADIATOR_R)
                            for f, k in rad_pts])
           .translate((0, 0, -NACELLE_H / 2 + RADIATOR_R * 0.55)))
    return body.union(rad).translate((0, 0, zc))


def nac_frame(w, index, side):
    """From the wing's build frame (starboard, before dihedral and pitch: the panel's flat underside
    at Z_FLOOR) to the world, as wing_parts moves its panels."""
    if index == 1:
        w = w.rotate((0, WING_JOINT_Y, Z_FLOOR), (1, WING_JOINT_Y, Z_FLOOR), DIHEDRAL)
    w = w.rotate(*pitch_axis(), -wing_pitch())
    return w if side > 0 else w.mirror("XZ")


def nac_local(index):
    """(y, x_cut) of a nacelle in the wing's build frame: its centre span, and the most forward
    point of the leading edge across its width (the nose's back face)."""
    yc = NACELLES[index][0]
    hw = NACELLE_W / 2
    if index == 0:
        les = [interp(PLANFORM, y)[1] for y in np.linspace(yc - hw, yc + hw, 9)]
        return yc, min(les)
    yl = WING_JOINT_Y + (yc - WING_JOINT_Y) / math.cos(math.radians(DIHEDRAL))
    return yl, min(outer_planform(y)[0] for y in np.linspace(yl - hw, yl + hw, 9))


def nac_dovetail(index, x0, x1, grow=0.0, below=0.3):
    """Six-sided rail along x on the wing underside (build frame), centred on the nacelle: 45 deg
    sides out to the widest point at mid-height, then in to the top. Carried on `below` under the
    underside; grow moves every face out by that much (the slot's clearance)."""
    w, u, h = NAC_RAIL
    assert abs(2 * u - h) < 1e-9, "45 deg sides: undercut is half the height"
    yl, _ = nac_local(index)
    g = grow * math.sqrt(2.0)                            # horizontal shift of a 45 deg face
    zb, zm, zt = Z_FLOOR - below, Z_FLOOR + u, Z_FLOOR + h + grow
    hwb, hwm, hwt = w / 2 - below + g, w / 2 + u + g, w / 2 - grow + g
    pts = [(yl - hwb, zb), (yl + hwb, zb), (yl + hwm, zm), (yl + hwt, zt), (yl - hwt, zt), (yl - hwm, zm)]
    return W("YZ").polyline(pts).close().extrude(x1 - x0).translate((x0, 0, 0))


def nacelle_regions(index, side):
    """(lower, upper) regions in the world: lower is the slide-on nacelle (ahead of the leading edge,
    or below the underside, with FIT clear of the wing), upper goes with the wing."""
    _, xc = nac_local(index)
    lower = box(-200, xc - FIT, -400, 400, -200, 200).union(box(-200, 600, -400, 400, -200, Z_FLOOR - FIT))
    upper = box(xc, 600, -400, 400, Z_FLOOR, 200)
    return nac_frame(lower, index, side), nac_frame(upper, index, side)


def nacelle_rail(index, side):
    _, xc = nac_local(index)
    return nac_frame(nac_dovetail(index, xc - FIT - 0.5, xc + NAC_RAIL_LEN[index]), index, side)


def nacelle_rail_slot(index, side):
    """The rail's slot in the wing (and the nacelle top printed with it): open at the front, on the
    underside, KEY_END_GAP past the rail's end."""
    _, xc = nac_local(index)
    s = nac_dovetail(index, xc - 3.0, xc + NAC_RAIL_LEN[index] + KEY_END_GAP, grow=NAC_RAIL_FIT, below=2.0)
    return nac_frame(s, index, side)


SLOT_SUPPORT_START = 4.0     # mm aft of the slot's mouth (the wing's front face)
SLOT_SUPPORT_GROW = 0.4      # mm round the slot: takes in the overhang just above its upper faces. 0.8, and
                             # carried 2 mm past the underside, it also took in the nacelle pad's edge
                             # (always fine unsupported) and stood 50 mm support towers on the bed


def support_enforcers():
    """{part: [world-frame solids]}: support enforcer volumes, the only places a part gets support.
    The wings print on end, so the nacelle rail slot lies on its side and its upper faces overhang;
    they printed rough (joint tests 2 and 3). The user asked for support there only (2026-12-09)."""
    out = {}
    for side, tag in ((1, "stbd"), (-1, "port")):
        for i in range(len(NACELLES)):
            _, xc = nac_local(i)
            # from 4 mm aft of the mouth: under the first few mm of slot there is no wing (only the
            # leading-edge nose), and Bambu dropped a 50 mm support tower from there to the bed
            e = nac_dovetail(i, xc + SLOT_SUPPORT_START, xc + NAC_RAIL_LEN[i] + KEY_END_GAP + SLOT_SUPPORT_GROW,
                             grow=NAC_RAIL_FIT + SLOT_SUPPORT_GROW, below=0.0)
            # the outer nacelle's slot ends up in wing_mid when build() splits the outer panel
            out.setdefault(f"wing_inner_{tag}" if i == 0 else f"wing_mid_{tag}", []).append(nac_frame(e, i, side))
    return out


def bowtie(L, neck, end, t, grow=0.0):
    """Bow-tie key outline across a split (length L along the plan x, widths along y), t thick in z,
    centred on the origin; grow widens it all round and thickens it (both faces)."""
    pts = [(-L / 2 - grow, -end / 2 - grow), (0, -neck / 2 - grow), (L / 2 + grow, -end / 2 - grow),
           (L / 2 + grow, end / 2 + grow), (0, neck / 2 + grow), (-L / 2 - grow, end / 2 + grow)]
    return W("XY").polyline(pts).close().extrude(t + 2 * grow).translate((0, 0, -t / 2 - grow))


def bowtie_key(L, neck, end, t):
    """The printed key, lying flat, its top edges eased."""
    k = bowtie(L, neck, end, t).translate((0, 0, t / 2))
    try:
        k = k.faces(">Z").edges().chamfer(0.3)
    except Exception:
        pass
    return k


def nose_bowtie_pocket(index, side):
    """Pocket for the nose key in the back face of the nose (the face that stops on the leading
    edge): across the halves' split, open aft, BOWTIE_FIT round it and 0.3 deeper."""
    L, neck, end, t = BOWTIE_NAC
    yl, xc = nac_local(index)
    d = t + 0.3                                               # pocket depth (forward)
    p = bowtie(L, neck, end, d + 1.0, grow=BOWTIE_FIT)        # 1 mm past the face: open aft
    p = p.rotate((0, 0, 0), (0, 0, 1), 90).rotate((0, 0, 0), (0, 1, 0), 90)   # L along y, t along x
    x_mid = xc - FIT - d + (d + 1.0) / 2
    return nac_frame(p.translate((x_mid, yl, Z_FLOOR + BOWTIE_NAC_Z)), index, side)


def wing_underside(wing_panel, x, y):
    probe = wing_panel.intersect(box(x - 0.05, x + 0.05, y - 0.05, y + 0.05, -100, 100))
    return probe.val().BoundingBox().zmin


def nacelle_tail(index, side, wing_panel):
    """Lower nacelle fairing carried on under the wing to the trailing edge (Revell side view,
    photos): starts inside the nacelle body and tapers to a point under the trailing edge."""
    yc, zc, x0, length = NACELLES[index]
    y = yc * side
    s = abs(y)
    if s < WING_JOINT_Y:
        _, le, c = interp(PLANFORM, s)
    else:
        le, c, _ = outer_planform(s)
    te = le + c - 1.0
    xa = x0 + NACELLE_TAIL_FROM[index] * length
    depth0, hw0 = NACELLE_TAIL_START[index]
    secs = []
    for f in np.linspace(0, 1, 6):
        x = xa + f * (te - xa)
        wb = wing_underside(wing_panel, x, y)
        hw = 1.5 + (hw0 - 1.5) * (1 - f) ** 0.7       # broad "boat" tail, blunt end
        dp = 1.0 + (depth0 - 1.0) * (1 - f) ** 1.0
        secs.append(superellipse_wire(x, hw, wb + 1.5, wb - dp, 2.6))
    return wp(cq.Solid.makeLoft(secs, ruled=False)).translate((0, y, 0))


def nacelle_parts(index, side, wing_panel):
    yc, zc, x0, length = NACELLES[index]
    body = nacelle_body(zc, x0, length).translate((0, yc * side, 0))
    if index == 0:   # undercarriage housing under the inner nacelles
        body = body.union(gear_bath(yc * side, zc))
    body = body.union(nacelle_tail(index, side, wing_panel))   # lower fairing back to the trailing edge
    if index == 0:   # socket for the wheels-up insert (stand display)
        px, py, pd = WHEEL_UP_PLUG
        zb = nacelle_bottom(0, WHEEL_UP_X)
        body = body.cut(box(WHEEL_UP_X - px / 2 - FIT, WHEEL_UP_X + px / 2 + FIT,
                            yc * side - py / 2 - FIT, yc * side + py / 2 + FIT, zb - 1, zb + pd + 0.3))
    if index == 0:   # main undercarriage socket
        body = body.cut(gear_socket(MAIN_AXLE_X, yc * side, nacelle_bottom(0, MAIN_AXLE_X),
                                    MAIN_LEG, MAIN_PLUG, MAIN_WHEEL_W))
    # exhaust slots on both sides, and the radiator intake
    for face in (1, -1):
        if EXHAUST_SEPARATE:
            body = body.cut(exhaust_bank(index, side, face, slot=True))
    d, hw, zlo, zhi = RAD_INTAKE
    zr = zc - NACELLE_H / 2 + RADIATOR_R * 0.55
    xr = x0 + RADIATOR_X
    Y = yc * side
    body = body.cut(box(xr - 1.5, xr + d, Y - hw, Y + hw, zr - zlo, zr + zhi))
    for vy in RAD_VANES:
        for sg in (1, -1):
            body = body.union(box(xr + 1.2, xr + d + 0.1, Y + sg * vy - RAD_VANE_T / 2,
                                  Y + sg * vy + RAD_VANE_T / 2, zr - zlo, zr + zhi)
                              .intersect(nacelle_body(zc, x0, length).translate((0, Y, 0))))
    # prop boss: neck and head on the nose, slotted so it springs (the prop pushes on over the head)
    body = body.union(prop_boss(x0, yc * side, zc)).cut(prop_boss_slot(x0, yc * side, zc))
    # split at the wing underside (nacelle_regions): the top goes with the wing, the rest slides on
    y = yc * side
    lower, upper = nacelle_regions(index, side)
    top = body.intersect(upper)
    low = body.intersect(lower).union(nacelle_rail(index, side)).cut(nose_bowtie_pocket(index, side))
    key = ("bowtie", BOWTIE_NAC)
    KEY_COUNTS["key_nacelle_nose"] = (key, KEY_COUNTS.get("key_nacelle_nose", (key, 0))[1] + 1)
    inboard = box(-10, 400, y - 50, y, -80, 80) if side > 0 else box(-10, 400, y, y + 50, -80, 80)
    outboard = box(-10, 400, y, y + 50, -80, 80) if side > 0 else box(-10, 400, y - 50, y, -80, 80)
    return low.intersect(inboard), low.intersect(outboard), top


def nacelle_halfwidth(index, x):
    _, _, x0, length = NACELLES[index]
    _, k = interp(NACELLE_PROFILE, (x - x0) / length)
    return k * NACELLE_W / 2


def exhaust_bank(index, side, face, slot=False, wing=None):
    """Bar of six stacks on one side of a nacelle (face=+1 is the +y side).
    slot=True returns the socket to cut instead (with FIT)."""
    yc, zc, x0, _ = NACELLES[index]
    Y = yc * side
    xs, xe = x0 + EXH_X0, x0 + EXH_X0 + EXH_LEN
    ws = [nacelle_halfwidth(index, x) for x in np.linspace(xs, xe, 12)]
    y_in, y_out = min(ws) - EXH_DEPTH, max(ws) + EXH_PROUD
    zm = zc + EXH_Z
    f = FIT if slot else 0.0
    y0, y1 = (y_in - (0.3 if slot else 0)), (y_out + 2 if slot else y_out)
    h = EXH_H + 2 * f
    a0, a1 = Y + face * y0, Y + face * y1
    lo, hi = min(a0, a1), max(a0, a1)
    bar = box(xs + h / 2 - f, xe - h / 2 + f, lo, hi, zm - h / 2, zm + h / 2)
    for xx in (xs + h / 2 - f, xe - h / 2 + f):
        bar = bar.union(cyl((xx, lo, zm), h, hi - lo, "y"))
    if slot:
        return bar
    # flame-damper shroud: a tube along the bar, rounded front, tapered tail. Built and joined
    # with mesh booleans (OCC's tessellation of it wasn't watertight); returns a mesh.
    import manifold3d as mf
    r = EXH_SHROUD_D / 2
    yt = Y + face * (y_out + r - 0.6)
    L = EXH_LEN - r - 5.0
    tube = mf.Manifold.cylinder(L, r, r, 48).rotate([0, 90, 0]).translate([xs + r, yt, zm])
    tail = mf.Manifold.cylinder(5.0, r, 0.7, 48).rotate([0, 90, 0]).translate([xs + r + L, yt, zm])
    nose = mf.Manifold.sphere(r, 48).translate([xs + r, yt, zm])
    part = K.to_manifold(mesh(bar)) + tube + tail + nose
    if wing is not None:                       # whole part stops where it meets the wing
        for wpnl in wing:
            W_ = K.to_manifold(mesh(wpnl))
            part = part - W_ - W_.translate([-FIT, 0, 0])
    import trimesh
    V_, F_ = K.mesh_of(K.largest_piece(part)[0])
    return trimesh.Trimesh(V_, F_)
    pitch = EXH_LEN / max(EXH_STUBS, 1)
    for k in range(EXH_STUBS):   # (none: kept for reference)
        xk = xs + (k + 0.5) * pitch
        yb = Y + face * (y_out - 0.05)
        yt = Y + face * (y_out + 1.4)
        def rect(x, y, w, hh):
            pts = [V(x - w / 2, y, zm - hh / 2), V(x + w / 2, y, zm - hh / 2),
                   V(x + w / 2, y, zm + hh / 2), V(x - w / 2, y, zm + hh / 2)]
            return cq.Wire.makePolygon(pts, close=True)
        stub = wp(cq.Solid.makeLoft([rect(xk, yb, 1.8, 2.0), rect(xk + 0.7, yt, 2.3, 2.5)], ruled=True))
        outlet = box(xk + 0.7 - 0.5, xk + 0.7 + 0.5, min(yt, yt - face * 0.6), max(yt, yt - face * 0.6),
                     zm - 0.8, zm + 0.8)
        bar = bar.union(stub).cut(outlet)
    return bar


def astrodome():
    x, r = ASTRODOME
    _, _, top, _, _ = interp(FUSE_STATIONS, x)
    skirt = cyl((x, 0, top - 0.3), 2 * r, 0.7, "z")
    dome = (wp(cq.Solid.makeSphere(r, V(x, 0, top + 0.4)))
            .intersect(box(x - 10, x + 10, -10, 10, top + 0.4, top + 10)))
    plug = cyl((x, 0, top - 1.9), 2 * (r - 0.8) - 2 * FIT, 2.6, "z")   # overlaps the dome: one solid
    # skirt conforms to the curved roof (only the plug goes below the surface)
    return skirt.union(dome).cut(fuselage_solid()).union(plug)


def astrodome_dome():
    """The astrodome printed on the rear roof glazing (2026-11-11; it was a separate plug-in from
    before the glazing became its own part): skirt and dome, sunk 0.3 into the glazing so they join."""
    x, r = ASTRODOME
    _, _, top, _, _ = interp(FUSE_STATIONS, x)
    skirt = cyl((x, 0, top - 0.6), 2 * r, 1.0, "z")
    dome = (wp(cq.Solid.makeSphere(r, V(x, 0, top + 0.4)))
            .intersect(box(x - 10, x + 10, -10, 10, top + 0.4, top + 10)))
    return skirt.union(dome).cut(fuselage_solid(offset=0.3, x0=x - 10, x1=x + 10))


def astrodome_socket():
    x, r = ASTRODOME
    _, _, top, _, _ = interp(FUSE_STATIONS, x)
    return cyl((x, 0, top - 1.9), 2 * (r - 0.8), 3.0, "z")


def df_loop_fairing():
    """D/F loop housing: a teardrop (round nose forward, pointed tail) on a short mast."""
    x0, L, w, d = DF_LOOP
    f, mx, mw = DF_MAST
    xm = x0 + f * L
    _, _, top, _, _ = interp(FUSE_STATIONS, xm)
    zc = top + DF_TOP - d / 2
    tear = revolve_profile([(x0 + a * L, k * d / 2) for a, k in DF_PROFILE])
    tear = wp(tear.val().transformGeometry(cq.Matrix([[1, 0, 0, 0], [0, w / d, 0, 0], [0, 0, 1, 0]])))
    tear = tear.translate((0, 0, zc))
    mast = box(xm - mx / 2, xm + mx / 2, -mw / 2, mw / 2, top - 0.5, zc)
    return tear.union(mast)


DF_PLUG = (4.0, 3.0)         # plug under the D/F mast: length (x), depth; width = housing width


def df_plug(grow=0.0):
    """Plug under the D/F mast, flush with the roof (or its socket, grown)."""
    x0, L, w, d = DF_LOOP
    xm = x0 + DF_MAST[0] * L
    pl, pd = DF_PLUG
    _, _, top, _, _ = interp(FUSE_STATIONS, xm)
    b = box(xm - pl / 2 - grow, xm + pl / 2 + grow, -w / 2 - 0.1 - grow, w / 2 + 0.1 + grow,
            top - pd - (KEY_END_GAP if grow else 0.0), top + 3.0)
    return b


def df_loop_part():
    """The D/F loop as its own black part: housing, mast and plug (pops into the roof).
    Mesh booleans: OCC returns nothing for the plug cut flush to the fuselage loft."""
    import trimesh
    M = lambda w: K.to_manifold(mesh(w))
    man = M(df_loop_fairing()) + (M(df_plug()) ^ M(fuselage_solid()))
    V, F = K.mesh_of(man)
    return trimesh.Trimesh(V, F)


def propeller():
    """Prop on its own axis: X = thrust axis, backplate at x = 0 facing +x."""
    sp = revolve_profile([(-SPINNER_LEN, 0.6), (-SPINNER_LEN * 0.7, SPINNER_R * 0.62),
                          (-SPINNER_LEN * 0.35, SPINNER_R * 0.9), (0.0, SPINNER_R)])
    back = cyl((0, 0, 0), 2 * SPINNER_R, -1.0, "x").translate((1.0, 0, 0))
    hub = sp.union(back)
    R = PROP_D / 2
    # blade outline in its own plane (r along +Z, chord along Y)
    outline = [(-BLADE_ROOT_W / 2, 3.0), (-BLADE_MAX_W / 2, R * 0.45),
               (-BLADE_TIP_W / 2, R * 0.92), (0, R), (BLADE_TIP_W / 2, R * 0.92),
               (BLADE_MAX_W / 2, R * 0.45), (BLADE_ROOT_W / 2, 3.0)]
    blade = (W("YZ").workplane(offset=-BLADE_T + 1.0)
             .moveTo(*outline[0]).spline(outline[1:], includeCurrent=True).close()
             .extrude(BLADE_T))
    prop = hub
    for i in range(3):
        prop = prop.union(blade.rotate((0, 0, 0), (1, 0, 0), 120 * i))
    # back of the hub: a lip (opening round the boss's neck) and a cavity for its head, with a 45 deg
    # roof so it prints back-down without support
    b = PROP_BOSS
    lip0 = 1.0 - b["lip_t"]
    cav_len = 2 * b["gap"] + b["head_l"]
    prop = prop.cut(cyl((1.1, 0, 0), 2 * b["lip_r"], -(1.1 - lip0 + 0.05), "x"))
    lead = (W("YZ").circle(b["lip_r"] + 0.4).workplane(offset=-0.4).circle(b["lip_r"]).loft()
            .translate((1.0, 0, 0)))                    # lead-in: the lip rides up over the head
    prop = prop.cut(lead)
    cav = cyl((lip0, 0, 0), 2 * b["cav_r"], -cav_len, "x")
    roof = (W("YZ").circle(b["cav_r"]).workplane(offset=-b["cav_r"]).circle(0.05).loft()
            .translate((lip0 - cav_len, 0, 0)))
    return prop.cut(cav).cut(roof)


def prop_boss(x0, y, zc):
    """Mushroom boss on the nacelle nose: neck from the nose to the prop's lip, head inside the
    spinner. Global x: the prop's back face is at x0 - PROP_GAP."""
    b = PROP_BOSS
    x_lip = x0 - PROP_GAP - b["lip_t"]                 # front face of the prop's lip
    x_neck = x_lip - b["gap"]
    neck = cyl((x0 + 1.0, y, zc), 2 * b["neck_r"], -(x0 + 1.0 - x_neck), "x")
    head = (cyl((x_neck, y, zc), 2 * b["head_r"], -b["head_l"], "x")
            .faces("<X").edges().chamfer(0.5))
    return neck.union(head)


def prop_boss_slot(x0, y, zc):
    """Horizontal slot through the boss's head and neck and on into the nose: two prongs (each the
    two nacelle halves together) that squeeze in as the prop's lip rides over the head."""
    b = PROP_BOSS
    w, r = b["slot_w"], b["head_r"] + 1.0
    return box(x0 - PROP_GAP - b["lip_t"] - b["gap"] - b["head_l"] - 1.0, x0 + b["slot_depth"],
               y - r, y + r, zc - w / 2, zc + w / 2)


def prop_shaft(x0, y, zc):
    """Shaft along +x from the prop to the captive flange inside the nacelle."""
    f = cyl((x0 + 5.4, y, zc), FLANGE_D, FLANGE_T, "x")
    sh = cyl((x0 - 0.2, y, zc), SHAFT_D, 5.6, "x")
    col = cyl((x0 - 1.0, y, zc), COLLAR_D, COLLAR_T, "x")
    hx = (W("YZ").polygon(6, HEX_AF / math.cos(math.pi / 6)).extrude(HEX_LEN)
          .translate((x0 - 1.0 - HEX_LEN, y, zc)))
    return f.union(sh).union(col).union(hx)


def axle_pin(start, axis, sign, length, head=True):
    """Printed pin from `start` along sign*axis; optional head outside the start."""
    p = cyl(start, PIN_D, sign * length, axis)
    if head:
        q = list(start)
        q["xyz".index(axis)] -= sign * PIN_HEAD[1]
        p = p.union(cyl(q, PIN_HEAD[0], sign * PIN_HEAD[1], axis))
    return p


# ============================================================
# TAIL
# ============================================================
def tailplane():
    y_tip = FIN_Y - FIN_T / 2 + FIN_POCKET
    st = [(-y_tip, TAIL_TIP[0], TAIL_TIP[1], TAIL_TC), (0.0, TAIL_ROOT[0], TAIL_ROOT[1], TAIL_TC),
          (y_tip, TAIL_TIP[0], TAIL_TIP[1], TAIL_TC)]
    return panel(st[:2], TAIL_FLOOR, TAIL_NOSE_RAMP).union(panel(st[1:], TAIL_FLOOR, TAIL_NOSE_RAMP))


def tailplane_slot_cuts():
    """The tailplane's own aerofoil, grown by FIT: the halves close round it and keep a solid
    roof above it (a plain box slot broke through the tapering top and left a loose strip)."""
    tp = tailplane().intersect(box(TAIL_ROOT[0] - 5, TAIL_ROOT[0] + TAIL_ROOT[1] + 5, -20, 20, -50, 50))
    return [tp.translate((dx, 0, dz)) for dx, dz in
            ((0, 0), (FIT, 0), (-FIT, 0), (0, FIT), (0, -FIT), (FIT, FIT), (-FIT, FIT))]


def fin(side):
    h = FIN_Z_TOP - FIN_Z_BOTTOM
    f = (W("XZ").center(FIN_X_LE + FIN_CHORD / 2, FIN_Z_BOTTOM + h / 2)
         .rect(FIN_CHORD, h).extrude(FIN_T / 2, both=True)
         .edges("|Y").fillet(FIN_CORNER_R)
         .faces("+Y or -Y").edges().fillet(1.2))
    f = f.translate((0, FIN_Y * side, 0))
    tp = tailplane()
    g = FIN_POCKET_FIT
    for dx, dz in ((0, 0), (g, 0), (-g, 0), (0, g), (0, -g), (g, g), (-g, g), (g, -g), (-g, -g)):
        f = f.cut(tp.translate((dx, 0, dz)))
    # tailplane tip sits in a recess; the dovetail rod runs on into the tailplane
    return f.union(fin_rod(side))


def tail_y_tip():
    return FIN_Y - FIN_T / 2 + FIN_POCKET


def _dovetail(y0, y1, grow=0.0, extra=0.0, below=0.0):
    """Dovetail prism along y between y0 < y1: bottom on the tailplane floor (or `below` under it),
    sides undercut, wider at the top; grow widens the sides and raises the top, extra widens more."""
    h, u, _ = FIN_ROD
    xa, xb = FIN_ROD_X
    w = extra + grow
    pts = [(xa + u - w, TAIL_FLOOR - below), (xb - u + w, TAIL_FLOOR - below),
           (xb + w, TAIL_FLOOR + h + grow), (xa - w, TAIL_FLOOR + h + grow)]
    # bottom edge: carry the side slope down past the floor so the shape stays a dovetail
    if below:
        k = u / h
        pts[0] = (xa + u - w + k * below, TAIL_FLOOR - below)
        pts[1] = (xb - u + w - k * below, TAIL_FLOOR - below)
    return W("XZ").polyline(pts).close().extrude(-(y1 - y0)).translate((0, y0, 0))


def _mirror_y(w, side):
    return w if side > 0 else w.mirror("XZ")


def fin_rod(side):
    """The dovetail rod on the fin's inner face (built for starboard, mirrored for port)."""
    h, u, L = FIN_ROD
    yt = tail_y_tip()
    y_free = yt - L
    rod = _dovetail(y_free, yt + 0.6)                      # into the fin past the pocket floor
    t, tc, tl = FIN_ROD_TOOTH
    yc = y_free + tc
    teeth = _dovetail(yc - tl / 2, yc + tl / 2, extra=t)
    xa, xb = FIN_ROD_X
    xm = (xa + xb) / 2
    hw = (xb - xa) / 2 + t + 0.01
    ramp = (W("XY").polyline([(xm - hw + t, yc - tl / 2), (xm - hw, yc - tl / 6), (xm - hw, yc + tl / 6),
                              (xm - hw + t, yc + tl / 2), (xm + hw - t, yc + tl / 2), (xm + hw, yc + tl / 6),
                              (xm + hw, yc - tl / 6), (xm + hw - t, yc - tl / 2)]).close()
            .extrude(20).translate((0, 0, TAIL_FLOOR - 5)))
    rod = rod.union(teeth.intersect(ramp))
    sw, sl = FIN_ROD_SLIT
    rod = rod.cut(box(xm - sw / 2, xm + sw / 2, y_free - 1, y_free + sl, TAIL_FLOOR - 1, TAIL_FLOOR + h + 1))
    return _mirror_y(rod, side)


def fin_rod_slot(side, fit=None):
    """Slot for the fin rod in a tailplane half: open at the tip and along the underside."""
    fit = FIN_ROD_FIT if fit is None else fit
    _, _, L = FIN_ROD
    yt = tail_y_tip()
    y_free = yt - L
    slot = _dovetail(y_free - KEY_END_GAP, yt + 2.0, grow=fit, below=2.0)
    t, tc, tl = FIN_ROD_TOOTH
    yc = y_free + tc
    slot = slot.union(_dovetail(yc - tl / 2 - fit, yc + tl / 2 + fit, grow=fit, extra=t, below=2.0))
    return _mirror_y(slot, side)


def tail_key_slot():
    """Pocket for the bow-tie key: across the root joint, open on the flat underside."""
    L, neck, end, t = BOWTIE_TAIL
    p = bowtie(L, neck, end, t + 1.0, grow=BOWTIE_FIT).rotate((0, 0, 0), (0, 0, 1), 90)   # L along y
    return p.translate((TAIL_KEY_X, 0, TAIL_FLOOR + (t - 1.0) / 2))       # top at floor + t + fit


def key_slots_fit(points, axis, split, key, width_axis, fit):
    return K.key_slots(points, axis, split, key, width_axis, fit, KEY_END_GAP)


def tail_half(side, rod_fit=None):
    """One tailplane half: root on the centreline, tip in its fin."""
    half = box(TAIL_ROOT[0] - 5, TAIL_ROOT[0] + TAIL_ROOT[1] + 5, 0, 100, -50, 50)
    if side < 0:
        half = half.mirror("XZ")
    KEY_COUNTS["key_tailplane"] = (("bowtie", BOWTIE_TAIL), 1)
    return tailplane().intersect(half).cut(tail_key_slot()).cut(fin_rod_slot(side, rod_fit))


# ============================================================
# LANDING GEAR AND STAND
# ============================================================
def nacelle_bottom(index, x):
    _, zc, x0, length = NACELLES[index]
    _, k = interp(NACELLE_PROFILE, (x - x0) / length)
    z = zc - k * NACELLE_H / 2
    if index == 0 and GEAR_BATH[0][0] <= x <= GEAR_BATH[-1][0]:
        z = min(z, interp(GEAR_BATH, x)[1])
    return z


def plug_gussets(x, yc, z_top, leg, plug, wheel_w, grow=0.0):
    """45 deg ramps from the fork's outer faces up to the plug: the fork halves print on their outer
    faces, and without these the plug (narrower than the fork) hung 4.6 mm over nothing."""
    lx, ly = leg
    py, depth = plug
    y_out = wheel_w / 2 + 0.6 + ly
    h = min(y_out - py / 2, depth)
    out = None
    for s in (1, -1):
        a = py / 2
        pts = [(s * (a - 0.01), -0.2), (s * (y_out + grow), -0.2), (s * (a - 0.01), h + grow * 1.42)]
        g = (W("YZ").polyline(pts).close().extrude(lx + 2 * grow)
             .translate((x - lx / 2 - grow, yc, z_top)))
        out = g if out is None else out.union(g)
    return out


def gear_socket(x, yc, z_top, leg, plug, wheel_w=None):
    """Socket for the gear plug. The plug is split between the two fork halves with a FIT gap
    between them, so in y the socket is sized from the halves pressed together: it squeezes them."""
    lx, _ = leg
    py, depth = plug
    fy = GEAR_PLUG_FIT - FIT / 2
    s = box(x - lx / 2 - GEAR_PLUG_FIT, x + lx / 2 + GEAR_PLUG_FIT, yc - py / 2 - fy, yc + py / 2 + fy,
            z_top - 1, z_top + depth + 0.3)
    return s.union(plug_gussets(x, yc, z_top, leg, plug, wheel_w, grow=FIT)) if wheel_w else s


def wheel_up_insert(side):
    """Black tyre segment that shows below the inner nacelle with the gear up."""
    yc = NACELLES[0][0] * side
    zb = nacelle_bottom(0, WHEEL_UP_X)
    r = MAIN_WHEEL_D / 2
    zc = zb - WHEEL_UP_PROUD + r
    tyre = cyl((WHEEL_UP_X, yc - MAIN_WHEEL_W / 2, zc), MAIN_WHEEL_D, MAIN_WHEEL_W, "y")
    seg = tyre.intersect(box(WHEEL_UP_X - 20, WHEEL_UP_X + 20, yc - 10, yc + 10, zb - 10, zb))
    _, zcn, x0, length = NACELLES[0]
    seg = seg.cut(nacelle_body(zcn, x0, length).translate((0, yc, 0))).cut(gear_bath(yc, zcn))
    px, py, pd = WHEEL_UP_PLUG
    plug = box(WHEEL_UP_X - px / 2, WHEEL_UP_X + px / 2, yc - py / 2, yc + py / 2, zb - 0.1, zb + pd)
    return seg.union(plug)


def leg_profile(x, z_axle, z_top, lx, top_w):
    """Side outline of a gear leg (x, z): a broad taper from the top down to a rounded foot round
    the axle, like the Halifax's oleo leg fairings (photos), not a plain block."""
    from shapely.geometry import Point, box as sbox
    from shapely.ops import unary_union
    top = sbox(x - top_w / 2, z_top - 3.0, x + top_w / 2, z_top - 0.1)
    foot = Point(x, z_axle).buffer(lx / 2, 48)
    return list(unary_union([top, foot]).convex_hull.exterior.coords)[:-1]


def extrude_y(pts, y0, y1):
    return W("XZ").polyline(pts).close().extrude(-(y1 - y0)).translate((0, y0, 0))


def gear_fork(x, yc, z_axle, z_top, wheel_w, leg, plug, hole=True, top_w=None):
    """Two tapered legs either side of the wheel, a cross-bar and a plug (prints flat)."""
    lx, ly = leg
    py, depth = plug
    top_w = top_w or GEAR_TOP_W.get(lx, lx)
    yo = wheel_w / 2 + 0.6 + ly / 2
    x0, x1 = x - lx / 2, x + lx / 2
    bar = (box(x - top_w / 2, x + top_w / 2, yc - yo - ly / 2, yc + yo + ly / 2, z_top - 3.0, z_top - 0.1)
           .edges("|Z").fillet(1.2))
    f = bar
    prof = leg_profile(x, z_axle, z_top, lx, top_w)
    for s in (-1, 1):
        f = f.union(extrude_y(prof, yc + s * yo - ly / 2, yc + s * yo + ly / 2))
    f = f.union(box(x0, x1, yc - py / 2, yc + py / 2, z_top - 0.2, z_top + depth))
    return f.cut(cyl((x, yc - 20, z_axle), AXLE_HOLE_TIGHT, 40, "y")) if hole else f


def gear_fork_halves(x, yc, z_axle, z_top, wheel_w, leg, plug, stub_d):
    """The fork split down the wheel's mid-plane: half A (y < yc) carries the axle stub, which runs
    through the wheel into a gripping hole in half B. Each half prints flat on its outer face; the
    gear socket holds the two together."""
    lx, ly = leg
    f = gear_fork(x, yc, z_axle, z_top, wheel_w, leg, plug, hole=False)
    f = f.union(plug_gussets(x, yc, z_top, leg, plug, wheel_w))
    yo = wheel_w / 2 + 0.6 + ly / 2
    a = f.intersect(box(x - 50, x + 50, yc - 50, yc - FIT / 2, z_axle - 50, z_top + 50))
    b = f.intersect(box(x - 50, x + 50, yc + FIT / 2, yc + 50, z_axle - 50, z_top + 50))
    y0, y1 = yc - yo, yc + yo + ly / 2 - 0.4
    stub = cyl((x, y0, z_axle), stub_d, y1 - y0, "y").faces(">Y").edges().chamfer(0.4)
    a = a.union(stub)
    b = b.cut(cyl((x, yc, z_axle), stub_d + STUB_GRIP, 40, "y"))
    return a, b


def wheel(x, yc, z_axle, d, w, bore=None, flat=None):
    """Tyre with a hub recess on each face. flat=+1 or -1 makes that y face plain and flat (only a
    0.3 mm chamfer against elephant's foot): it prints on the bed with no overhang and faces inboard,
    where the fork leg hides it."""
    t = W("XZ").circle(d / 2).extrude(w / 2, both=True)
    if flat:
        t = t.faces(">Y" if flat < 0 else "<Y").edges().fillet(min(2.5, w / 3))
        t = t.faces(">Y" if flat > 0 else "<Y").edges().chamfer(0.3)
    else:
        t = t.edges().fillet(min(2.5, w / 3))
    for s in (-1, 1):   # hub recess on the shaped face(s)
        if s == flat:
            continue
        t = t.cut(cyl((0, s * (w / 2 + 0.1), 0), d * 0.55, -s * 0.9, "y"))
        t = t.union(cyl((0, s * (w / 2 - 0.8), 0), max(d * 0.22, (bore or AXLE_HOLE_LOOSE) + 2.4), s * 0.5, "y"))
    t = t.cut(cyl((0, -w, 0), bore or AXLE_HOLE_LOOSE, 2 * w, "y"))
    return t.translate((x, yc, z_axle))


def stand_frame():
    """Level-frame numbers shared with colour.py: (support point S, base top z, base centre x)."""
    _, _, _, bot, _ = interp(FUSE_STATIONS, STAND_X)
    return V(STAND_X, 0, bot), bot - STAND_HEIGHT, STAND_X + STAND_BASE_DX


def bezier(p, n=48):
    t = np.linspace(0, 1, n)[:, None]
    p = [np.asarray(q, float) for q in p]
    return ((1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1]
            + 3 * (1 - t) * t ** 2 * p[2] + t ** 3 * p[3])


def stand_blade(foot, top, top_dir):
    """Tapered swept blade in the XZ plane (prints flat on its side), edges rounded."""
    w0, w1, t = STAND_BLADE
    h = top[1] - foot[1]
    spine = bezier([foot, (foot[0], foot[1] + 0.5 * h),
                    (top[0] - top_dir[0] * 0.45 * h, top[1] - top_dir[1] * 0.45 * h), top], 24)
    d = np.gradient(spine, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    nrm = np.c_[-d[:, 1], d[:, 0]]
    w = np.linspace(w0, w1, len(spine))[:, None] / 2
    left, right = spine + nrm * w, spine - nrm * w
    pts = [tuple(p) for p in left] + [tuple(p) for p in right[::-1]]
    blade = (W("XZ").moveTo(*left[0]).spline(pts[1:len(left)], includeCurrent=True)
             .lineTo(*right[-1]).spline(pts[len(left) + 1:], includeCurrent=True).close()
             .extrude(t / 2, both=True))
    return blade.faces(">Y or <Y").edges().fillet(1.5)   # 24-point splines keep this valid


def stand_parts():
    """Swept blade and display plinth, built level then expressed in the model frame."""
    S, base_top, bcx = stand_frame()
    th = math.radians(STAND_PITCH)
    ax = ((STAND_X, 0, S.z), (STAND_X, 1, S.z))
    k = STAND_KEY / 2
    key = box(STAND_X - k, STAND_X + k, -k, k, S.z - 2.5, S.z + STAND_KEY_DEPTH).rotate(*ax, STAND_PITCH)
    top = (S.x - 2.5 * math.sin(th), S.z - 2.5 * math.cos(th))
    foot = (STAND_X + STAND_FOOT_DX, base_top + STAND_BOSS[2])
    tx, ty, td = STAND_TENON
    tenon = box(foot[0] - tx / 2, foot[0] + tx / 2, -ty / 2, ty / 2, foot[1] - td, foot[1] + 1.0)
    # OCC sometimes drops the spline blade from the union; nudge the tip until it holds
    for eps in np.arange(0.0, 1.0, 0.05):
        blade = stand_blade(foot, (top[0] - 0.8 * math.sin(th), top[1] + (0.8 + eps) * math.cos(th)),
                            (math.sin(th), math.cos(th)))
        post = blade.union(tenon).union(key)
        if post.val().isValid() and post.val().Volume() > blade.val().Volume():
            break
    else:
        raise RuntimeError("stand blade union failed")
    # plinth: rounded slab, bevelled underside, rounded top edge, raised boss round the foot
    bl, bw, bt = STAND_BASE
    base = (W("XY").rect(bl, bw).extrude(-bt).edges("|Z").fillet(STAND_BASE_R)
            .edges("<Z").chamfer(STAND_BASE_BEVEL).edges(">Z").fillet(1.5)
            .translate((bcx, 0, base_top)))
    sl, sw, sh = STAND_BOSS
    boss = (W("XY").slot2D(sl, sw).extrude(sh).edges(">Z").fillet(1.0)
            .translate((foot[0], 0, base_top - 0.01)))
    base = base.union(boss)
    base = base.cut(box(foot[0] - tx / 2 - FIT, foot[0] + tx / 2 + FIT, -ty / 2 - FIT, ty / 2 + FIT,
                        foot[1] - td - 0.4, foot[1] + 1))
    base = base.cut(post)                    # the blade's foot seats flush in the boss
    # express in the model frame (model is pitched nose-up STAND_PITCH on the stand)
    return post.rotate(*ax, -STAND_PITCH), base.rotate(*ax, -STAND_PITCH), ax


# ============================================================
# ASSEMBLY + PRINT POSES
# ============================================================
def rot(w, axis, deg):
    a = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    return w.rotate((0, 0, 0), a, deg)


def to_bed(w):
    bb = w.val().BoundingBox()
    return w.translate((-bb.xmin, -bb.ymin, -bb.zmin))


def build():
    parts, poses = {}, {}
    tongues = []
    wings = {}
    for side, tag in ((1, "stbd"), (-1, "port")):
        inner, outer, tongue = wing_parts(side)
        wings[side] = (inner, outer)
        tongues.append(tongue)
        parts[f"wing_inner_{tag}"] = inner
        parts[f"wing_outer_{tag}"] = outer
        unpitch = (lambda w: w.rotate(*pitch_axis(), wing_pitch()))
        pivot_y = WING_JOINT_Y * side
        jp = ((0, pivot_y, Z_FLOOR), (1, pivot_y, Z_FLOOR))
        if WING_POSE == "end":     # stand each panel on its joint face (the bisector plane)
            poses[f"wing_inner_{tag}"] = (lambda w, s=side, jp=jp, u=unpitch:
                                          rot(u(w).rotate(*jp, -DIHEDRAL / 2 * s), "x", -90 * s))
            poses[f"wing_outer_{tag}"] = (lambda w, s=side, jp=jp, u=unpitch:
                                          rot(u(w).rotate(*jp, -DIHEDRAL / 2 * s), "x", 90 * s))
        else:
            poses[f"wing_inner_{tag}"] = unpitch
            poses[f"wing_outer_{tag}"] = (lambda w, s=side, jp=jp, u=unpitch:
                                          u(w).rotate(*jp, -DIHEDRAL * s))
        for i in range(len(NACELLES)):
            pnl = inner.union(outer)          # tongue pocket must stay clear too
            inb, outb, top = nacelle_parts(i, side, pnl)
            wn = f"wing_inner_{tag}" if i == 0 else f"wing_outer_{tag}"
            parts[wn] = parts[wn].union(top).cut(nacelle_rail_slot(i, side))   # nacelle top on the wing
            parts[f"nacelle{i + 1}_{tag}_inboard"] = inb
            parts[f"nacelle{i + 1}_{tag}_outboard"] = outb
            poses[f"nacelle{i + 1}_{tag}_inboard"] = lambda w, s=side: rot(w, "x", -90 * s)
            poses[f"nacelle{i + 1}_{tag}_outboard"] = lambda w, s=side: rot(w, "x", 90 * s)
            yc, zc, x0, _ = NACELLES[i]
            parts[f"prop{i + 1}_{tag}"] = (propeller()
                                          .translate((x0 - PROP_GAP - 1.0, yc * side, zc)))
            poses[f"prop{i + 1}_{tag}"] = lambda w: rot(w, "y", 90)
        yc0 = NACELLES[0][0] * side
        ga, gb = gear_fork_halves(MAIN_AXLE_X, yc0, MAIN_AXLE_Z, nacelle_bottom(0, MAIN_AXLE_X),
                                  MAIN_WHEEL_W, MAIN_LEG, MAIN_PLUG, AXLE_STUB["main"])
        parts[f"main_gear_{tag}_a"], parts[f"main_gear_{tag}_b"] = ga, gb
        poses[f"main_gear_{tag}_a"] = lambda w: rot(w, "x", 90)     # outer face down, stub up
        poses[f"main_gear_{tag}_b"] = lambda w: rot(w, "x", -90)
        # outer panel in two (mid and tip) so neither stands taller than ~105 mm on end; the tip
        # keeps the name wing_outer (it carries the roundel)
        zone, wslot = wing_split(side)
        whole = parts[f"wing_outer_{tag}"]
        parts[f"wing_mid_{tag}"] = whole.cut(zone).cut(wslot)
        parts[f"wing_outer_{tag}"] = whole.intersect(zone).cut(wslot)
        poses[f"wing_mid_{tag}"] = poses[f"wing_outer_{tag}"]          # on the inner/outer joint face
        if WING_POSE == "end":                                        # tip on the new joint face
            poses[f"wing_outer_{tag}"] = (lambda w, s=side, jp=jp, u=unpitch:
                                          rot(u(w).rotate(*jp, -DIHEDRAL * s), "x", 90 * s))
        parts[f"main_wheel_{tag}"] = wheel(MAIN_AXLE_X, yc0, MAIN_AXLE_Z, MAIN_WHEEL_D, MAIN_WHEEL_W,
                                           bore=AXLE_STUB["main"] + STUB_SPIN, flat=-side)
        poses[f"main_wheel_{tag}"] = lambda w, s=side: rot(w, "x", 90 * s)   # flat inboard face down
        parts[f"wheel_up_{tag}"] = wheel_up_insert(side)
        poses[f"wheel_up_{tag}"] = lambda w: rot(w, "x", 90)               # flat side down
        parts[f"fin_{tag}"] = fin(side)
        poses[f"fin_{tag}"] = lambda w, s=side: rot(w, "x", -90 * s)  # outer face down: the pocket and tab
                                                                         # slot open upwards (no bridging)

    fp = fuselage_parts(tongues)
    for k, v in fp.items():
        parts[k] = v
        if k in ("fuselage_nose", "fuselage_front"):
            poses[k] = lambda w: rot(w, "y", 90)      # on end, standing on its rear joint face
        elif k in ("fuselage_rear", "fuselage_tail"):
            poses[k] = lambda w: rot(w, "y", -90)     # on its front joint face
        elif k.startswith("spine_"):
            i = int(k.split("_")[1]) - 1     # on the end chosen for fewest purges (see SPINE_FRONT_DOWN)
            poses[k] = (lambda w: rot(w, "y", -90)) if SPINE_FRONT_DOWN[i] else (lambda w: rot(w, "y", 90))
        elif k == "nose_glazing":
            poses[k] = lambda w: rot(w, "y", 90)      # flat back face down, dome up
        else:
            poses[k] = lambda w: w

    _, _, _, bot_t, _ = interp(FUSE_STATIONS, TAIL_AXLE_X)
    ta, tb = gear_fork_halves(TAIL_AXLE_X, 0, bot_t - TAIL_LEG_DROP, bot_t,
                              TAIL_WHEEL_W, TAIL_LEG, TAIL_PLUG, AXLE_STUB["tail"])
    parts["tail_gear_a"], parts["tail_gear_b"] = ta, tb
    poses["tail_gear_a"] = lambda w: rot(w, "x", 90)
    poses["tail_gear_b"] = lambda w: rot(w, "x", -90)
    parts["tail_wheel"] = wheel(TAIL_AXLE_X, 0, bot_t - TAIL_LEG_DROP, TAIL_WHEEL_D, TAIL_WHEEL_W,
                                bore=AXLE_STUB["tail"] + STUB_SPIN, flat=-1)
    poses["tail_wheel"] = lambda w: rot(w, "x", 90)               # flat (port) face down
    _, _, top_d, _, _ = interp(FUSE_STATIONS, DORSAL_X)
    post, base, sax = stand_parts()
    parts["stand_post"], parts["stand_base"] = post, base
    poses["stand_post"] = lambda w: rot(w.rotate(*sax, STAND_PITCH), "x", 90)
    poses["stand_base"] = lambda w: w.rotate(*sax, STAND_PITCH)

    for side, tag in ((1, "stbd"), (-1, "port")):
        parts[f"tailplane_{tag}"] = tail_half(side)
        poses[f"tailplane_{tag}"] = lambda w, s=side: rot(w, "x", 90 * s)   # on end, root down
    import trimesh
    for i in range(SPINDLE["count"]):
        h = SPINDLE["rib_h"][i] if isinstance(SPINDLE["rib_h"], tuple) else SPINDLE["rib_h"]
        sp = turret_spindle(h, i + 1 if isinstance(SPINDLE["rib_h"], tuple) else 0)
        parts[f"turret_spindle_{i + 1}"] = trimesh.Trimesh(*K.mesh_of(sp))
        poses[f"turret_spindle_{i + 1}"] = lambda w: rot(w, "y", 90)   # on a flat: prongs along the layers
    # printed connector keys (one part per key, so the kit is complete)
    for kname, (key, n) in KEY_COUNTS.items():
        for i in range(n):
            parts[f"{kname}_{i + 1}"] = connector_key(key)
            poses[f"{kname}_{i + 1}"] = lambda w: w
    # D/F loop in two halves down the centreline (2026-11-08): each lies on its flat cut face, so
    # nothing hangs (whole, on its side, the narrow mast floated between housing and plug). The
    # roof socket holds the two plug halves together.
    df = K.to_manifold(df_loop_part())
    for tag, sgn in (("a", 1), ("b", -1)):
        half = df ^ (K.box(-500, 500, 0, 500, -500, 500) if sgn > 0 else K.box(-500, 500, -500, 0, -500, 500))
        import trimesh
        parts[f"df_loop_{tag}"] = trimesh.Trimesh(*K.mesh_of(K.largest_piece(half)[0]))
        poses[f"df_loop_{tag}"] = lambda w, sg=sgn: rot(w, "x", 90 * sg)   # cut face down
    for i in range(len(NACELLES)):
        for side, tag in ((1, "stbd"), (-1, "port")):
            for face, ftag in ((1, "a"), (-1, "b")):
                half = 'outboard' if face == side else 'inboard'
                ex = exhaust_bank(i, side, face, wing=wings[side])   # shroud stops at the wing
                if EXHAUST_SEPARATE:
                    n = f"exhaust{i + 1}_{tag}_{half}"
                    parts[n] = ex
                    poses[n] = lambda w, fc=face: rot(w, "x", 90 * fc)   # flat back on the bed
                else:                                  # one piece with the nacelle half
                    import trimesh
                    n = f"nacelle{i + 1}_{tag}_{half}"
                    ex = K.to_manifold(ex) ^ K.to_manifold(mesh(nacelle_regions(i, side)[0]))   # not on the wing's part
                    u = K.largest_piece(K.to_manifold(mesh(parts[n])) + ex)[0]
                    parts[n] = trimesh.Trimesh(*K.mesh_of(u))
    parts["turret_dorsal"] = dorsal_turret()
    poses["turret_dorsal"] = lambda w: w
    parts["turret_tail"] = tail_turret()
    poses["turret_tail"] = lambda w: w               # upright on its flat floor
    _, _, top, _, _ = interp(FUSE_STATIONS, DORSAL_X)
    at = {"dorsal": (DORSAL_X + DORSAL_DOME_R - 2.0 - GUN_BLOCK[0], 0, top - 1.2 + DORSAL_GUN_Z),
          "tail": (TT_REAR - 1.5 - GUN_BLOCK[0], 0, TT_GUN_Z)}
    for t, xyz in at.items():
        for tag, sd in (("stbd", 1), ("port", -1)):
            parts[f"guns_{t}_{tag}"] = gun_side(sd).translate(xyz)
            # on its outer side, both barrels on the bed
            poses[f"guns_{t}_{tag}"] = lambda w, sd=sd: rot(w, "x", -90 * sd)
    return parts, poses


def mesh(w, tol=0.02, ang=0.05):
    """Tessellate a part to a trimesh (exact bounds, unlike the B-rep box). The angular limit
    sets the accuracy on the lofted skins: at 0.15 rad the fuselage sides came out as flat
    bands up to 0.5 mm inside the true surface (seen as a dip by the code letters); 0.05 keeps
    it under 0.15 mm. OCC's mesher sometimes leaves a gap at the finer setting (the tail
    turret's glazing did): a part that does not close is meshed again at the old 0.15."""
    import trimesh
    from OCP.BRepTools import BRepTools
    if isinstance(w, trimesh.Trimesh):          # parts made with mesh booleans pass through
        return w.copy()
    for a in (ang, 0.15) if ang < 0.15 else (ang,):
        verts, tris = [], []
        for solid in w.vals():
            BRepTools.Clean_s(solid.wrapped)    # drop any cached triangulation from another setting
            v, t = solid.tessellate(tol, a)
            off = len(verts)
            verts += [(p.x, p.y, p.z) for p in v]
            tris += [(i + off, j + off, k + off) for i, j, k in t]
        m = trimesh.Trimesh(verts, tris, process=True)
        m.merge_vertices()
        if m.is_watertight:
            break
    return m


if __name__ == "__main__":
    only = set(sys.argv[2:])
    (OUT_DIR / "assembled").mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "print").mkdir(parents=True, exist_ok=True)
    parts, poses = build()
    bed = 256.0
    for name, w in parts.items():
        if only and not any(o in name for o in only):
            continue
        am = mesh(w)
        if hasattr(w, "vals"):
            valid = w.val().isValid()
            if len(w.vals()) > 1:
                print(f"!! {name}: {len(w.vals())} separate solids")
        else:
            valid = am.is_watertight
        am.export(OUT_DIR / "assembled" / f"{name}.stl")
        pm = am.copy()
        pm.apply_transform(K.pose_matrix(poses[name]))
        lo, hi = pm.bounds
        pm.apply_translation(-lo)
        ext = hi - lo
        fits = "ok" if max(ext[0], ext[1]) <= bed and ext[2] <= 256 else "TOO BIG"
        pm.export(OUT_DIR / "print" / f"{name}.stl")
        print(f"{name:28s} valid={valid!s:5s} watertight={pm.is_watertight!s:5s} "
              f"{ext[0]:6.1f} x {ext[1]:6.1f} x {ext[2]:5.1f} mm  {fits}", flush=True)
