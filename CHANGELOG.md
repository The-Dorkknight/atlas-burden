# Changelog

## 0.1.7-wip (2026-12-22)

- **New section 6.11, filleted inside corners (Matthew's idea):** 12 open boxes and 11 filled boxes
  solved. Upright 5 mm fillets in an open box: +6 % weight, +48 % strength when filled, 27 % better
  than thicker walls of the same weight. In a closed, infilled box a third outer wall does better.
  Extra material at 3-way corners hardly pays.
- Two new loads for that section: twist, and a press on one top corner. Figure 11, one more
  technique in the defensive publication list, one more print to try. Raw data
  `archive/bench/bench_tray.json`, `bench_league.json`.
- Charts no longer carry a time stamp or random ids. The git history now uses one shared set of
  pictures for all builds not yet published, and only the newest build carries the PDFs.

## 0.1.6-wip (2026-12-22)

- **The correction now comes first:** a red notice and a wrong-versus-right table open the paper,
  the web page and the promo pages.
- **The old strength scores are out of the main text.** They move to Appendix C at the very end, and
  every old chart carries a red "WRONG" stamp. The old Figure 1 (time against stiffness per gram) is
  one of them; 0.1.5 still showed it near the front.
- **New section 2, wrong versus right:** the same 43 slices scored both ways. The old score gives 87
  to 100 for all of them, the stress calculation 90 to 170.
- **Withdrawn, not yet re-calculated:** strength of the skeleton plates, empty shells, recessed
  rebar, 30 mm gyroid cells and thicker infill layers.
- The ideas are rewritten around the stress calculation and renumbered (section 4.x is now 6.x).
  Four techniques added to the defensive publication list.

## 0.1.5-wip (2026-12-22)

- **Correction:** the stiffness and weakest-layer scores per gram only counted plastic per layer and
  favoured infill. Verdicts for the tubes changed; the old scores are marked.
- **New section 4.15, the league table:** 43 insides in one box against one control (15 % cubic, 20
  % always listed), scored by a finite-element stress solve of the real G-code under four loads.
  Includes the 0.2 mm void with 2 to 6 walls, long tapers, honeycomb, upright ribs, and triangle
  mixes. Figures 12 and 13.
- Print list, limits and sources updated. Raw data `archive/bench/bench_league.json`, solver in
  `archive/bench-scripts/fea/`.

## 0.1.4-wip (2026-12-22)

- Every remaining study with geometry left dangling in the infill re-run tethered (Cura Staligtights
  0.5.1): the first tube study's 60° cone, support-30° and infill-mesh rows (anchored with feet),
  the hollow sphere with its tower to the skins plus four arms to the walls, and the teardrop with a
  tower to the skins. Tethering removes the per-gram loss everywhere; nothing beats more infill.
  Other studies checked and not affected. Raw data `archive/bench/bench_tubes_rerun.json`,
  `archive/bench/bench_infills.json`.

## 0.1.3-wip (2026-12-22)

- **Section 4.1 re-run:** Matthew saw in Cura that the first tubes stopped 2.5 mm short of the skins
  and floated in the infill. Re-run with Cura Staligtights 0.5.0: floating tubes add nothing to the
  weakest core layer (78 % per gram); anchored skin to skin +61 %, with stalagmite / stalactite feet
  +84 %; plain 20 % infill at the same weight still does more (143 % per gram) and prints faster.
  New figures 4b (section sketch) and 4c (bench).
- **Section 4.11 re-run:** the sphere's tower also floated; carried to the skins it breaks even per
  gram. Other studies checked: none had a floating part.
- **Section 4.13:** the force arrow is replaced by clicking the face the force pushes on (red swirl,
  as in Cura Stress View).
- New measure in both re-runs: weakest core layer (smallest plastic area of any layer inside the
  walls, between the skins). Raw data `archive/bench/bench_anchor_*.json`, scripts in
  `archive/bench-scripts/`.
- Summary, ranking table and print list updated.

## 0.1.2-wip (2026-12-17)

- Faded stagger added to section 4.14 as a possible design-around of US 11,813,789's wording: the
  shift ramps in
  and out over 4 or 10 infill layers, so the first and last infill layers are unshifted and no bead
  height changes
  by more than about 6 % from the bead below. 4-layer fade: +60 % weakest plane, same as the fixed
  stagger;
  10-layer fade: +60 % in the middle but only 104 % in the ramps.
- Weakest-plane score now treats bead ends within 0.04 mm of a plane as meeting there (a tiny offset
  is not a
  stagger); fixed-stagger results unchanged. Bead heights in the score now come from the infill
  layer below.
- Defensive-publication item 9 extended to cover the fade. Ranking table updated.
- **Not tested:** any print. The faded G-code is for scoring only.

## 0.1.1-wip (2026-12-17)

- New section 4.14, the final test: staggered thick infill (wide 0.8 mm infill beads 0.3 or 0.4 mm
  tall, shifted
  half a wall layer in Z by post-processing Cura's G-code), with a new weakest-layer-plane score.
  Result: about
  +50 to +60 % on the weakest plane at the same weight (proxy).
- Correction: plain 0.4 mm infill layers (section 4.9) score 19 % weaker on the weakest layer plane;
  wide lines
  restore it. Ranking table, short version and test plan updated.
- Patent note on the ADDMAN family (US 11,813,789, US 12,017,407, US 11,331,848, EP 4 094 924 A1)
  against the
  stagger; defensive-publication item 9 added.
- Bench helper fix: `with_infill_distance` now uses an overridden infill line width (needed for 0.8
  mm lines).
- **Tested for real:** slicing in CuraEngine 5.13 and scoring from the G-code. **Not tested:** any
  print; the
  post-processed G-code was not checked for printing.

## 0.1.0-wip (2026-12-17)

- First version. Ties together every bench from Cura Staligtights 0.1.0 to 0.4.0 (2026-12-10 to
  2026-12-16): hidden tubes, skeleton plates and wall-count ribs, no-infill lattices, shells and
  pillars, tiered columns, thick gyroid, doubled infill lines, thicker infill layers, Cura's
  patterns, hollow sphere, rebar and the force-direction arrow.
- Figures redrawn from the raw bench data (`tools/figures.py`); raw data and the bench scripts as
  run are in `archive/`.
- Cover artwork by Matthew Armstrong.
- **Tested for real:** slicing in CuraEngine from Cura 5.13 and scoring from the G-code. **Not
  tested:** any printed part, any strength test.
