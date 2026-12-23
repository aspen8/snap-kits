# Lessons for the next kit

What the Halifax and the Hawk taught us, so the next aircraft starts from a working pipeline. The early sections come from the Halifax; "What the Hawk added" further down is newer, and where the two disagree the newer section wins.

## Workflow that worked

1. **References first.** Get a good kit-instruction plan (Revell or Airfix PDFs are usually the most accurate) plus one or two independent 3-views, and a colour profile for the markings. Render the PDF page at 400 dpi. Get the instructions' own drawings of small parts too (see "Trace small parts from the kit maker's own part drawings").
2. **Calibrate each view** in `<kit>/tools/refs.json`: find the mm-per-pixel scale and origin from known features (nose tip, wing leading edge, fuselage datum). Check the drawing isn't slightly rotated: the Revell side view was tilted by 0.77°.
3. **Shape as tables of stations.** Fuselage: (x, half-width, top z, bottom z, superellipse exponent). Wings: planform (span, LE x, chord) and t/c. Edit the numbers, rebuild, and overlay with `common/tools/ref_overlay.py` until the outline sits on the drawing lines.
4. **Cross-check with a second drawing.** The 51 Sqn profile artwork was off by several mm at the nose and missed the turret; the Revell plans and the Wikipedia 3-view agreed to about 2 mm.
5. **Split for printing.** Each piece prints with no supports, flat or on end (wings stand on their root faces). Joints hold by their own fit: printed keys, plugs, tongues and snaps, never glue or filament. Parts don't need to come apart again, so one-way snaps are fine.
6. **Colour last.** `kitlib.paint` peels regions (camo, codes, stripes, roundels) into per-filament volumes. Paint markings into the skin by default; use press-fit inlays (`kitlib.make_inlay`) only where a plate has no colour to spare or a marking would add colour changes on hundreds of layers.
7. **Check:**
   - `common/tools/interference.py`: parts must not overlap.
   - `common/tools/overhang.py`: printable poses.
   - `common/tools/colour_check.py`: no stray colour on surfaces that should be plain.
   - `common/tools/closeup.py`: render the details that matter.
8. **Write the 3MF.** `kitlib.write_3mf` groups parts onto plates by colour set, with at most 5 colours a plate (one AMS plus the auxiliary head).
9. **Print test coupons before the full kit.** Cut each new joint out of the real finished parts, in their print poses (`hawk/cad/test_coupons.py`), and print them on one or two short plates. On the Hawk, five rounds of coupons found every bad fit for a few hours of printing.

## Printer numbers (Bambu X2D, PLA)

| Setting | Value | Status |
|---|---|---|
| Usable plate | 230 × 250 mm (dual-nozzle X limit) | |
| Sliding fit (`FIT`) | 0.15 mm per side | Confirmed by fit test |
| Printed key press fit (`KEY_FIT`) | 0.15 mm per side | Confirmed by fit test |
| Printed 1.8 mm pin: grips | 2.35 mm hole | Confirmed by fit test (small holes print about 0.5 mm tight) |
| Printed 1.8 mm pin: spins | 2.65 mm hole | Confirmed by fit test |
| Roundel inlay radial fit | 0.15 mm | Matches the key press fit |
| Prop shaft 2.4 mm in bore | 3.1 mm bore, hex socket 3.4 mm across flats for a 3.0 mm hex | Scaled from the pin test; check on the first print |
| Inlay depth | 1.2 mm | |
| Colour skin depth | 0.8 mm | |
| Panel lines | 0.5 mm wide × 0.25 mm deep | |
| Hinge lines | 0.4 mm deep | |
| Rivets | 0.7 mm dots, raised 0.2 mm, 10 mm pitch, structural rows only | Matches PB94 |

Fits the Hawk's coupons confirmed (printed mm, per side unless noted; the constants in `hawk/cad/hawk.py` are in model mm, `× _P`):

| Joint | Value | Status |
|---|---|---|
| Tailplane root plug in its socket (`TAIL_PLUG_FIT`), tailplane printed on end | 0.10 | Good (test print 3) |
| Flat key in a wing printed on end / in a fuselage section printed on end (`WING_KEY_FIT`) | 0.08 / 0.04 | Good (test print 2); 0.15 was loose in both |
| Wheel snap through the wheel (`GEAR_SNAP`): bore 6.6 with 0.6 lead-in, neck 6.0, head 7.4, slot 1.6 | head closes to 5.8, 0.8 under the bore; holds 0.4 a side | Good (test print 4); 5.6 bore broke the boss twice |
| Fence collar on the leading edge: 1.6 thick, tongues in layer-aligned grooves, snap teeth 0.4 top / 0.3 underneath (`WING_FENCE_*`) | groove floors at 0 clearance, `WING_FENCE_FIT` 0.04 at the sides | Good (test print 5) |

Print `halifax/cad/fit_test.py` first on any new printer or filament type.

## Pitfalls and fixes

**Booleans and colour:**
- **Slow colour booleans.** Painting by growing unions took about 110 s per part. Peeling (`remaining ^ region`, then `remaining - region`) takes about 1 s.
- **Overlapping colour regions blow up memory.** Roof camo plus side camo plus a wavy demarcation band produced millions of slivers on the fuselage. Restrict each region to its own zone (`roof_section` inset) and simplify sections (`.simplify(0.1)`).
- **Re-merging colour pieces into one STL segfaulted.** Export the single-colour STL from the uncut solid instead.
- **CadQuery union of all parts fails.** Keep parts separate. Use manifold3d for heavy booleans.

**Geometry:**
- **Inverted lofts.** Reverse the wire order when the volume comes out negative.
- **The B-rep bounding box is loose.** Use mesh bounds for placement.
- **A flat-bottomed wing tilts the chord nose-up.** Flattening the underside for supportless printing changes the incidence. Re-pitch the wing so the root chord matches the real incidence (`wing_pitch()`).
- **Shapes look "big and curvy" when lofted with smooth splines.** Real fairings, such as the gear housings, are often slab-sided boxes. Use ruled lofts and boxier superellipse exponents (n ≈ 4).

**Printing and fit:**
- **Pins lying across a split stop the part lying flat.** Use printed keys in slots on both halves instead.
- **Spinning props (after PB94).** A printed shaft has a captive flange trapped between the nacelle halves, a thrust collar outside and a hex boss. The prop presses onto the hex.
- **Camo flecks on the underside.** Camo prisms extruded through everything reach the lower skin. Intersect them with an "up-facing skin" only, and check from below with `colour_check.py`.

**3MF:**
- **XML breaks** on "&" in plate names. Always use `quoteattr` and `escape`.
- **Bambu Studio refuses to open** a file whose plate or object names contain `<>:/\|?*"` ("D/F loop" did it). `kitlib.write_3mf` now strips them with `safe_name`.

**Process:**
- **Don't trust one source.** Every shape complaint so far was a reference problem, not a CAD problem.
- **Build time.** The full kit, 88 parts in colour, takes about 40 min. To iterate on one part, build only it: `python cad/halifax.py out PART` for geometry, or set `ONLY=name` for colour.

## Reference images

These are not in git (copyright). Keep them in `ref/` locally or in a private repo. Without them the overlays can't be redrawn, but the calibrated numbers in `tools/refs.json` and the station tables in `cad/halifax.py` hold everything measured from them.

## Paint only what's outside the assembled model
A skin taken from a part alone (material within SKIN of its up- or side-facing surfaces) also paints its internal faces: joint faces (a tilted one gets a film over its whole area), key-slot floors, tongues, split faces, notches, slots under a thin wall. Halifax, 2026-11-11: work part by part, with its neighbours clipped to a box round it and grown to bridge the fit gaps, fill the enclosed slots (`decompose()` returns them as negative-volume shells), and keep paint within SKIN of that outside, with about one line width of black next to internal faces. Don't union the whole grown aircraft: that needed over 100 GB.
Manifold is lazy: keeping many parts' results unevaluated (or rebuilt from `to_mesh()` with its provenance) holds every intermediate and ran the Mac out of memory. Rebuild kept parts from bare points and triangles (writable numpy copies), and print peak memory per part in the build log.

## Colour skins must overshoot the surface

When a colour region's outer face is exactly coplanar with the part's surface, manifold booleans can leave zero-thickness sheets of the base colour lying on the outside. They show up as black streaks in renders and in Bambu Studio. Build skins as `P.translate(+0.05) - P.translate(-SKIN)` (see `SKIN_OUT` in `cad/colour.py`). On the stand plinth this cut stray black on the top from 6450 to 159 mm².

The same applies to anything cut by subtracting a solid that shares the part's surface:
- **Roundel rings.** Cut each ring as `plug ^ (cylinder - previous cylinder)`, not `plug - inner rings`.
- **Glazing frames.** Use `frame slabs - inner_core(P)`, not `outer_skin(P) ^ frames`.
- **Raised lettering.** Paint it with a region above the deck, not `P ^ region`.

Rule of thumb: every paint region should be a prism or slab that pokes out through the surface, so the boolean never compares two copies of the same face.

## Markings and glazing

- **Underwing roundels.** Bomber Command night bombers had none, so the Halifax wing inlays are top-only, 1.2 mm deep. For an aircraft with roundels top and bottom, PB94 uses a double-sided press-in disc. Do that with a through-socket and an inlay coloured on both faces.
- **Canopy part = glazed area only.** Frames and fuselage paint outside the glass belong to the fuselage, so the canopy plate (black and clear) doesn't need camo.
- **Side-view lines also show up in plan view.** On a rounded section, a cant rail at z and a roof bar at |y| can be the same line. Check both views before adding frames, or you get doubled lines.
- **`pkill -f` can kill your own shell** when the pattern appears in the command line. Use `TaskStop`, or a pattern that can't match itself.

## Small holes

On the X2D, a printed 1.8 mm pin needs a 2.35 mm hole to grip and 2.65 mm to spin. My first guesses (1.80 and 2.05) didn't fit at all. Size every small hole from the fit test, and leave at least 1 mm of wall round it; the gear legs had to grow to manage that.


## Slots through tapering parts

The tailplane slot was a plain box. Where the rear fuselage tapers, it broke through the top, and a panel line then cut off a loose strip of roof. Cut slots with the mating part's own shape grown by `FIT` (as the fins do); it also locates the part. After every geometry change, check each part is still a single piece (`trimesh` `split()`). Every joint needs a positive locator, either keys or a shaped socket, not just a butt joint.

## Final checks before handing over a kit

Run all three on the full build. Every one caught something on the Halifax that the renders hid:
1. Every STL is a single piece (`trimesh` `split()`). This caught the nacelle islands left in the wing-tongue pocket, an astrodome plug that only touched its dome, and loose rivet dots.
2. Assembled interference over all parts (`common/tools/interference.py`). It must be clean apart from intended press fits.
3. Overhangs in print pose (`common/tools/overhang.py`). This caught the canopy floating on its tab.

`colour.py` now keeps only the largest solid of each part and reports anything above 1 mm3 it drops. Read those reports: a dropped piece can mean a real geometry bug.


## Ideas borrowed from the grafitomi Lancaster (used on the Halifax from v2)

- **Fuselage as full-width sections printed on end.** No seam along the spine, and layer lines run around the body where they barely show. Use a brim on tall parts.
- **Camo spine as single-colour clip-on pieces** on the demarcation line, keyed to a black body. The fuselage plates then need no colour changes and the colour edges are crisp. Cut the pieces at the profile's colour changes, kept clear of glazing, turrets and the tailplane.
  - Give every piece a flat face to print on.
  - Make every piece at least about 5 mm thick, so a straight split line may be needed on a low nose.
  - Put each key where its piece is thickest.
- **Code letters as press-in inlays** (`kitlib.make_section_inlay`), like the roundels. Engrave text that's too small to inlay.
- **Wing joint with a separate key and flat faces** at the dihedral bisector, so the panels can also print standing on end. Ship both wing poses and let the builder choose: on end hides layer lines but costs more colour changes.
- **Do awkward booleans with mesh tools.** The scalloped body/spine split failed in OCC (the CAD kernel); doing that one cut in manifold3d fixed it. Parts in `build()` can be trimesh meshes.
- **A fine-layer plate for small detail parts** (exhausts, wheels, props, gear). Not done on the Halifax yet.

## Wings print on end

Test prints of flat wings showed two problems:
- **Tongues starting above the flat underside** print as hanging shelves. Their rough undersides spoil the fit, and the thin slot floors under them deform.
- **The front 15% of the aerofoil** (the curve into the leading edge) is always a rough overhang.

Fixes:
- Print wings standing on their joint faces.
- Make joints with separate flat-printed keys, in slots at mid-thickness with at least 3 mm of wall.
- Keep any tongue that must print flat flush with the flat underside.

For a display model, quality beats purge cost.

## Small printed pins snap

1.8 mm pins and a 2.4 mm prop shaft broke coming off the plate. Use at least 2.5 mm for loose pins (head 5.5 mm) and 3.2 mm for prop shafts. Keep the fit-test clearances (+0.55 to grip, +0.85 to spin for upright holes) and leave at least 1.2 mm of wall round every hole.

## Locating inlays and nacelles

- A plain round press-fit inlay falls out, and its curved face can go in rotated. Add an off-centre peg on the socket floor with a gripping hole in the inlay back.
- Nacelle halves need a positive lock to the wing, not just a clamp. Use one upright key that straddles the halves and goes up into a pocket in the wing underside. It replaces several tiny, fiddly keys.
- Colour nacelles with the full outer skin above the line (`inner_core`), not only up and side faces, or forward-facing cowlings stay black.


## Lofts can go wrong far from the change

Adding closely spaced stations at the nose tip made OCC's default loft (chord-length parametrisation) oscillate along the whole body. The roof dropped 10 mm at x 100-125, far from the edit, and nothing failed: the solid was valid and watertight. Only a missing D/F plug gave it away.
- Use `smooth_loft` (centripetal parametrisation). It keeps the body within 0.4 mm of the station table.
- After any station edit, section the loft at several stations and compare it with the table.

## Wheel axles: stubs, not loose pins

Loose printed 2.5 mm axle pins snapped. Each fork is now two halves split at the wheel's mid-plane, after the PB94 Spitfire tail wheel. One half carries a thick stub axle (5 mm main, 3 mm tail) that passes through the wheel and grips in a hole in the other half, and the gear socket holds the pair together. The legs are chunkier than scale so there's at least 1.2 mm of wall round the hole: function before scale here.

## Tall pieces on end need a real base

The nose spine piece stood on a 2.1 mm-thick end and leaned 12°. A lean of that size prints fine, but a base that thin wobbles. Running its hidden keel to the end it stands on gave it a 7 mm base. Check the base section, not just the bed area, for every piece printed on end.

## Spinning props without a spindle

After the A6M Zero kit card: mould a mushroom boss on the nose, split with the nacelle halves (4.8 mm neck, 6.4 mm head). Give the prop a rear lip that's narrower than the head, with a cavity behind it. Fit the prop over one half-boss, then close the other half: the head forms inside the spinner, so the prop is trapped and spins on a thick neck. Nothing needs to flex. A closed PLA ring can't stretch over 0.5 mm, so make the boss spring instead: a 1.2 mm slot through the head and neck, running 5 mm into the nose, makes two prongs that squeeze in (about 2% strain). The prop then pushes on, and off, after assembly. Add a lead-in chamfer on the lip. It also replaces the old printed shaft, captive flange and hex.

## Slicing from the command line (Bambu Studio CLI)

`common/tools/slice.py` wraps it. What tripped us up:
- **Slice plate by plate.** With `--slice 0`, Bambu stops at the first plate with an error, so later plates get no numbers; `--no-check` doesn't change that. `--slice N` per plate gets every plate that can slice.
- **Read `result.json`, not just the log.** It gives per plate: total time, filament changes, and `main_used_g` (in the parts) vs `total_used_g` (with flush and prime tower). Its `error_string` explains "gcode unprintable" codes in plain words. The G-code header's "volume [cm^3]" is mislabelled mm³.
- **`--export-3mf` fails on macOS** ("Unable to open the file ...tmp") whatever the path. It isn't needed.
- **Harmless log noise:**
  - "can not find system preset file .../machine_full/..." (it uses the settings embedded in the 3MF);
  - "Invalid T command (T65279/T65535)", from Bambu's own X2D end G-code.
- **Mixed layer heights on one single-colour plate are fine.** Bambu interleaves them, adding 0.04 and 0.08 mm steps.

## Prime towers need a position per plate

The project template came from a 3-plate project, so it held 3 tower positions, and `write_3mf` copied them as they were. On the 9-plate kit:
- Two towers landed on parts.
- Plates without a position got Bambu's default back-left spot. Where there were many colour changes, the tower grew past the back edge of the bed.

The geometry checks can't see any of this; only slicing shows it. Set `wipe_tower_x/y` for every plate in clear space: allow for the part brims, and keep x ≥ 21 on the X2D so both nozzles reach the tower. Slice every plate before handing a kit over.

## Purge dominates multi-colour parts printed on end

The wings print on end in black with camo on top. That means two filament changes on almost every one of the 1065 layers, which comes to 1.08 kg of purge and 50 hours of flushing for 143 g of wing. Count the colour changes per layer when choosing a print pose, not just layer-line visibility.

On a dual-nozzle printer, keep the base colour on one nozzle and the accent colours on the other, so most changes are nozzle swaps without a flush. On the X2D the second nozzle can't reach x < 20.5 mm, so the plate packer must keep parts in that colour clear of it.

## Wheels: one flat face

A wheel printed lying on a face with the tyre rounded on both sides starts on a thin ring, and the lower fillet is overhang right at the bed (Bambu flags it as floating regions). Make the face that's hidden (the inboard one, behind the fork leg) flat, with only a small chamfer against elephant's foot, and print on it. Nobody sees it on the finished model, and the wheel prints with no overhang and more than twice the bed contact.

## Test print 1: grip clearances (X2D, PLA, 2026-11-07)

- **+0.55 mm on the diameter does not grip.** The stub axles (5 and 3 mm) and the inlay pegs (2.5 mm) all used it, and none held: the fin flash fell out. Round 2 tries +0.2, with a gauge of +0.1 to +0.4 to pick from.
- **+0.85 mm spins freely** (wheel bores): keep.
- **A split plug needs its socket sized from the closed halves.** The two fork halves are cut with a gap between them, so a socket at FIT per side was FIT + gap loose across the split, and the heavy main gear fell out. The light tail gear stayed.
- **Flexing keys beat plain keys.** The waisted, slotted key held well; the plain nose keys at the same KEY_FIT were loose. A key needs to be about 8 mm long for its flex slots (`connector_key` drops them below that).
- **Prop boss:** neck 0.35 mm smaller than the lip, with a 0.3 mm gap, turned stiffly. Round 2: 0.45 and 0.4.
- **Round 2 (same day):** +0.2 stub grip holds, main and tail. A socket sized from the closed fork halves keeps both gears in. Prop boss at 0.45 / 0.4 spins. Small (8 mm) flexing keys were still loose: use the full-size 11 × 6 × 3 key where it fits. Inlays: a +0.2 peg hole, 0.1 radial inlay fit and two pegs on the fin flash hold both the G and the flash.

## Full rebuild on the Mac (2026-11-07)

- **Packages a fresh setup misses:** the colour build needs scikit-image (`kitlib.raster_section`). The geometry build doesn't, so a geometry-only smoke test won't catch it.
- **Git-ignored inputs:** `ref/` is ignored, and only `camo_plan_green.png` was force-added. Anything else the build reads from there (the NP-G side trace) never reached git. Either commit reference inputs the build reads, or make the build cope without them.
- **Single-piece check:** trimesh's `split()` counts zero-volume rounding slivers in exported STLs as pieces. manifold3d's `decompose()`, with the slivers' near-zero volumes ignored, gives the real count.
- **Painting a merged part:** printing a part (the exhaust) as one piece with its parent means the parent's paint rules reach it. Paint it explicitly: here, whatever stands outside the bare nacelle body along the exhaust run is black.
- **Estimates held:** adding the fuselage to the wing plate was estimated at 77 h and 1.2 kg of purge from the swap count, and it sliced at 76 h 50 m and 1.16 kg.

## Tailplane leading edge (2026-11-08)
- **A flat-printed aerofoil hangs its leading edge in air.** On the 4 mm tailplane the underside rose 1.3 mm over the front 11 mm, about 7°, which Bambu calls a "floating cantilever". Filling under the nose to 45° (`ramp=` in `flat_bottom_section`) fixes it with a chamfer you can't see from below. Cut every slot and pocket from the same shape so the fits follow.
- To find which part a slicer message comes from, build it alone (`ONLY=name python colour.py ...`) and slice that.

## Print time on multi-colour plates (2026-11-08)
- **Colour swaps cost about 1.7 min each on the X2D, and a plate swaps about twice per layer wherever camo shows.** So time follows the tallest coloured part divided by the layer height, not the amount of plastic. The wing plate in one colour was 11 h; with camo, 77 h. Compare with a single-colour slice (set every volume's extruder to 1) to see how much of a plate's time is swapping.
- **Keep coloured plates low.** Split tall parts so they all fit on one plate at a lower height; splitting onto a second plate doesn't help, since each plate swaps all the way up.
- **Put one camo colour alone on the X2D's second nozzle** (the user's auxiliary nozzle takes one colour). Its swaps become nozzle changes, with no flush. Set the grouping to Manual: on "Auto For Flush" the command line kept everything on the main nozzle. Parts must sit at x ≥ 20.5 for the second nozzle.

## Inlay sockets on curved skins (2026-11-08)
- **A level socket floor set from the lowest skin point goes far too deep elsewhere** on a cambered wing or a curving hull: 7 mm under a wing roundel (through the underside) and 9.6 mm under a code letter near the tail. Fit a plane to the skin under the marking and set the floor parallel to it; the inlay still has a flat back, turned to the bed for printing.
- **Keep sockets out of any underside** (0.8 mm) and ignore skin that faces down when measuring depth, or a marking that runs round a curve shows from below.
- **Check new slots against existing sockets.** The wing joint's key slot ran under the roundel socket; the slicer only reported the roundel as "floating regions".
- **The command line reports more slicer warnings than the app.** On one plate the app showed only the D/F loop where the command line listed five. Trace each one with a layer check before changing geometry.
- **A key near the leading edge lets a wing joint peel open from the trailing edge** (joint test 1). Put it across the middle of the chord, and run it deep: how far a key goes into each piece sets its leverage, more than its width. A key may run under an inlay; notch the inlay's back over it.
- **A fin on a thin tailplane needs a real rod, not a pocket and tab** (tail tests 1-2): with a 3.5 mm tip there's no room for a key inside, so open the slot along the flat underside and let the rod form part of that surface; a dovetail stops it dropping out, a slit and teeth click it home. Print the tailplane halves on end so the slot runs vertically.
- **Never put a joint recess on a part's bed face** (tail test 1): the fins printed inner face down, so the tailplane's pocket and the tab slot had roofs bridging the whole 34 mm tip chord, rough and loose. Pose the part so recesses open upwards and print markings on the bed face instead (the fin flash is painted in the first 0.8 mm now, not an inlay whose socket would bridge).
- **Mesh the lofted skins at 0.05 rad, not 0.15** (`halifax.mesh`). At 0.15 the fuselage sides were meshed as long flat bands up to 0.5 mm inside the true surface; the user saw it as a "fillet" along the starboard rear and tail pieces, by the code letters. The B-rep was right (checked by exact ray intersection); only the mesh was off. The tolerance setting barely helps; the angle does. OCC's mesher can leave a part open at the finer angle (the tail turret did), so `mesh` falls back to 0.15 for a part that doesn't close. The 3MF grows from 11 to 39 MB and the build from 11 to 16 minutes.
- **Bambu prints a brim with whichever filament starts the first layer**, not the object's own. When the layer started with Dark Earth (second nozzle), the brim round a part at x 21 reached x 15, outside that nozzle's reach (x ≥ 20.5), and the plate failed with "G-code in unprintable area". Keep every part at least the brim width clear of the limit (`BED_X0` 27.5). To find the bad move, track the active tool through the G-code and flag second-nozzle moves below x 20.5.
- **Flexing keys in these joints want 0.10 a side, not 0.15** (joint tests 1–2): at 0.15 the nose, tail and wing keys were all slightly loose; the tail at 0.10 was right.

## What the Hawk added (1:40 jet, v2 style, built from a scanned kit sheet)

The Hawk was the second kit, and the first built from scratch on the v2 approach. `hawk/` is the cleaner template for the next aircraft: copy it rather than the Halifax.

### Setup
- **Python 3.10–3.12 only.** CadQuery has no 3.13 wheels. `uv venv --python 3.12 .venv` fetches a suitable Python. Then `pip install -r requirements.txt`, which includes `rtree` (trimesh ray casting needs it) and `pymupdf` (to render the reference PDFs).
- **Disk.** CadQuery, OCP and VTK take about 1.5 GB installed. Check free space first: a half-finished install on a full disk wastes time.
- **macOS has no EGL.** `cad/render_colour.py` (pyrender) won't run there. `common/tools/render.py` is a numpy point-splat renderer: about 5 s for 400k triangles, and `--skip gear_,stand` gives flight views.

### References
- **Copy every reference into `ref/` the moment it arrives.** Images pasted into a chat sit in a temporary folder and were lost mid-build. Ask for files on disk.
- **Scanned instruction sheets are fine.** `common/tools/silhouette.py` makes the outline mask (blur, threshold, largest component, fill holes). Leader lines and part numbers pollute side views, so read those outlines by hand from `common/tools/grid.py` zooms instead.
- **Each view on a sheet has its own scale.** The Revell Hawk side view is drawn 12% larger than the plan view. Calibrate the plan by the span and the side by the length.
- **Check the drawing's symmetry.** The Hawk plan view's wings sit 20 px off the fuselage centreline, and its two half-spans differ by 5%, in both the top and underside views. Average the halves, each normalised by its own half-span.
- **Cross-check against real data.** Wing area, root chord, and overall length including the probe all came within 1%, which confirmed the calibration.
- **Paint can be traced too.** `common/tools/white_regions.py` keeps what is inside the silhouette and still paper-white after a small blur. The underside chevrons and belly stripes came out clean. Side views need the canopy glass, labels and roundel rings filtered out, and long stripes are better redrawn as a smooth parametric band along the traced path.
- **Regenerate lettering as text,** with `text_section`, mirrored on starboard. A traced word would read backwards on the other side.

### Geometry pipeline
- **Booleans in manifold3d only.** CadQuery makes the lofts and primitives, and `to_m()` tessellates them. The Hawk build went from more than 10 minutes, unfinished, in OCC to 8 s.
- **`mf.CrossSection([pts])` uses the Positive fill rule.** A clockwise outline silently gives an empty solid, and `A + empty` came out empty too: the fin vanished. Always build sections with `kitlib.cs` (even-odd).
- **Smooth OCC lofts through sparse, unevenly spaced stations can twist and overshoot.** The intake fairing reached the far side of the aircraft. Resample the stations every 3 mm with PCHIP (`dense()`), use ruled lofts, and print each loft's bounding box.
- **Overlap joined primitives by about 1 mm.** Faces that only touch become separate pieces: the probe cone and its boss did.
- **A fairing sitting on a wing must not reach below the wing's underside.** Otherwise the wing cut leaves slivers hanging under it.
- **Print poses must rotate, never mirror.** Mirroring a port part makes it a starboard part.
- **Keep a cached function per sub-solid** (`@cached`). Parts reuse the body, the wing and the canopy zone many times.

### Joints
- **Low wings show under a rounded belly.** Root tongues reaching past the centreline ran into the other wing's root. Stop them about 5 mm past the centreline, and alternate them fore and aft.
- **Stand key.** Build it straight in the model frame and join it to the blade after rotating the stand to its pitch. A key tilted with the pitch rubs its straight sockets. Keep it clear of the tongue pockets.
- **Locators on the print face break the pose.** Pegs under the canopy made it stand on their tips. Locate it from a mating part instead: the cockpit insert's headboxes and coamings nest into pockets in the solid canopy.
- **A fin printed as two flat halves** carries the spine cap (everything above a flat root plane) and the dorsal fillet. The fuselage keeps a flat seat and a tongue slot.
- **A body of revolution such as a pod or tank** prints as two halves split on the centreline, with keys. Use separate keys into the belly, never pegs on a curved face.

### Colour, v2 style
- **Long thin stripes become chunked inlays.** Cut them at section joints, at steps in the surface (the intake lip), and every 38 mm. `kitlib.clip` pads its box by 1 mm, which is right for cropping prisms but wrong for chunking, because the chunks overlap. Use an exact rectangle.
- **Widen stripes to at least 1.8 mm.** Make letters 0.15 mm bolder, with a 0.12 mm fit, so the plug strokes stay about 1 mm.
- **Through-disc roundels.** On a wing printed flat, one disc coloured right through shows on both surfaces.
- **Colour that's on the print-bed face is nearly free.** Only the first layers change colour. The Hawk's underside chevrons and the Union flag on the fin halves (a thin part) are painted into the skin this way.
- **Find a plinth's deck height from the geometry, not the bounding box.** The raised boss at the blade foot was taller than the deck, and the lettering and pinstripe came out empty.

### Tracing colour artwork
- **Fit the drawing locally to the part being traced.** The HobbyBoss side views were fitted through the fin's corners (`common/tools/trace_colours.py`, a least-squares affine over several point pairs), so the flag lands exactly on our fin. Fitting by overlap of the outline failed: the white parts of the flag are the same colour as the paper.
- **Different sheets disagree by a few mm.** That fit drifted 2–4 mm lower down the fuselage, and the two side views disagreed with each other. Don't mix positions from two sheets. Keep one source per region, and warp the joining piece to meet both ends: the swoosh is pinned to the Revell roundel at its foot and to the HobbyBoss fin at the root.
- **Trace the port and starboard views separately.** Then check that they agree in (x, z): on the Hawk they do, because the flag is reversed on the starboard side, hoist forward.
- **Sheets show different years.** The Revell 2010 sheet has the blue fin, the HobbyBoss sheet II the Union flag. Check which scheme the user wants before tracing.

### Thin parts
- **Keys across a thin split break through the skin.** The first fin-half keys were 6 mm across in a 2 mm half. Check every slot against a 0.3 mm outer layer: `(slot ^ (P - P.translate(-0.3 * n))).volume()` must be 0. Use full keys only where the part is thick (the spine cap), short keys about 2.2 mm across at 30% chord elsewhere, and thicken the section slightly if needed (fin thickness from 8.5% to 10% of chord).
- **STL interference has rounding noise.** Coplanar seats (the fin on the spine) showed up as 18 mm³ "overlaps" in the float32 STLs but 0 on the exact manifolds. Confirm anything small on the manifolds before changing geometry.

### Shape details that looked wrong in renders (user review)
- **Don't model a spine as a narrow loft on a flat-topped body.** It reads as a ridge on a shelf. Behind the cockpit, use one body section that takes the whole top line: an "egg" superellipse that is widest at z_w, with a rounder upper half (`egg_wire`, n_up ≈ 2.0–2.3).
- **A fin fillet is part of the fin.** A flat plate glued ahead of the fin looked kinked. Instead, sweep the fin's leading edge forward below a height (offset ∝ (z0 − z)^1.3), cap the thickness at the fin's own, and loft densely (ruled). It then rises out of the spine smoothly.
- **Canopy:**
  - Limit the glazing to the canopy bubble's plan footprint (`spine().project()`). Otherwise, where the sill plane dips under the deck, a full-width slice of fuselage becomes "glass".
  - End the canopy with a slanted rear cut where the real frame is, not where the drawing's top line fades into the spine.
  - Put the seats where the pilots sit (about 40% and 75% along a tandem canopy), and check headroom: `(cockpit.translate(z + wall) ^ canopy_zone) - outer` must be empty. A headbox poking through the solid canopy showed up as a black block.
- **Lettering belongs on the panel it is painted on.** Check the side pod's top edge against the letter height along their whole length. Raise or extend the pod (within the plan-view widths) rather than shrinking the text.
- **Ask for photos.** Red Arrows photos are easy to get, and the user offered more. Side-on, top-down and 3/4 views of the canopy and the fin root settle shapes that kit sheets draw loosely.

### Using photos (second review)
- **Size openings as ratios from a head-on photo, not as a wall thickness.** I cut the intake as the pod section minus a 1 mm lip, so it filled almost the whole pod front. On the Hawk the opening is about 2/3 of the pod's width and 1/2 its height. Measure the ratios off the photo and set the opening explicitly. The renderer doesn't shade inside a blind hole, so check openings with a cross-section plot (duct filled black), not a head-on render.
- **Paint, don't inlay, where a stripe wraps round a tip.** Inlays press in along one axis, so the cheat line stopped at each side of the nose. Painting it into the radome's skin lets one band cross the front. Use inlays for the long flat runs and paint for the curved ends.
- **Ask for a marked-up photo when the user says a shape is hard to describe.** "The canopy front should look curved" turned out to mean the red nose top domes up into the windscreen, so the glass base is an arch. A circle on a photo settled it in one round.
- **Measure off a tilted photo with a two-point fit.** A side photo of an aircraft in flight is rotated and scaled. Fit a similarity transform through two known points (nose tip, canopy rear corner) and convert other points to model coordinates. It put the windscreen frame and the hoop within 1 mm of the Revell drawing and gave their lean angles, which an upright slab had got wrong.
- **Two lofted shapes meeting at a seam leave a waist.** The body's egg section narrows towards its top just where the canopy sits on it, so the side pinched in under the sill: a groove along the cockpit. Patching it with a flat wall looked like filler. What worked: fill each section to its convex hull above the pod tops (leaving the pods and their notch alone), and give the body behind the canopy a higher widest point and a squarer top so its sides run up flat. Check the result against the reference model's sections, not just renders.
- **Render the model from the photo's viewpoint and put the two side by side.** `common/tools/render.py` has `stbd`, `port` and `head` views, and `--focus` and `--zoom` for framing. That's how the photos showed the continuous cheat line, the gear positions and the round intakes.
- **A curve the eye follows (canopy, spine) must be one smooth curve.** Measured points wobble by a few tenths. Fit a smoothing spline (`UnivariateSpline`, small `s`), resample every 2 mm, and loft ruled. Then check that the second difference doesn't change sign.
- **Settle a disagreement by counting sources.** On fuselage depth, Revell and the side-on photo agreed and HobbyBoss didn't. A low camera and a long lens make an aircraft look deeper, so measure photos on a grid against the nose tip and the length.
- **Gear sockets need wall too.** Moving the main leg aft put its socket at 80% chord, where the wing is 2.4 mm thick. Measure the local thickness, put the socket where it leaves at least 0.6 mm above, and rake the leg to put the wheel where the photo shows it.
- **Any helper that casts rays must handle a miss.** `kitlib.make_section_inlay` crashed on a stripe chunk whose sample rays missed the surface. The Hawk's `y_inlay` samples inside the shape and returns nothing when nothing is hit.

### Third review: blends, sill lines, stripes that read
- **Blend a fairing into the body by closing its cross-sections.** At each X, slice body plus pods (`Manifold.slice` after rotating X to Z), apply `offset(+r).offset(-r)` (round joins) to fill the concave corner, resample radially from a fixed centre (farthest ray hit, 144 points), and loft ruled every 1.5 mm. Union the result with the raw shapes. It only adds material in the creases: check `(blend - raw).volume()` and where it lands.
- **A visible edge doesn't have to be the print split.** The Hawk canopy's lower edge is a curve, but the part still has to sit flat on the bed. Keep the flat cut plane and paint the edge: the canopy is red below the curve, with a black sill band along it. That adds a colour to the canopy plate, so check the 5-colour limit.
- **Read the drawing for the rear frame, not the top line.** HobbyBoss shows an almost upright canopy rear frame. The first version slanted it to meet the spine, which looked wrong.
- **A stripe can be in the model and still not read.** A 1.9 mm line low on a rounded pod looked absent at normal viewing size. Size stripes against the lettering in the photos (about 0.4 × the letter height), and set the letters on the line.

### Fourth review: undersides, plan views, stripes as one design, tails
- **Fill the underside too, not just the creases.** A 4 mm closing still left a dip between each pod bottom and the belly. Below a set height, fill each section to its convex hull, then round the pods' lower outer corners with a large opening (`offset(-R).offset(+R)`, R 6.5 mm, applied below that height only). Plot the cross-sections (body, pods, wing) before and after: the problem and the fix are obvious there and invisible in a side render.
- **Check every glazing outline in plan, not only in side view.** The canopy's side profile was right, but its front started at full width and came out of the flat nose deck as a wide sliver. The Revell plan shows the windscreen front as a rounded U: scale the section width with an ellipse over the first 10 mm.
- **Model a cheat line as one parametric design, not a trace plus a line.** Real schemes taper, break for the lettering and resume. Build it as ribbons along centrelines with a width function: thin at the nose, growing to the letter height at the pod, stopping 2 mm short of the letters. Behind the roundel, a cubic Bezier runs level and then sweeps up into the fin flag's white at the root, widening as it climbs. One curve flows; a traced L-shape warped to fit had a visible kink.
- **Clip the fin artwork to where the fin actually shows.** The fin part carries the spine cap and the dorsal fillet, which read as fuselage. Clip the flag to above the fuselage top line and behind the fin's straight leading edge. That also removes trace artefacts by the fillet (page background picked up as white). Let the fuselage swoosh run up to the same line so the two meet exactly.
- **Don't let tails droop.** Check the top line from the fin to the jet pipe against the side view. The Hawk's is nearly level, and the end is squared off (a flatter, higher upper exponent on the last sections), not tapered to a point.
- **Blend the canopy into the fuselage, but check its section against a head-on photo.** A canopy lofted as a separate tube on the deck leaves a ledge and a waist, which reads as lumpy. Filling the section to its hull removed them but made the sides lean straight in, which was also wrong: a real canopy curves slightly out just above the sill and rounds over the top. What worked was an egg section for the canopy (widest 2.5 mm above the sill, a fuller lower half with exponent 3) inside the section blend with an 8 mm closing radius.
- **Watch the ends of a blend.** A ruled loft between a section without the pods and one with them makes a wedge; just ahead of an intake it partly plugged the duct. Leave the pods out of the blend ahead of the lip. The overhang report caught it: about 90 mm² of new downward-facing area at the intakes.
- **Look at the shape in grey.** Paint hides lumps. A grey render from high 3/4 front and rear showed the canopy ledge at once.
- **Fade fairings out where the real ones end.** The Hawk's intake trunks are flush with the body by the wing trailing edge. Letters can run on past that onto the fuselage side.
- **Cross-check against another 3D model if one exists.** `common/tools/compare_ref_model.py` scales it to our fuselage length and overlays sections. It found what the drawings had hidden: our rear fuselage was 3 mm too wide a side, because I had traced the wing-root and pod outline in the plan view, not the fuselage edge. Don't trust the other model blindly either. Check each disagreement against the drawings (this one's canopy was too low and its body a plain tube), and use it for measuring only: keep your own geometry and respect its licence.
- **Settle a disagreement with a third source.** The Revell drawing and the reference 3MF differed on canopy height by 3–5 mm. Two more independent 3-views, overlaid with our silhouette scaled from nose tip to jet pipe, sat on our line, so the 3MF was the odd one out. Fairing shapes such as the pods are easier to read from several small side views than from one big drawing: the climb behind the inlet showed in all of them.
- **Fade a fairing out from below as well as from the side.** Tapering only the pod width left its flat bottom corners hanging below the belly at the back. Raise the bottom up the fuselage side over the same length.
- **Check fairings in plan view, not just in section.** The pod sections matched the reference, but in plan the pods kept full width for too long and pinched in late. The real shape is the opposite: a short convex shoulder behind the inlet, then a long, nearly straight taper that eases (concave) into the body. Compare half-width against x with the reference model before tuning sections.
- **One blend radius doesn't suit the whole fuselage.** The canopy wants a soft blend; the pods want a crisp notch at the inlet so they read as separate, then a soft blend again where they fade. Make the radius a function of x.
- **Re-check key slot walls after any width change.** Narrowing the body left two fuselage joint keys 0.15 mm from the skin. Measure the signed distance from each slot's corners to `outer()` and keep at least 2 mm.
- **Expect late feedback to come in bursts.** Batch the fixes into one rebuild, but render each area close up (low 3/4 views for undersides, a tight fin view) before calling it done.

### Checks that caught real bugs on the Hawk
- **Interference:** run it without the `key_*` STLs, which are modelled at the origin. It found the tongue clash, the tilted stand key and a fin-cap sliver.
- **Overhang:** found the canopy standing on its pegs.
- **Largest-piece report:** found the floating probe and the intake slivers.
- **Count the inlays per side:** an asymmetric count gave away the padded `clip`.
- **Rebuild into a fresh output folder,** or old part files linger next to the new ones.

### Starting the next aircraft: checklist
1. Brief: type and mark, span or scale, markings, display (gear, stand or both), colours per plate, and which colour goes on the second nozzle.
2. Work in the local checkout on the Mac (it has `ref/`, `.venv` and Bambu Studio), on a short branch off `main`. Copy `hawk/` to `<aircraft>/`. The two kits' `cad/kitlib.py` copies have drifted: the Halifax's alone has per-plate prime tower placement (`place_towers`), name cleaning (`safe_name`, see the colon rule below) and curved-skin inlay sockets (`floor_plane`, `peg_on_floor`, `under_band`); the Hawk's alone has `spring_key`. Bring over what the new kit needs. The Hawk's `bambu_x2d_project_settings.json` has the slower second-nozzle speeds; the Halifax's does not yet.
3. References into `ref/`. Render the PDF pages at 400 dpi, then get outlines (`silhouette.py`, `grid.py`) and calibrate each view in `<aircraft>/tools/refs.json`.
4. Station tables, then `common/tools/ref_overlay.py --refs <aircraft>/tools/refs.json`, iterating until the outline sits on the lines. Check against real dimensions.
5. Split for printing (sections on end, flat panels, halves for round parts), with keys and shaped sockets.
6. Colour: paint markings into the skin; inlays only where a plate is out of colours.
7. Checks (single pieces, interference without keys, overhangs, inlay counts), renders, 3MF, then slice every plate with the Bambu Studio command line.
8. Test coupons of every new joint (copy `hawk/cad/test_coupons.py`), and calibrate any new filament on the second nozzle, before the full print.
9. Fold what you learned back into this file and the README.

### A 3MF without project settings opens as bare geometry

The Hawk's first 3MF was built without the Bambu settings template (it was an optional command-line argument), so it had no `Metadata/project_settings.config`. Bambu Studio called the config invalid and loaded the parts with no colours and no plates. The template now lives in the repo (`cad/bambu_x2d_project_settings.json`) and `write_3mf` uses it by default. Before handing a kit over, slice its smallest plate with the Bambu Studio command line: `/Applications/BambuStudio.app/Contents/MacOS/BambuStudio --slice N --outputdir DIR kit.3mf` should end with `"error_string": "Success."` in `DIR/result.json`.

### Paint markings in rather than pressing in inlays, when the plate has colours to spare

On the Hawk, the press-in inlays (26 letters, cheat-line and belly-stripe pieces, roundels) were fiddly, and the wing roundels sat in through-holes with nothing to hold them. Version 2 paints every marking into the part's skin instead. It costs purge filament, because the side markings on a fuselage printed on end change colour on most layers, but there are no loose pieces and nothing to fit. Keep each plate at 5 colours or fewer. When painting, let the region reach past the outer surface and stop it at `inner_core`. Intersecting it with a skin that ends exactly on the surface leaves thin red films over the white, which show as specks.

### Don't trace markings straight off a stippled drawing

The traced underside white had gaps everywhere the drawing's panel lines crossed it. Fit straight lines to the trace, clip them to the part's planform, and plot the result over the trace to check it. Most aircraft markings are straight-edged.

### Cut a canopy part above its painted edge, not below it

If the canopy part is cut below its visible edge, it carries fuselage colour. Cut it on a plane through the two ends of the visible edge, so the edge lies on or below the plane: the canopy part is then canopy only, and the cut becomes the visible edge. Don't paint the bit of glazing that dips below the plane onto the fuselage: on the Hawk that strip added two colours to the fuselage plate and about 220 g of purge. Anything that rises above the edge, such as the Hawk's nose dome, stays on the fuselage. Don't cut a recess for it under the canopy: that left an odd pocket in the flat underside. Instead, cut the canopy's front off on a vertical plane where its material first reaches outside the dome. Find that plane by measuring `(canopy region) - dome` along x. Ahead of it the cross-section is all dome and stays on the fuselage; behind it is all canopy.

### Build at the measuring scale and scale at the end

To go from 1:40 to 1:32, every part is scaled by 1.25 when it's written out (`PRINT_K` in `hawk.py`), and nothing is re-measured. Divide the fit clearances and pin sizes by the same factor, so they come out at their tested print size. Keys, panel lines and paint depth can simply grow.

### Loft stations with `linspace`, not `arange`

`np.arange(x0 - g, x1 + g, 1.0)` stops short of `x1 + g`. The grown nose dome ended 0.24 mm early, and the canopy overlapped the fuselage by 2.6 mm³. Use `np.linspace` with both ends included.

### Slice every plate with the Bambu Studio command line before handing a kit over

Opening the 3MF is not enough. On the X2D the right nozzle can't reach the leftmost 20.5 mm of the bed (`extruder_printable_area` in the settings), and plates with 5 colours use both nozzles. Parts packed against the left edge then fail with "G-code outside of the printable area". The prime tower needs its own clear lane too: the template's tower positions came from the Halifax plates and sat in the middle of the bed. The tower is also wider than its nominal 35 mm (ribs and brim): at x 214 it ran off the right edge. `colour.py` now packs with a 22 mm left margin and leaves x > 190 free; `kitlib.WIPE_TOWER` puts the tower at x 200 on every plate.

### Keep connector keys few and big, and mould pegs where the print plane allows

At 1:32 the Hawk's 16 printed keys, the smallest 2.75 × 5 × 1.5 mm, were fiddly. Version 3 has 9, the fuselage ones 17.5 × 8.75 × 3.75 mm. Where a part prints lying on its split face, a peg that stands in that plane (the smoke pod's pylon pegs, split between the two halves) prints flat with the profile, so it can be moulded on instead of being a loose key. Pegs on a part that prints on end, like the canopy tabs on the fuselage, need their downward-facing end chamfered.

### Check a new peg or socket against every part, not just its mate

The smoke pod's front peg went up into the port wing's root tongue, which crosses under the belly only 1 mm above the pod. The interference check caught it (19.6 mm³). Run `common/tools/interference.py` after any change to joints.

### Thin walls vanish in the slicer

Bambu drops anything thinner than about one line width. When a whole layer of an object comes out empty, it reports "Object can't be printed for empty layer". The nozzle's exit void cut into its chamfered flange and left a 0.4 mm ring, and painting it in two colours made each colour thinner still. Keep walls at least 1 mm printed, and at least one line width (0.4 mm) per colour.

### Give a flat-bottomed aerofoil a steep lower nose

A flat underside from 15% chord still leaves the lower nose rising off the bed at under 45°: about 1,050 mm² of overhang per wing on the Hawk. Replace the lower nose with a straight 50° slope from the leading edge down to the bed (`WING_LE_ANGLE`). That cut the overhang to about 300 mm², and the extra fullness under the leading edge is hardly visible.

### Check every protrusion in the part's print pose, not just its surfaces

The Hawk's wing and tailplane root tongues sat 1.5 mm and 0.8 mm above the panel's underside, so in the flat print pose they stuck out 13–14 mm from the root with nothing under them. The overhang check reported them only as a few hundred mm² mixed in with the leading edge, and they went unnoticed until slicing. Any tongue or peg on a part that prints flat must either start at the bed (flush with the underside) or be a separate key. Where the mating part has no room to lower the pocket (the Hawk's belly is under 1 mm below the wing floor), use a separate flat key. Before printing, look at each part in its print pose and ask what is under every protrusion.

### Let a tailplane's own root section be its plug

A box tongue on a thin tail surface stands proud of the section near the leading and trailing edges, and shows as a lump. Instead, carry the panel's own aerofoil on into the fuselage (the Hawk's runs about 8 mm in, to 2 mm off the centreline) and cut a socket of that shape, grown by the fit clearance. `tail_socket` approximates the growth with 8 offsets in the section plane. You get no tongue, a flat underside, and grip along the whole root chord. PB94's Spitfire does the same.

### Split the ends of printed keys

PB94's Spitfire clips are flat H shapes. Each end is split, so the two prongs flex, the tips are chamfered, and the middle is waisted. They go in with a little play and still grip, and they forgive a print that comes out slightly oversize. `kitlib.spring_key` is our version, with the same outer size as `key_slots`, so it drops into existing slots. Keep at least 30% of the key's length solid between the slits: on a short, wide key, slits of the default length met and cut it in two.

### Paint a thin surface layer, and measure it from the outside shape

On the Hawk's wings the underside white was painted 1 mm deep, measured from every downward-facing surface of the finished part. Near the trailing edge the wing is under 1 mm thick, so the white went right through and showed on top. The gear-socket ceilings also counted as undersides, so a white square showed through the thin skin above each socket. Now the white is 2 layers deep, it never comes within 2 layers of the top surface, and it is measured from the part's outside shape before any socket or slot is cut. Check every painted part in the slicer's top view for colour coming through.

### Look at what a socket's ceiling becomes in the print pose

A fuselage section printed on end turns every forward-facing wall of a socket into a ceiling. Around the Hawk's round wing leading edge, the intake pod's socket printed as a flat overhang and came out rough. A small filler moulded on the wing root, ahead of the leading edge and hidden inside the pod, gives the socket a 45° roof instead. The visible change is only a pointed seam. Likewise, cut a section where a vertical face would otherwise be a ledge part way up the print: the Hawk's nose is now cut on the dome face at the canopy front, so that face sits on the bed.

### Make fragile tips separate push-in parts

A pitot probe or aerial moulded on a big section means reprinting the section if it snaps. Give it a plug into a hole in the parent part, and put the plug on the cheap part (the probe), so a break costs a 10-minute reprint. Keep the plug's end full-width, because it is the bed face, and put the lead-in chamfer in the hole instead.

### Keep a stand's key out of decorative parts

The Hawk's stand key first ran right through the smoke pod and into the belly, which left a square hole through the pod when the model sat on its gear. It is now a blind socket in the pod only. Before you route a load path through a part, check how that part looks when the stand is not fitted.

### Split a thin painted wing on its chord plane

A flat-bottomed wing prints well, but it looks wrong from below and its underside markings end up in the first layers, on the bed. Splitting the wing on the chord plane gives two halves that each lie flat on the split face with their outer skin facing up. Both skins keep the true aerofoil, and the markings on both print as top layers, which is where lettering and roundels come out sharpest. Thicken the trailing edge so each half keeps at least 2 lines there, and put the alignment pins only where each half is at least 2 mm thick.

The Hawk went back to a one-piece wing in v23 (the user's choice): it stands on a flat root cut, tip up, like the Halifax panels. Put the cut where the fuselage covers the wing's top along the whole chord and the section is complete (no body over it), or the root face carries an overhang. Anything that sticks out of the skin at right angles to the span (fins, fences) becomes a shelf in mid-air on end: make those separate parts.

### Bound a "near the bottom" paint region by height as well

Painting "everything within d of a downward-facing surface" also catches every other downward face: on the Hawk that meant the pods' tapering undersides, high on the fuselage side, which turned white and covered the lettering and the roundel. Also clip such a region to a band just above the fuselage's bottom line.

### Trim a moving part against the swept shape of its neighbour

An all-moving tailplane must clear the fuselage side through its whole travel. Turn the fuselage through the travel range about the pivot axis, union the copies, grow the result by a small gap, and subtract it from the tailplane. That gives the root shape directly, with no fiddling.

### Fix the X2D's filament-to-nozzle map

Bambu Studio's "Auto For Flush" picks a nozzle for each filament per project. On one Hawk build it moved the base red onto the second nozzle, whose process preset runs outer walls at 50 mm/s instead of 200, and the fuselage plate's estimate rose from 11 to 15 hours with identical geometry. `kitlib.write_3mf(..., filament_map={slot: nozzle})` now writes a fixed map ("Manual"). When a plate's time jumps, compare `filament_map` in the G-code headers before suspecting the model.

### Check for sealed hollows

A void that doesn't reach the outside is a separate, negative-volume shell. `largest_piece` drops it, which silently fills the hollow. The Hawk nozzle's deep pipe stopped 0.9 mm short of the exit and printed solid for several versions. Make each void open into the next, and check `decompose()` for negative volumes.

### Hawk coupon test print 1 (v24/v25)

- **A snap boss on a thin tail root is too weak.** At 4 mm root thickness the boss's prongs were short and the slot left little material; it also turned too freely. Fixed tailplanes on their own aerofoil as a plug are stronger and simpler.
- **Centre a key slot in the part it cuts.** A slot placed at a fixed height broke through the wing's underside where the wing thins towards the outer end of the key. Place it midway between the skins over its whole footprint.
- **Fits differ by print orientation.** The same key slot cut through a wing printed on end and a fuselage section printed on end came out looser in the fuselage. Give each part its own fit.
- **Cut recesses around attached detail.** The wheel-well recess, cut after the fins were added, left a fin floating over it. Subtract the detail from the recess first.
- **Bambu Studio refuses names containing `<>:/\|?*"`**, including plate names.
- **Make snap prongs long.** The wheel's mushroom boss, about 3.4 mm free with prongs 1.55 mm thick, broke off on the first push. Running the boss right through the wheel, with the head clipping over the far side, gave about 8 mm of free prong and about a fifth of the bending strain.

### Trace small parts from the kit maker's own part drawings

The Hawk's smoke pod took four tries from descriptions, a sketch and a perspective render, and each moved further from the real shape. What worked: the kit instructions' separate side view of the part and the parts-sheet outlines (flat, true profiles), traced by pixel and scaled to the calibrated side view, then shown overlaid on the drawing before building. Ask the user for that drawing first, and don't take a feature in a render (here a "tail point") as part of the shape without checking where it ends on a true side view.
- **Leave a real margin on a snap's squeeze.** The v27 wheel head closed to 5.4 mm against a 5.6 mm bore: 0.2 mm on paper, but the hole printed tight and the boss broke. v33 leaves 0.8 mm (head closes to 5.8 in a 6.6 bore) and keeps the hold to 0.4 mm a side.
- **A slot across the layers prints in whole layers.** In a part printed on end, a slot whose faces are horizontal in the print comes out a whole number of layers wide, so a small drawn clearance can become a large one. Put such faces on layer boundaries (from the part's bed face) and size the mating part to whole layers too.

### Hold a slide-on part with one-way snap teeth

The Hawk's leading-edge fences are C-shaped collars that slide onto the wing with a tongue in a groove top and bottom. A snug side fit (v28), deeper grooves, and grooves lined up with the wing's print layers (v34) all left them loose: a slide fit tight enough to hold is too tight to assemble. Small teeth on the tongues fixed it (v35, `_fence_teeth`): 0.4 mm on the longer, springier top arm and 0.3 mm underneath, riding the groove floors at zero clearance and dropping into pockets at the end of travel. The collar springs open on the way in and shuts on the teeth. Start each tooth's root inside the arm so it prints as one piece with it (the first version left the teeth floating beside the arm). The parts never need to come apart again, so square retaining faces are fine.

### Calibrate the second nozzle's filament, and slow it down

Thin white markings from the X2D's second nozzle came out rough. Thicker layers would not have fixed it (0.24 mm was considered and dropped). Two things did:
- **Calibrate each filament on the nozzle it runs on.** Bambu's Flow Dynamics calibration gave K 0.35 for the white on the right nozzle; the flow-rate calibration confirmed 0.98. K is stored on the printer against the AMS slot, not in the 3MF, so a new filament or slot needs its own run (Bambu Studio: Calibration tab, pick the right nozzle).
- **Slower speeds on the second nozzle:** outer wall 30, inner wall and top surface 80, internal solid infill 100 mm/s (the last three entries of each speed list in `hawk/cad/bambu_x2d_project_settings.json`). The Halifax's template still has 50 and 200; copy these when its camo colour on that nozzle needs it.

## What the Vulcan added (started 2026-11-13, in a cloud session)

- **A cloud session can do the shape work.** `uv venv --python 3.12 .venv` and `requirements.txt` install in about a minute. What it lacks is Bambu Studio (no slicing) and `ref/`: the user uploads references in chat, and they go straight into `ref/<aircraft>/`.
- **Reference sites often refuse automated downloads.** Wikimedia Commons rate-limited the shared address, and Scalemates and vulcantothesky.org turn bots away (the latter names AI agents in `robots.txt`). Don't work round that: ask the user to download the file.
- **Don't settle a dimension on two drawings that may share a source.** Two public silhouettes both drew the Vulcan 405 mm long at 1:72 (nose to tail cone), and I took the published 30.45 m to include the probe. The Airfix painting guide (from their scanned kit) gave 422.5 mm, which is 30.45 m without the probe and 32.3 m with it, as published. The silhouettes had the wing right and the tail cone 17 mm short. A kit maker's flat views outrank hobby silhouettes; ask for them first.
- **Wing area is a strong check on a planform.** It came out 13% low when an elevon hinge line was traced as the trailing edge, and within 1% once the planform was right (0.25% on the Airfix plan). It does not check the fuselage: the short tail cone passed it.
- **A silhouette sheet traces by machine.** Row and column extents of a black silhouette give the leading edge, trailing edge and body lines directly, with no hand reading (`common/tools/silhouette.py` does the same for shaded drawings). Views on one sheet still need their own scales: the head-on view was 12% taller than the side view.
- **Ruled lofts as point rings in manifold3d** (`ring_loft` in `vulcan/cad/vulcan.py`) need no CadQuery: the whole airframe builds in about 10 s, and sheared rings make a fairing along a swept edge (the intake lips).
- **A thick delta's root is not an aerofoil.** Lofting the Vulcan's inboard wing as a NACA section put a hump where the wing meets the fuselage (user: "a curve I don't see in the references"). Over the engines the top crests just behind the intake lip and runs straight to the trailing edge. Look at where a wing's top meets the body in the side view before choosing its section.
- **Read the plan view for where a fin starts.** The Vulcan's side view shows a level top line up to the fin's leading edge, so I ended the fin there. The top view shows the fin running 80 mm further forward as a thin ridge, with the body falling away and narrowing beneath it. A level top line in a side view can be two parts.
- **Engines buried in a wing still show.** The jet pipes straddle the trailing edge: put them at its height, not below the wing, so their tops rise through the upper skin.
- **Smooth a blended surface as a height field.** Where the top of a wing-and-body is single-valued in z, sample it on an (x, y) grid from slices, close it with a rolling ball (1D grey closing across the span, then along the chord), and union the difference back as a height-field solid. Mark 'no surface' as a deep drop-off before closing, or the ball fills the air in front of an intake lip. Plot sections before and after: the renders hid that the first pass did almost nothing.
- **Cut a door panel from the shell's own skin.** A bay is an opening with a ledge; the closed door is the shell material inside the opening's outline (shrunk by the fit) below the ledge, so it carries the surface's shape and panel lines with no extra modelling. If the panel comes out with holes, the surface is wrong there: the Vulcan's bomb doors showed the belly had been lofted as a tube where the real one is a flat keel.
- **A recess on a part's bed face needs sloped walls.** The roof plate's recess left a 1.5 mm ledge over the bed; a 45 degree edge on plate and recess (the hull of two offset slabs) removed it.
- **With upper and lower shells, stand every key upright in the assembled frame.** The Vulcan's outer wings split on a plane tilted 3 degrees from the centre body's. Keys square to each part's own split would not all go on in one direction; upright keys (and spars across the wing joint, which also straddle the split) let every upper shell drop straight down. Find each slot's depth from the material there (try heights deepest first, keeping a wall) and report the places with no room.
- **Build an opening from one measured outline, not a primitive.** The Vulcan's intake mouths were superellipses with a taper for several versions and never looked right. What worked: measure the opening's corners and ends on a head-on photo (scale from the fuselage diameter), build the outline as a convex hull of those points with rounded corners, sample it evenly with normals, and loft both the lip (outline grown along a half-round) and the duct from it. A feature that only shows from the side (the inner wall bowing forward) is an x offset on the same rings.
- **Check each part for loose pieces after every shape change, and read the report.** Enlarging the Vulcan's intake mouth left a 25 mm3 strip of duct floor loose in the upper shell: the section joint at y 57 cut through the lip's outer end, which was all that held it. Put joints clear of any feature that wraps round an opening. An opening whose floor rises above a split plane always leaves a thin sheet in the upper part: make sure it stays joined along an edge.
- **Run the overlap check on every option, not one configuration.** The gear-down door frame clashed with the nose leg; it had only been checked with the closed doors.
- **Put the split between shells where an opening's floor allows.** Any part of a duct floor above the split plane becomes a thin sheet in the upper shell. Set the plane just above the floor's highest point, and say what it costs: the floor then prints as a low ceiling in the turned-over lower shell.
- **A height-field fill needs clipping to the planform.** At an edge the grid slopes from the surface to 'nothing' over one cell: burrs along leading edges and crumbs ahead of undercut lips. Intersect the fill with the solid's own shadow shrunk by a cell or two (`solid.project().offset(-2)`).
- **Vary a lip's thickness round the opening.** One thickness made the Vulcan's intake read as a rimmed hole. From the photos the brow is half the opening's height at one end and a third of that at the other, and the lower lip lighter: thickness as a function of position and of the outline's normal did it.
- **Trace a camouflage pattern by colour difference, and commit the outlines, not the image.** On the Airfix sheet green and grey separate cleanly on r - b; a median filter removes panel lines, small holes are filled, and the result is a handful of polygons in model coordinates (`vulcan/tools/trace_camo.py` -> `camo_xm594_top.json`). The colour build reads the JSON, so it runs without `ref/`.
- **Measure the painted skin on the whole assembled aircraft.** One skin solid (everything within the skin depth of the top and sides of the full airframe) intersected with the pattern's prism paints every upper shell without touching joint faces, key slots or bays, and the shell split keeps the underside one colour. The Vulcan's whole colour build takes 20 s.
- **Only fill where there is a crease.** A height-field fill laid over the whole upper surface differs from the true surface by its sampling error everywhere, which shows as ragged slivers on curved parts and a sawtooth along swept edges. Keep the fill only where the closed surface is above the real one by more than a threshold (dilated a few cells), and use a grid fine enough in the direction a swept crease crosses.
- **An intake in a wing's leading edge is the leading edge.** Lofting the lip as its own body and unioning it onto a thin aerofoil gave a rim on a wing, however the lip was shaped (three rounds of review). What worked: make each wing section across the intake start on the lip's outer surface and hold the lip's height behind the nose, letting it go over a long distance. Ask early whether a feature is part of a surface or something added to it.
- **Judge a head-on line from an exactly level view, and allow for a photo's eye height.** Ground photos of the Vulcan are taken from below the wing, so the swept-back outer end of the intake looks lower than it is; measuring them made the mouth's lower lip rise 3.4 mm outboard, which on the model read as the whole mouth rotated up. Draw the line the way the eye reads it on the model (level bottom, sloping top) and check it in an orthographic, level view.
- **Cut an opening from the surface it sits in; don't build it as a part and blend it on.** Five rounds of the Vulcan's intakes built the lip as its own loft and blended the wing into it; it always read as a separate piece. What the user asked for, and what worked: a blunt, smooth wing nose first (caps merged with a smooth maximum, so no creases), then the mouth cut straight back into it with the edge rounded where the cut meets the surface (find the surface per outline point and flare the cut there). The lip then comes out of the wing's own skin, and the mouth's edge sits wherever the nose surface puts it.
- **Inboard of a flat-bottomed body, make the wing's underside flat too.** The Vulcan's wing followed its aerofoil underneath and touched the belly's level only near 30% chord, so the flat-sided keel stood proud as 'shoulders' with a scalloped trough beside it, and the underside blend could only round the corners. A short ramp behind the leading edge, flat to near the trailing edge, then a quick rise, made the wing and keel one surface. Check long features hung below the surface (jet-pipe fairings) after flattening it: they can be swallowed.
- **A flat-sided add-on (keel, fairing) must stay inside the body wherever the surface beside it is not level with its bottom.** The Vulcan's keel was wider than the round fuselage at both ends; wherever the wing's underside was still ramping down (behind the intakes) or rising to the trailing edge (between the jet pipes), its square corners showed as wedges and walls. Taper its width to follow where the neighbouring surface meets its level, and check sections at both ends.
- **Plan the plate colours before adding markings.** The Vulcan's camouflage plates already held grey, green and black; roundels add red, white and blue. What kept every plate at five: the glazing and the serial in the roundel's dark blue instead of black, and the nose shells moved onto the wing plates (which carry the other roundel) rather than the centre plate (which needs black for the ducts). Count each part's colours and group parts by colour set.
- **Take side markings and camouflage from the side view, top ones from the top view, and say where each applies.** Projecting the top view's camouflage down the nose sides put the wrong pattern there and stopped it at the shell split. A traced side view, used only in zones where the surface faces sideways (nose sides, tail cone, fin), put the demarcation line where the drawing has it.
- **A tongue moulded on a tilted split plane needs its socket cut past the joint.** The Vulcan's outer wing shells split on a plane tilted 3.7 degrees to the centre body's; the root tongues lie in the wing's plane so they print flat, and their sockets in the centre shells must run 1 mm past the joint line, or the tilted end leaves a 0.2 mm sliver of centre shell in the way.
- **Print round, glazed sections on end as one piece.** Splitting a nose with a canopy into upper and lower shells puts a seam through the canopy and the nose markings; standing it on its rear face gives ring-shaped layer lines and a whole roundel. Join it with a tongue moulded on the next part's split plane (half on each shell), into a socket in its bed face (a short bridge).
- **A slot cut to a part's own shape traps it if the part widens inwards.** The Vulcan's fin root did; the static overlap check was clean. Move every part back along its path in steps (`vulcan/tools/check_assembly.py`), and pull it straight off too: if nothing catches, nothing holds it on.
- **Check the balance before choosing the undercarriage.** At 15 % infill the shells carry most of the weight, so a delta's broad wings pull the centre of gravity aft: the Vulcan's was behind its rear wheels. Weigh shells and infill separately, and aim for 5 to 20 % on the nose wheel.
- **Ragged paint in a render is a fault until a depth-buffered view says otherwise.** The canopy windows' teeth were blamed on the renderer for three versions, after looking at sections at only three heights. They came from clipping a paint region with the very surface it was painted on.
- **Crop a coupon to include both halves of the joint.** Two coupons were cropped at the joint line, which cut off the tongues they were there to test.
- **Pin the geometry library.** manifold3d 3.2 to 3.4 built the kit without an error but with parts missing; 4.0 fails outright. Compare part volumes with the committed STLs after any change of environment.
