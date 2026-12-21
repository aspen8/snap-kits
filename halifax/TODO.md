# To do

## Next build

Done on 2026-12-09 (see HANDOFF): after joint test 3, the dorsal turret sits on a flat seat, the tail turret is round in plan, and the wing slots get supports only there. The turret test printed well. On 2026-12-20 the fuselage codes and roundels moved up 2.5 mm. Then the nose canopy seat, glazing crush ribs and loose turret spindles changed: the canopy and spindle test printed: canopy good, spindles fell out. On 2026-12-21 the spindles got crush ribs in three trial heights: print `halifax_spindle_test.3mf` (with fresh turrets), set `SPINDLE["rib_h"]` to the height that holds, then rebuild and print the full kit.

## After the test print of the current iteration (flexing keys, built-in pegs, D/F pop-in)

- [ ] **Rear fuselage and the code letters.** The codes are now press-in inlays in the on-end rear section. Consider instead:
  - **Option A:** print the rear fuselage in left/right halves lying flat, like the earlier model, so the codes and roundel print in as colour.
  - **Option B:** keep the on-end section, but cut the code/roundel area out as a flat-printed side panel that slots in, with the lettering printed into it.
  - Decide from how the inlays look and fit on the test print. Weigh layer-line visibility (on end hides them), colour changes on the fuselage plate, and how well the joints show.

## Functionality (where it conflicts with scale accuracy, favour function)

- [ ] **Print-in-place hinged control surfaces.** Explore ailerons, elevators and rudders that move: hinge knuckles printed in place on a pin, or a clearance hinge line about 0.3 mm. Check what the X2D clearances allow with a small test coupon first.
- [ ] **Stronger prop and wheel shafts.** Make the prop shafts and wheel axles thicker than scale where needed, for example 4 mm or more, with a larger flange and collar. Also try:
  - printing them on their side so the layers run along the shaft;
  - using a D-flat or hex in place of round where the part must turn with the shaft.
  Re-run the pin fit test at the new sizes.
