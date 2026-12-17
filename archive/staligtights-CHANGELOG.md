# Changelog

## 0.4.0-wip (2026-12-16) - force direction arrow, fast strong infill, rebar bench

- **Force direction arrow** (Extensions > Staligtights > Add force direction arrow): a flat arrow
  above the model that is never sliced (no sliceable decorator, so CuraEngine never receives it).
  Turn it with the Rotate tool; Skeletonise then turns the bays or lattice so the ribs run along the
  force and the diagonals brace it. At an angle where whole default bays do not fit, the bays are
  made smaller (half, then a third) and the message says so. Removed by Remove all.
- **Fast strong infill** (one click on the selected model): Infill Line Multiplier 2 at half the
  density (same plastic: two lines side by side at twice the spacing) and, where it stays inside
  Cura's own 0.75 x nozzle warning, infill layers at twice the layer height. Every per-object
  setting changed is remembered and put back by Remove all (now "Remove all Staligtights changes"),
  as the skeleton's wall count already was.
- `core`: `SkelParams.angle`, `arrow_mesh`; per-object setting overrides generalised from the wall
  count to any key.
- New `tests/bench_rebar.py`: 3 x 2 mm solid bars every 20 mm, alternating X/Y, recessed into the
  walls or as plain infill. Finding: recessed bars cost 17 % weight and 36 % time for stiffness that
  only keeps pace with the weight; not built into the plug-in.
- Real Cura 5.13 self-test (no slicing): arrow at 30 degrees read back as 30.0 and not sliceable,
  aligned pockets added, fast infill set multiplier 2 / density 5 % / line distance 24 mm, and
  Remove all put the multiplier back to 1 and the walls back to 2. **Not tested:** Cura's own Slice
  button with these, any print, Windows, Mac; at the common 0.2 mm layer on a 0.4 mm nozzle the
  thicker infill layers are skipped (0.4 mm is past Cura's warning), so the one click only doubles
  the lines there.

## 0.3.6-wip (2026-12-16) - infill shoot-out and hollow sphere bench

- New `tests/bench_infills.py`: 40 mm cube, Cura's patterns (cubic, gyroid, cubic subdivision,
  octet, quarter cubic, lightning), Infill Line Multiplier 2 and 3 at the same weight, Infill Layer
  Thickness 0.4 mm, and internal voids (sphere, sphere with tower, teardrop). Results in
  DESIGN_NOTES and `docs/bench/bench_infills.json`.
- Finding: the hollow sphere costs 6 % weight and 16 % time for no gain per gram; 0.4 mm infill
  layers are 15 % faster at the same weight; doubled lines give 13-18 % more layer contact.
- Bench fixes: `run_engine` line-distance multipliers for cubic subdivision (3) and lightning (1.6)
  now match Cura's own formula; `deposit` and the layer maps spread thick infill over the layers it
  fills.
- No plug-in code changed; version string bumped only.

## 0.3.5-wip (2026-12-16) - thick gyroid bench

- New `tests/bench_gyroid.py`: 60 mm cube, Cura cubic 15 % and gyroid 15 % against a thick gyroid
  sheet (20 and 30 mm cells, 1.0 and 1.5 mm walls, same weight) made with marching cubes and printed
  as a solid infill mesh. Adds a layer-to-layer contact measure and the skin bridge span from the
  G-code. Results in DESIGN_NOTES and `docs/bench/bench_gyroid.json`.
- Finding: 30 mm / 1.5 mm cells give 29 % more layer contact per gram than cubic at 15 % more time
  (infill speed); stiffness proxies cannot separate them; top skin bridges 9-14 mm. Untested in
  print.
- Needs scikit-image for the bench only (not the plug-in).
- No plug-in code changed; version string bumped only.

## 0.3.4-wip (2026-12-10) - tiered cube bench

- New `tests/bench_tiers.py`: a 40 mm cube with a column joined to the top and bottom over 25 % of
  the footprint, 1 or 3 tiers (solid 1.2 mm internal slabs), solid or walled-ring column, against
  the 15 % infill control. Results in DESIGN_NOTES and `docs/bench/bench_tiers.json`.
- Finding: the 25 % column is level with infill per gram in the proxies; tiers cost about 12 %
  weight for a large wall-buckling margin (calculated, untested) and shorter bridges.
- First run used a 60 mm cube and a ring that came out solid (25 walls instead of 10); both fixed
  before the figures were kept.
- No plug-in code changed; version string bumped only.

## 0.3.3-wip (2026-12-10) - cube bench: shell with a central pillar

- New `tests/bench_cube.py`: 40 mm cubes at 20, 40 and 60 mm tall, 15 % infill control against a 0 %
  infill shell with and without a central wall-only pillar (8 and 14 mm). Weight and time from the
  real CuraEngine, squash and side-load stiffness proxies from the G-code. Results in DESIGN_NOTES
  and `docs/bench/bench_cube.json`. `tests/bench.py` `deposit` takes a height.
- Finding: pillar is not a better use of plastic than infill in these proxies; empty top layers must
  bridge (untested).
- No plug-in code changed; version string bumped only. 2 new tests.

## 0.3.2-wip (2026-12-10) - no-infill lattices in the bench

- `tests/bench.py` adds no-infill lattice variants (24 mm with 5, 6 and 8 wall ribs, 16 mm with 5,
  24 mm cut through) against the 4 wall / 15 % control; results in DESIGN_NOTES and `docs/bench`. On
  this plate none matches the control per gram or per minute.
- No plug-in code changed; version string bumped only. Proxy stiffness, no prints.

## 0.3.1-wip (2026-12-10) - bench: control against the skeleton modes

- New `tests/bench.py`: slices a plain control (4 walls, 15 % infill) and the skeleton modes (bays
  with floor, bays through, 24 mm lattice, plus 5- and 6-wall rib variants with matching controls)
  in the real CuraEngine on the same base settings, then scores weight and time from the G-code and
  three stiffness proxies (flat beam sections, 2-D racking, 2-D in-plane bend) from the plastic
  actually laid down. `--exp` changes the stiffness exponent, `--reuse` re-scores kept G-code.
- Result (DESIGN_NOTES, README, `docs/bench/bench_report.json`, `docs/images/bench.webp`): on this
  plate no mode beats the control on strength, speed and weight together; floor version about 70 %
  as stiff at equal weight and 12 % slower; through-cut 22 % lighter, 14 % faster, far weaker.
- No plug-in code changed; version string bumped only. 4 new tests for the bench maths (50 total).
- **Not tested:** any print or break test; the stiffness figures are proxies; Cura's own Slice
  button, Windows, Mac.

## 0.3.0-wip (2026-12-10) - big triangles and all-wall ribs

- **Big triangles in bays** is the new default skeleton layout: roughly square bays, each split
  along a diagonal (alternating, Warren-truss style) into two big right triangles with rounded tips.
  The small equilateral lattice stays as an option.
- **Ribs are set by walls:** "Walls round each pocket" (default 5) gives rib = 2 x walls x the
  model's line width, so ribs print as walls only. The model's per-object `wall_line_count` is
  raised to match and restored on Remove.
- Core: `rib_for_walls`, `rounded_convex`/`_inset_convex` (general convex inset with true-arc tips),
  bay layout, best layout chosen by material removed.
- Engine harness: derives `infill_line_distance` from the infill percentage like Cura's frontend
  does; reads print time from `;TIME_ELAPSED:`; samples whole lines (not midpoints) in layer checks;
  new comparison against 5 walls / 20 % infill.
- **Correction to 0.2.0:** the plate numbers in 0.2.0 were sliced at an effective 10 % cubic infill,
  not 15 %, because the harness changed the percentage but not the engine's line spacing. Fixed and
  re-measured here.
- 5 new tests (46 total). In real Cura 5.13: wall count 2 -> 5 on Skeletonise and back to 2 on
  Remove; all three skeleton variants added cleanly.
- **Not tested:** Cura's own Slice button with pockets, Windows, Mac, prints, strength tests.
  Stiffness figures are back-of-envelope beam sums, not FEA or tests.

## 0.2.0-wip (2026-12-10) - skeletonise

- New **Skeletonise** tool: filleted equilateral-triangle pockets cut from the top face on a
  triangular lattice, even rib width, optional solid 1.5 mm bottom layer (or through cut). Core:
  `plan_skeleton`, `SkelParams`, `rounded_triangle`, `pockets_mesh`; `voxelise(..., extras=True)`
  returns per-column run count and exact top and bottom heights. Extension: menu item, settings and
  dialog fields, second node type "Staligtights skeleton" (cutting mesh), shared Remove.
- Test harness: `tests/run_engine.py --part plate` slices the plain, floor and through variants in
  the real CuraEngine and checks the G-code layer by layer.
- 10 new tests (41 total). Self-test variants for skeleton run inside real Cura.
- **Tested for real:** planning and adding both skeleton variants in Cura 5.13 (node bounds,
  settings stack, dialog), real CuraEngine slicing of both. **Not tested:** Cura's own Slice button,
  Windows, Mac, any print or strength test, other part shapes than a flat plate.

## 0.1.0-wip (2026-12-10) - first build

Project started 2026-12-09.

- Core engine `plugin/Staligtights/core.py`: voxelise, depth field, hex-grid vertical tubes with 45°
  cone ends, one closed mesh, memory budget, cancel, progress.
- Cura extension: *Extensions > Staligtights* (Add tubes / Settings / Remove all), worker thread
  with progress and Cancel, settings window, per-model settings for the two methods (cut-out void,
  walls only inside infill).
- Checking installer (`install.py`, launchers for Linux, Windows, Mac) that installs through Cura's
  package manager, confirms from Cura's log, and refuses to touch a damaged `packages.json`.
- Docs, PDF manual, picture page, tools (`build_package.py`, `make_pdf.py`, `history_log.py`).
- Bugs found only by running in real Cura 5.13 and fixed before release: indexed mesh crashed the
  normals call; Cura's automatic drop-down shifted the tubes; settings window failed on a missing
  QtQuick version; infill lines appeared inside tubes until `infill_line_distance` was set to 0.

**Tested for real:** 31 unit/installer tests; plug-in load, add-tubes (4 variants), settings window,
install/confirm/uninstall in Cura 5.13 AppImage on Linux under Xvfb; real CuraEngine slicing of the
tubes.
**Not tested:** Cura's own slice button with tubes (sandbox killed the engine), Windows, macOS, any
real print or strength test, 7th-gen i3 timing, the CI workflows.
