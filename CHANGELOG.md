# Changelog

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
