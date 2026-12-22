# Design notes and research

Written 2026-12-10. Everything here is either a source I read, a thing I measured, or marked as
untested.

## Where the idea comes from

- **Adrian Bowyer, RepRap Ltd, "phantom fibres" (2018).** Hollow cylinders added inside a part make
  the slicer print extra walls round them, which behaves a bit like fibre reinforcement. Bowyer
  wrote a FreeCAD macro that inserts angled hollow cylinders, and printed a part with tubes at the
  stress point (found with FreeCAD's finite-element tool) next to one without. The post is at
  <https://reprapltd.com/fibre/>; press coverage at 3D Printing Industry and Fabbaloo repeats it. I
  recall a figure of about 54 % improvement in the stress-zone test; check the post itself before
  quoting any number. Not reproduced here.
- **Onshape FeatureScript "bubbles".** Inspired by the RepRap post, someone made a FeatureScript
  that fills a chosen region with spherical voids so the slicer puts perimeters through it
  (<https://forum.onshape.com/discussion/comment/80857>). Forum members raised doubts about layer
  shear and about slicers changing skin settings near internal holes. Unresolved.
- **Hackaday (2025-10-12), "Removing infill to make 3D printed parts much stronger".** Hollow
  cylinders printed to add more walls inside a part; comment threads mention adding negative objects
  to get thicker effective walls
  (<https://hackaday.com/2025/10/12/removing-infill-to-make-3d-printed-parts-much-stronger>).
  Anecdote, not a test.
- **3DJake hollow-cylinder PLA test:** a visual test with no numbers (noted in my earlier research;
  not re-checked).

What the sources do **not** give me: a controlled comparison of tube diameter, spacing, cone ends or
interface shape. So the defaults here (3 mm, 9 mm spacing, 45° cones) are engineering guesses chosen
to print cleanly, not optimised values.

## How Cura lets a plug-in do it

- A scene node with per-model settings (like Cura's own support blocker) can carry `cutting_mesh`,
  which subtracts its volume from the model *before* walls are generated. So the model's own wall
  count wraps every tube (Bowyer's effect, without editing the model). For the cut to leave a hollow
  tube, the node needs no walls, no top/bottom skin and no infill of its own.
- `infill_mesh` is the alternative: walls added only inside the infill area.
- CuraEngine uses `infill_line_distance`, not just `infill_sparse_density`. Both must be 0 or the
  engine fills the tube with lines (observed, then fixed; `core.MODE_SETTINGS` is the single source
  of truth).
- Cura's automatic drop-down moves any floating node onto the build plate. For the tube node this
  moved every tube down by the keep-out distance (3 mm), found in the live app and fixed by turning
  AutoDropDown off for that node.
- Uranium's fast normal calculation wants an unindexed triangle list; an indexed mesh raised a
  shape-mismatch error (found live, fixed).
- QML `HoverHandler` needs `import QtQuick 2.15` (found live, fixed).

## Measurements (real CuraEngine, Cura 5.13 resolved settings, Ender 3 profile, 40 x 40 x 30 mm box, 10 % infill)

| Variant | Total extruded (mm of filament) | Notes |
|---|---|---|
| plain | 4373.6 | baseline |
| void (cone 45°) | 5647.1 | 16 tubes, 384 mm of tube, 2488 mm³ void; **0 extrusions inside tubes** at z = 15 mm, 582 in the wall rings |
| void, cone 60° | 5653.3 | no support layers |
| void, support angle 30° | 5647.1 | support never engaged inside the tubes |
| infill mesh | 5262.8 | +20 % |

So void mode adds about 29 % filament here; print time was not measured. This is one box, one
profile and one density, not a benchmark.

## Geometry choices

- **Vertical tubes only.** They need no support, are trivial to plan, and align with how layers
  stack. Angled tubes (as in Bowyer's macro) would need overhang analysis.
- **Cone ends at 45°.** The cone end avoids a flat ceiling over the tube, so the top of a tube
  bridges nothing, and the taper also joins the tube wall to horizontal skin gradually. I expect
  (not measured) better strength than a flat end.
- **Keep-out of 2.5 mm.** Keeps tubes below skin and away from outer walls so they stay hidden. The
  allowed radius is `depth - keep_out - 0.5 * layer`.
- **Hex grid at 9 mm.** Even coverage; 1.6 mm minimum solid between tubes.
- **Parity voxelisation with jitter.** Cheap and robust enough for typical STLs; non-watertight
  columns are skipped and reported rather than guessed.
- **Memory budget.** A 6 M-cell cap with coarsening and refusal, so a 7th-gen Core i3 with 8 GB does
  not run out of memory. Not timed on such a machine.

## Skeletonise (0.2.0)

- **Why from the top, with straight prisms.** A triangle cut straight down needs no support, keeps
  the ribs a constant width, and is exactly what the 2.5-D "skeletonised plate" look needs. Pockets
  are blind when a floor is kept, so a 1.5 mm floor means the bottom layers stay a solid sheet
  (stiffer in bending and no gaps for the first layer).
- **Triangle lattice, rounded tips.** Triangular cells are the classic stiff truss pattern. Rounding
  the tips (offset of a smaller core triangle) removes sharp internal corners that print badly and
  concentrate stress. Neither effect is measured here.
- **Floor of 1.5 mm.** Chosen as about seven 0.2 mm layers; it is the bottom skin the slicer would
  print anyway at five or more bottom layers, so the floor line shows as solid in the G-code. Not a
  tested optimum.
- **Measured in 0.2.0 (real CuraEngine, 60 x 60 x 12 mm plate, 2 walls; the infill was in fact 10 %
  cubic, not the 15 % first written, see 0.3.0):** plain 4850.5 mm of filament, skeleton with floor
  6410.9 mm, through cut 5714.8 mm; 24 pockets, 13,797 mm³ removed (16,306 mm³ through). Nothing
  printed inside any pocket at z = 6 and 11.8 mm; at z = 0.8 the floor variant prints 85 extrusion
  segments inside the pocket outlines, the through variant none. A solid plate would take about
  17,960 mm (calculated from volume, not sliced).
- **Honest reading of that:** the skeleton plate is much lighter than solid but heavier than the
  plain plate at its (actually 10 %) infill, because the ribs are printed as solid walls. Whether it
  is *stronger per gram* than the plain plate is unmeasured.
- **Not done:** pockets on slopes or sides, partial pockets at the edge, pockets that avoid holes by
  shaping round them, and any strength test.

## Big triangles and wall-count ribs (0.3.0)

Matthew's own sketch (a square plate split by one thick diagonal beam into two big triangles with
small rounded tips and a slight floor fillet) was the starting point. Research behind the change:

- **Fewer, bigger pockets print faster.** Wall length per pocket grows with the square root of its
  area, so total wall length goes as the square root of the pocket count; the 0.2.0 small lattice
  multiplied inner-wall extrusion about 3.6 times on the test plate.
- **Pocket size is a trade-off.** Isogrid (aerospace triangle-grid) guidance: bigger pockets buckle
  more easily, smaller ones cost weight in extra ribs (US patent 11577815, *Isogrid patterns for
  structural aircraft panels*; NASA *Isogrid Design Handbook*, NTRS 19730011184). For a print the
  buckling part is the 1.5 mm floor.
- **Triangles are stretch-dominated.** In Ashby's work a lattice that carries load by stretching is
  about three times stiffer than one that bends (cited in an NSF-hosted FDM lattice paper,
  par.nsf.gov/servlets/purl/10381431). A study of PLA-printed wing ribs found truss topologies the
  most efficient in specific strength and stiffness (Rapid Prototyping Journal, doi
  10.1108/RPJ-02-2018-0044).
- **Walls beat infill per gram.** Many hobby tests agree; one forum tester using CNC Kitchen-style
  tensile tests reported 4 walls / 25 % about twice as strong as 2 walls / 50 % and faster
  (forum.v1e.com, "I sure hope my settings work"). Anecdotal, but it is why ribs are sized to be
  pure walls.
- **Rounded tips.** A stress concentration factor depends on shape, not size; about 3 beside a round
  hole and far more at a sharp corner (PolyU AAE virtual lab, stress concentration). So tip radius
  relative to pocket size is what matters; big triangles with modest tip radii keep long straight
  beams and still lose the sharp-corner peak.

**Measured in the real CuraEngine** (60 x 60 x 12 mm plate, Cura 5.13 resolved settings, Ender 3
profile, cubic infill, 0.4 mm lines, 4 top / 4 bottom layers):

| Variant | Filament (mm) | Time (min, engine estimate) | Infill between z 2 and 11 mm |
|---|---|---|---|
| 2 walls, 15 % | 5576 | 112 | 1972 |
| 5 walls, 20 % | 7245 | 139 | 2420 |
| Big triangles, 5 walls, 1.5 mm floor | 7276 | 161 | 108 (outer corners only) |
| Big triangles, 5 walls, through | 6014 | 133 | 108 |
| Small lattice (24 mm), 5 walls, floor | 8563 | 189 | 1456 |

**Back-of-envelope bending stiffness** across the middle of the plate (second moment of area; infill
counted as 10-20 % of solid; not FEA, not a test): 5 walls / 20 % about 3900-4400 mm4, big triangles
with floor about 3300 (roughly 75-85 %), through about 2000 (roughly 45-50 %). That supports
Matthew's "about 20 % weaker" guess *for bending at equal weight*; for in-plane racking the solid
diagonal should do better than infill, also untested.

**Reading of it:** on a thin plate the skeleton does not save plastic against 5 walls / 20 %: it
moves it from the infill into solid ribs, and walls print slower than infill. It saves material
against solid or high-infill parts, and the through version saves both weight and time. The floor is
the expensive part (1.5 mm of solid over most of the area).

## Bench: control vs skeleton modes (0.3.1)

Same base for every row (60 x 60 x 12 mm plate, Cura 5.13 resolved settings, cubic infill 15 %, 0.2
mm layers, 4 top / 4 bottom layers). Only the walls and the pockets differ; ribs follow the walls
exactly like the plug-in does (rib = 2 x walls x 0.4 mm, model walls raised to match), and each
skeleton row is compared with the plain control that has the same wall count. Weight and time are
straight from the real CuraEngine G-code (weight from the plastic actually laid down, PLA 1.24
g/cm3). Stiffness is a **proxy scored from the same G-code, not a measured strength**: *bend, flat*
= plate as a simply supported beam loaded flatwise (section sums); *racking* and *in-plane bend* =
2-D finite elements on the through-thickness density map (0.8 mm elements, E = fill). All three are
percent of the matching control. Script: `tests/bench.py`; raw numbers:
`docs/bench/bench_report.json`.

| Variant | Weight (g) | Time (min) | Bend, flat (%) | Racking (%) | In-plane bend (%) |
|---|---|---|---|---|---|
| Control: 4 walls, 15 % | 18.6 | 124 | 100 | 100 | 100 |
| Big triangles, 4-wall ribs, 1.5 mm floor | 18.7 | 140 | 68 | 72 | 68 |
| Big triangles, 4-wall ribs, through | 14.4 | 107 | 39 | 24 | 3 |
| Small lattice 24 mm, 4-wall ribs, floor | 22.2 | 167 | 103 | 100 | 100 |
| Control: 5 walls, 15 % | 19.6 | 132 | 100 | 100 | 100 |
| Big triangles, 5-wall ribs, floor | 21.7 | 160 | 77 | 79 | 73 |
| Control: 6 walls, 15 % | 20.6 | 139 | 100 | 100 | 100 |
| Big triangles, 6-wall ribs, floor | 23.6 | 176 | 85 | 84 | 76 |

Sensitivity (stiffness = fill squared, i.e. infill treated as bending-dominated foam, which is
kinder to the skeleton): bays 4-wall floor 71 / 77 / 39 %; through 40 / 55 / 9 %; lattice 104 / 113
/ 105 %.

**Reading of it.** On this plate nothing beats the plain control on all three of strength, speed and
weight. At the same weight (4-wall ribs with floor, 18.7 g against 18.6 g) the skeleton is about 70
% as stiff and 12 % slower, so it is worse here. Through-cut is 22 % lighter and 14 % faster but
loses most of the stiffness (the 3 % in-plane bend is partly local: the load nose sits over an open
pocket). The 24 mm lattice matches the control's stiffness but costs 19 % more plastic and 34 % more
time. Wider rib walls close the gap (6 walls: 85 / 84 / 76 % against the 6-wall control) but weigh
and take more.

Why: 15 % infill is already cheap, solid ribs are dense, and perimeters print slower than infill.
The proxy also treats infill as well bonded and stretch-dominated, which flatters the control, and
it cannot see buckling, layer-bond failure or the stress-concentration benefit of rounded tips. A
skeleton should pay off against high infill or thick solid parts and for in-plane shear on large
frames; this bench did not test those. Untested: any physical print or break test.

### No-infill lattices with thick ribs (0.3.2)

Same base (15 % control: 4 walls, 15 % infill; skeleton rows: **infill 0 %**, 1.5 mm floor, ribs = 2
x walls x 0.4 mm, model walls raised to match). Percent of the 4-wall / 15 % control (18.6 g, 124
min):

| Variant | Pockets | Weight | Time | Flat | Racking | In-plane bend |
|---|---|---|---|---|---|---|
| Lattice 24 mm, 5-wall ribs (4.0 mm) | 6 | 109 % | 123 % | 101 | 76 | 73 |
| Lattice 24 mm, 6-wall ribs | 6 | 121 % | 135 % | 108 | 80 | 78 |
| Lattice 24 mm, 8-wall ribs | 6 | 140 % | 156 % | 120 | 90 | 91 |
| Lattice 16 mm, 5-wall ribs | 21 | 140 % | 168 % | 117 | 100 | 96 |
| Lattice 24 mm, 5-wall ribs, cut through | 6 | 105 % | 118 % | 87 | 57 | 60 |

**Reading of it:** with infill off the ribs alone carry the plate, and per gram every row is still
below the control (flat 83-92 %, racking 54-71 %). More or thicker ribs buy stiffness only by adding
plastic and time faster than they add stiffness. Only the 16 mm lattice reaches the control's
racking stiffness, at 40 % more weight and 68 % more time. Proxy, not a print test.

### Cube bench: hollow shell with a central wall-only pillar instead of infill (0.3.3)

40 x 40 mm cubes at 20, 40 and 60 mm tall (`tests/bench_cube.py`), 4 walls, 4 top / bottom layers,
0.2 mm layers. Control = 15 % cubic infill; the others have **infill 0 %**, with or without one
central cylinder (an infill mesh printed as concentric walls only: 10 walls for 8 mm, 17 for 14 mm;
the G-code shows no infill extrusion inside it). Percent of the control at the same height. *Squash*
= vertical compression stiffness (layers as springs in series), *Side* = sideways load as a
cantilever from the base; both are proxies from the plastic laid down, not print tests.

| Height | Variant | Weight | Time | Squash | Side | Squash per g |
|---|---|---|---|---|---|---|
| 20 mm | Control 15 % (13.6 g, 92 min) | 100 | 100 | 100 | 100 | 100 |
| 20 mm | Shell, no infill | 64 | 69 | 55 | 75 | 85 |
| 20 mm | Shell + 8 mm wall pillar | 73 | 80 | 66 | 76 | 90 |
| 20 mm | Shell + 14 mm wall pillar | 90 | 98 | 88 | 77 | 98 |
| 40 mm | Control 15 % (24.8 g, 160 min) | 100 | 100 | 100 | 100 | 100 |
| 40 mm | Shell, no infill | 60 | 67 | 55 | 75 | 91 |
| 40 mm | Shell + 8 mm wall pillar | 70 | 79 | 66 | 75 | 94 |
| 40 mm | Shell + 14 mm wall pillar | 89 | 101 | 88 | 77 | 99 |
| 60 mm | Control 15 % (36.0 g, 227 min) | 100 | 100 | 100 | 100 | 100 |
| 60 mm | Shell, no infill | 58 | 66 | 55 | 75 | 94 |
| 60 mm | Shell + 8 mm wall pillar | 68 | 79 | 66 | 75 | 96 |
| 60 mm | Shell + 14 mm wall pillar | 89 | 103 | 88 | 77 | 99 |

**Reading of it:** the result barely changes with height. The empty shell is 58-64 % of the weight
and 66-69 % of the time but about 55 % as stiff under squash and 75 % to a side load, so per gram it
is about as good as the control. A pillar buys squash stiffness roughly in proportion to its plastic
(8 mm: 66 %, 14 mm: 88 %) and concentric walls print slowly: the 14 mm pillar is as slow as the
control and only about 11 % lighter. So the pillar is not a better use of plastic than infill in
these proxies; its value is where a part needs a stiff column in one place and nothing elsewhere.

**Big caveat the proxies cannot see:** with 0 % infill the four top layers bridge over empty space
(confirmed in the G-code: skin printed over the void), up to about 36.8 mm with no pillar and
roughly 11-19 mm from the pillar or wall with one. Whether that prints cleanly is untested; the
control has no such problem.

### Tiered cube: a column that lands on solid slabs (0.3.4)

One 40 mm cube (`tests/bench_tiers.py`), 4 walls, 0 % infill except where stated. The column is an
infill mesh joined to the top and bottom skins over **25 % of the footprint** (20 x 20 mm) instead
of a point; 3 tiers add two 1.2 mm solid slabs at one third and two thirds height so each tier is
its own chamber. Percent of the 15 % infill control; stiffness figures are proxies from the G-code
as before.

| Variant | Weight | Time | Squash | Side | Squash per g | Wall buckling margin |
|---|---|---|---|---|---|---|
| Control: 15 % infill (24.8 g, 160 min) | 100 | 100 | 100 | 100 | 100 | 1x |
| Empty shell | 60 | 67 | 55 | 75 | 91 | 1x |
| 8 mm round column (3 % footprint), 1 tier | 70 | 79 | 66 | 75 | 94 | 1x |
| 20 mm column (25 %), solid, 1 tier | 138 | 128 | 144 | 90 | 104 | 1x |
| 20 mm column (25 %), 4 mm walled ring, 1 tier | 109 | 123 | 111 | 89 | 102 | 1x |
| Same ring, 3 tiers (2 solid slabs) | 123 | 134 | 116 | 92 | 94 | 9x |
| 20 mm solid column, 3 tiers | 150 | 138 | 150 | 94 | 100 | 9x |

*Wall buckling margin* is geometry only: the unsupported wall height between slabs falls from 40 mm
to 13 mm, and the Euler buckling load goes as 1 / height squared. It is not measured and the G-code
proxies cannot see it.

**Reading of it:** a 25 % footprint column is heavy. Solid it weighs 139 % of the control; as a 4 mm
walled ring 109 % and 123 % of the time, for about 111 % squash stiffness and 89 % side stiffness,
so per gram it is level with infill (102 % squash, 81 % side). Three tiers cost about 12 % more
weight and 9 % more time than one tier (slabs) and add little to the proxies, but they cut the
bridging distance from the wall to the column face to about 8 mm (roughly 12 mm to the corner) and,
if the buckling estimate holds, make the thin walls far harder to buckle. That, not the proxy
stiffness, is the case for tiers; it is untested. A 3 % round column behaves like the earlier
pillar: lighter, but only 66 % squash.

### Thick gyroid: a few big cells with thick walls instead of single-line infill (0.3.5)

One 60 mm cube (`tests/bench_gyroid.py`), 4 walls, 4 top / bottom layers, 0.2 mm layers. The thick
gyroid is a gyroid **sheet** (|f| < c) generated as a mesh with marching cubes, added as an infill
mesh and printed solid while the model's own infill is off. A 20 mm period gives 3 cells up the 60
mm cube (the same ratio as 3 cells in a 100 mm block); c is solved so the sheet fills 15 % of the
volume, which makes the walls about 1.0 mm (20 mm cells: ~5 layers, ~2.5 lines) or 1.5 mm (30 mm
cells: ~7 layers, ~3.6 lines) thick. All rows weigh within 2 % of each other. Percent of the cubic
control:

| Variant | Weight | Time | Squash | Side | Layer bond per g | Skin bridge |
|---|---|---|---|---|---|---|
| Control: Cura cubic 15 % (69.9 g, 406 min) | 100 | 100 | 100 | 100 | 100 | 0.2 mm |
| Cura gyroid 15 % (single line) | 101 | 111 | 101 | 102 | 108 | 0.2 mm |
| Thick gyroid, 20 mm cells, ~1.0 mm walls, wall speed | 101 | 146 | 100 | 97 | 105 | 9.3 mm |
| Same, at infill speed | 101 | 123 | 100 | 97 | 105 | 9.3 mm |
| Same, concentric walls only, infill speed | 100 | 117 | 100 | 97 | 104 | 9.3 mm |
| Thick gyroid, 30 mm cells, ~1.5 mm walls, wall speed | 102 | 138 | 101 | 101 | 129 | 13.6 mm |
| Same, at infill speed | 102 | 114 | 101 | 101 | 129 | 13.6 mm |

*Layer bond* = area where a layer's lines sit on lines of the layer below, inside the walls, per
gram (from the G-code, lines drawn 0.4 mm wide). *Skin bridge* = widest empty gap in the last layer
under the top skin. *Squash* and *side* are the proxies from the cube bench.

**Reading of it:**
- The squash and side proxies cannot tell these apart (all within 3 %), as expected: at equal
  density a gyroid's continuum stiffness does not depend on cell size. Any real difference comes
  from how it prints.
- Thicker walls do sit better on the layer below: the 30 mm / 1.5 mm version has 29 % more
  layer-to-layer contact per gram than cubic and 19 % more than Cura's single-line gyroid. The 20 mm
  / 1.0 mm version is level with Cura's gyroid (about 2.5 lines is not enough to matter here).
- Time: the sheet printed at wall speed is 39-47 % slower; at infill speed 15-23 % slower than
  cubic, or 3-11 % slower than Cura's gyroid. Concentric walls only (no zig-zag inside the band) is
  the quickest 20 mm version.
- Cost: Cura puts a dense layer under the top skin of normal infill (0.2 mm gap left); with the
  infill off the thick gyroid has none, so the skin bridges 9 to 14 mm. With only 2-3 cells across,
  edge cells are cut open, and lattice tests usually need more cells for bulk behaviour.
- Literature: in a Box-Behnken study of FFF gyroid, diamond and octet lattices, cell size had the
  strongest influence on maximum force, ahead of wall thickness and layer thickness (PMC12157007);
  ABS FDM gyroids followed the Gibson-Ashby model (doi 10.1007/s00170-020-05239-4). Neither tests
  big-cell thick-wall infill against single-line infill at equal mass, so the question stays open
  until printed.

### Infill shoot-out and the hollow sphere (0.3.6)

One 40 mm cube (`tests/bench_infills.py`), 4 walls, 4 top / bottom layers, 0.2 mm layers, 15 %
unless stated. "Lines doubled / tripled" uses Cura's Infill Line Multiplier with the line spacing
widened by the same factor, so the weight stays the same and each infill line becomes 2 or 3 lines
side by side (the "reinforced line" idea). "Infill Layer Thickness 0.4 mm" prints the infill every
second layer at double height (Cura's version of PrusaSlicer's "combine infill every 2 layers"). The
voids are cut from the cube with their own 4 walls: a 26 mm sphere, the same with a 6 mm solid tower
up the middle, and a teardrop (sphere with a 45 degree cone roof, cut flat at 36 mm). Percent of the
control; stiffness figures are per gram, proxies from the G-code, not print tests.

| Variant | Weight | Time | Squash per g | Side per g | Layer bond per g | Void roof unsupported |
|---|---|---|---|---|---|---|
| Control: cubic 15 % (24.8 g, 160 min) | 100 | 100 | 100 | 100 | 100 | - |
| Gyroid 15 % | 101 | 107 | 100 | 101 | 108 | - |
| Cubic subdivision (adaptive) 15 % | 93 | 93 | 99 | 103 | 104 | - |
| Octet 15 % | 100 | 100 | 100 | 99 | 99 | - |
| Quarter cubic 15 % | 100 | 101 | 100 | 99 | 99 | - |
| Lightning 15 % | 65 | 78 | 91 | 116 | 56 | - |
| Cubic, every line doubled (Infill Line Multiplier 2, spacing x2) | 97 | 105 | 99 | 102 | 113 | - |
| Cubic, every line tripled (multiplier 3, spacing x3) | 97 | 101 | 99 | 101 | 115 | - |
| Gyroid, lines doubled | 100 | 104 | 100 | 101 | 118 | - |
| Cubic, Infill Layer Thickness 0.4 mm | 100 | 85 | 100 | 100 | n/a | - |
| Cubic, lines doubled + 0.4 mm infill layers | 97 | 88 | 100 | 102 | n/a | - |
| 26 mm hollow sphere inside, cubic round it | 106 | 116 | 101 | 97 | 117 | 18.4 mm |
| Same + 6 mm tower inside | 109 | 120 | 101 | 94 | 123 | 6.2 mm |
| Teardrop void (45 degree roof), no tower | 107 | 116 | 101 | 96 | 118 | 4.8 mm |

*Void roof unsupported* = widest part of the void's roof flatter than 45 degrees with nothing under
it (geometry). *Layer bond* is not comparable for 0.4 mm infill layers (one bead fills two layers),
so it is left out there.

**Reading of it:**
- **Hollow sphere:** 6 % heavier and 16 % slower than the control for the same stiffness per gram.
  The sphere's own walls cost more than the infill they replace. Its roof is flatter than 45 degrees
  over 18 mm, which will droop inside where nobody sees it; a 6 mm tower cuts that to a 6 mm ring
  but costs another 4 % time. A teardrop roof needs no tower (4.8 mm flat cap). So the sphere is no
  gain here; the teardrop is the better shape if a void is wanted.
- **Fastest real win: Infill Layer Thickness 0.4 mm.** Same weight, same proxies, 15 % faster.
  Combined with doubled lines: 3 % lighter, 12 % faster.
- **Doubled / tripled lines:** same weight, 13-18 % more layer contact per gram (thicker lines sit
  better on the line below), stiffness proxies level, time +1-5 %.
- **Patterns:** octet and quarter cubic behave like cubic; gyroid is 7 % slower with 8 % more layer
  contact; cubic subdivision saves 7 % plastic and time with about the same stiffness per gram (it
  thins the infill far from the walls); lightning is 35 % lighter and 22 % faster but far weaker (it
  only holds up the top skin).

**From the literature:** PrusaSlicer's guide says part strength comes mostly from the number of
perimeters rather than infill, though infill helps compression; OrcaSlicer's documentation says 2 or
3 infill lines can improve strength and print speed without using more material; a 2023 Polymers
paper tested Cura's infill line multiplier together with density and pattern (doi
10.3390/polym15122585). Links: https://help.prusa3d.com/en/article/infill_42 ,
https://www.orcaslicer.com/wiki/print_settings/strength/strength_settings_infill.html ,
https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10302498/ .

### Rebar: solid bars floating on the infill (0.4.0)

One 60 mm cube (`tests/bench_rebar.py`), 4 walls, cubic 15 %. Bars are 3 mm wide and 2 mm tall (wide
side flat), printed solid with their lines along the bar, in three bar layers at 10, 30 and 50 mm
(X, Y, X). "Recessed" bars are cutting meshes that run into the walls to 0.8 mm from the outside, so
the inner walls wrap round each bar end; "plain" bars are infill meshes that only replace infill and
stop at the inner wall. *Bend X / Y* = the cube as a beam lying along X or Y, loaded from above,
which is where rebar should help. Percent of the control; proxies from the G-code, not print tests.

| Variant | Weight | Time | Bend X per g | Bend Y per g | Squash per g | Side per g | Layer bond per g |
|---|---|---|---|---|---|---|---|
| Control: cubic 15 % (69.9 g, 406 min) | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| 3 bars per bar layer, recessed into the walls | 116 | 136 | 99 | 100 | 95 | 92 | 122 |
| 2 bars per bar layer, recessed | 111 | 124 | 100 | 99 | 97 | 94 | 115 |
| 3 bars, infill cut to 13 % | 110 | 132 | 99 | 100 | 93 | 93 | 120 |
| 3 bars as plain solid infill (no recess, no wrap) | 105 | 110 | 98 | 99 | 99 | 97 | 107 |
| Fast strong infill (lines doubled, 0.4 mm infill layers) | 97 | 88 | 102 | 102 | 100 | 102 | 122 |
| 3 recessed bars + fast strong infill | 114 | 126 | 101 | 102 | 94 | 93 | 145 |
| 3 plain bars + fast strong infill | 96 | 88 | 103 | 102 | 100 | 102 | 121 |

**Reading of it:** recessed bars cost far more than their own plastic, because Cura wraps every bar
in walls and puts 4 skin layers above and below it: 3 bars per layer add 17 % weight and 36 % time.
Bending stiffness rises 15 %, about the same as the extra weight, so per gram it is level with the
control and squash/side per gram drop. Plain bars cost only 5 % weight and 10 % time but add almost
nothing. They do raise layer contact (solid bars sit fully on each other), and where they really
might help - holding sparse infill together across a crack, or a weak infill joint - is something
these proxies cannot see. Not built into the plug-in; the bench stays in `tests/bench_rebar.py` for
a print test.

### Anchored tubes: from skin to skin, with flared feet (0.5.0)

> **Corrected in 0.5.2:** the "per gram" and "weakest layer" verdicts here only count plastic per
> layer and favour infill. See *The league table* below.

Matthew's correction (2026-12-22, from his own Cura screenshots): the 0.4.0 planner kept every tube
2.5 mm from *every* surface, so each tube started and ended in the sparse infill. Thin infill joins
carry almost nothing, so a tube that touches only infill adds no load path. A tube has to land on
the top and bottom skins, and its ends should flare like a stalagmite (wide at the base, tapering
into the shaft) and a stalactite at the top.

What 0.5.0 does: keep-out is measured sideways only (2-D distance in each layer). The void runs from
one skin thickness above the bottom surface to one skin thickness below the top surface, checked
under 9 points of the tube's footprint, so curved and sloped skins are not cut. A solid ring (an
infill mesh at 100 %) round each end spreads 2 mm beyond the tube wall at the skin and tapers at 45
degrees into it, so it prints without support.

Bench (`tests/bench_anchor.py`, real CuraEngine, 2 walls, 4 top/bottom layers, 10 % cubic; proxies
from the G-code, not prints). *Weakest core layer* = the smallest plastic area of any layer inside
the walls, between the skins: under compression the part fails at its weakest layer. *Columns* =
plan area (0.8 mm cells) with plastic in every layer from skin to skin.

| 40 x 40 x 30 box | Tubes | Weight g | Time min | Squash per g | Weakest core layer | Weakest per g | Columns mm2 |
|---|---|---|---|---|---|---|---|
| Plain 10 % | 0 | 13.0 | 88 | 100 | 146 mm2 (100) | 100 | 0 |
| Floating (0.4.0) | 16 | 16.8 | 152 | 106 | 100 | **78** | 0 |
| Anchored | 16 | 17.4 | 160 | 108 | 161 | 121 | 10 |
| Anchored + 2 mm feet | 16 | 19.2 | 172 | 104 | 184 | 125 | 150 |
| Anchored + 1 mm feet | 16 | 18.0 | 165 | 107 | 161 | 117 | 39 |
| Plain 20 % (weight-matched) | 0 | 18.3 | 112 | 110 | 201 | **143** | 0 |
| Plain 30 % | 0 | 23.5 | 133 | 114 | 302 | 168 | 0 |

| 60 x 60 x 12 plate | Tubes | Weight g | Time min | Squash per g | Weakest core layer | Weakest per g |
|---|---|---|---|---|---|---|
| Plain 10 % | 0 | 14.5 | 102 | 100 | 337 mm2 (100) | 100 |
| Floating (0.4.0) | none fit | | | | | |
| Anchored | 36 | 17.9 | 162 | 120 | 159 | 128 |
| Anchored + 2 mm feet | 36 | 22.0 | 188 | 118 | 184 | 121 |
| Plain 20 % (weight-matched) | 0 | 18.8 | 120 | 124 | 201 | **155** |

**Reading of it:** anchoring fixes the fault Matthew saw. Floating tubes leave the weakest layer
exactly where it was (the layers between the cone tips and the skins hold only infill), so per gram
they are 22 % worse than doing nothing. Anchored tubes lift the weakest layer by 61 %, and the feet
take it to 84 % and make the tubes the only variant with real skin-to-skin columns. **But more
infill is still the better buy:** at about the same weight, 20 % infill beats anchored tubes with
feet on every proxy here and saves 35 % of the time, because the tube walls print at wall speed.
Where tubes may still earn their place, the proxies cannot see it: a continuous wall shell resists
buckling and crack growth better than infill joints, and the feet stiffen the skin locally. A print
test is needed. The plug-in keeps anchoring as the default, because floating tubes are never worth
having.

The same fault was in the hollow sphere bench (0.3.6): its 6 mm tower stopped at the sphere's wall,
which itself sits in the infill. Re-run with the tower carried on to both skins with 45 degree feet
(`sphere_void_tower_anchored`): +2.7 % weight, +3 % time against the old tower; the weakest core
layer goes from 100 % to 113 % of the control, and per gram from 92 % to 100 % (break-even). Squash
per gram 101 %. Still not worth building. The other benches were checked for the same problem and
were not affected: the skeleton ribs and pocket floors, the cube pillar and the tier column all run
full height into the skins, the thick gyroid sheet runs through the whole cube, and the rebar bars
were meant to lie on the infill and be held by the walls (recessed variant).

### Re-run of everything that dangled in the infill (0.5.1)

> **Corrected in 0.5.2:** the "per gram" and "weakest layer" verdicts here only count plastic per
> layer and favour infill. See *The league table* below.

Matthew asked for every sim with untethered geometry to be re-run. Checked bench by bench: only the
first tube engine run (cones at 45° and 60°, support at 30°, infill-mesh tubes) and the hollow
sphere / teardrop shells were left touching only infill. Rebar runs wall to wall; pillar, tiers and
thick gyroid reach the skins; skeleton ribs belong to the plate.

- Tubes, re-run anchored with feet: voids +84 % weakest core layer (+25 % per gram) whatever the
  cone angle; as an infill mesh +66 % (+19 % per gram); floating they were +0 % (78 and 83 % per
  gram). Nothing printed inside the tubes at mid-height or inside the feet; no support inside them
  even at 30°.
- Sphere with its tower to both skins and four 4 x 3 mm arms from the equator to the walls: 113 %
  weight, 126 % time, weakest core layer 113 %, per gram 100 %; the arms change no proxy. Teardrop
  with a tower to both skins: the same, break-even. Data in `docs/bench/bench_tubes_rerun.json` and
  `docs/bench/bench_infills.json`.

So tethering removes the per-gram loss in every case, but nothing here beats simply adding infill.
The proxies cannot see buckling, cracking or a sideways shove on a shell, which is where tethers
matter, so those stay open for a print test.

### The league table: one box, one control, a real stress solve (0.5.2)

Matthew (2026-12-22): "These numbers are not what I would expect", and the comparisons had no clear
control. Both points were right.

**What was wrong.** `squash` and `weakest core layer` add up the plastic in each layer. For a
straight part that is just the weight again, and a cubic infill line, which leans and only half
overlaps the line below, scored the same as an upright wall. Dividing by the *whole* part's weight
also rewarded anything that put plastic inside. So "more infill wins" was built into the score.

**What replaces it.** `tests/fea/voxfe.c` (C, about 300 lines) turns every bead of the real
CuraEngine G-code into blocks and solves the stresses. Four loads: squashed from the top, squashed
from the side, racked (top pushed sideways, held level), and a 12 mm square pressed into the middle
of the top skin with the bottom held. "Strength" is the load when the most stressed 2 % of the
plastic reaches yield. PLA figures are assumed (3000 MPa, 50 MPa yield), so only ratios are quoted.

**Checks.** A solid block matches the hand calculation to 0.1 %. A clamped strip's buckling load is
9 % above Euler at two beads thick, 24 % above at one bead. Seven key rows were solved again with
0.2 mm blocks: no ratio moved by more than 5 points. Buckling of the control box comes at roughly 3
to 4 times its yield load (the solve was still settling; other rows were not run), so buckling does
not decide this squat box; it could in tall or very sparse parts.

![Eight of the insides as sliced: one layer from above, and a cut through the
middle](../docs/images/league-slices.jpg)

**Control:** 40 x 40 x 30 mm, 2 walls, 4 top/bottom layers, 0.2 mm layers, 15 % cubic = 100. 20 %
cubic is always listed. "Same weight" compares with plain cubic infill of that weight (straight line
between real 10, 15, 20, 25, 30 and 40 % slices); 100 = no better than turning the infill up.
All-round = geometric mean of top, side and rack. Sorted by that.

| Inside | Weight | Time | Top | Side | Rack | Spot | Top, same weight | Side, same weight | Rack, same weight | All-round, same weight |
|---|---|---|---|---|---|---|---|---|---|---|
| **CONTROL: cubic 15 %** | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| **Cubic 20 %** | 117 | 112 | 117 | 112 | 122 | 131 | 100 | 100 | 100 | 100 |
| Triangles 10 % + 4 outer walls | 108 | 116 | 182 | 113 | 98 | 94 | 168 | 107 | 89 | 117 |
| Triangles 15 % + 4 outer walls | 123 | 126 | 212 | 122 | 116 | - | 170 | 104 | 89 | 117 |
| Triangles 15 % + 3 outer walls | 111 | 113 | 188 | 109 | 103 | 138 | 168 | 101 | 90 | 115 |
| Triangles 10 % + 3 outer walls | 96 | 102 | 157 | 100 | 82 | - | 164 | 104 | 87 | 114 |
| Triangles 10 % + 4 walls + 1 slab | 116 | 121 | 185 | 129 | 98 | 97 | 159 | 116 | 81 | 114 |
| Triangles 20 % | 116 | 113 | 196 | 109 | 104 | - | 168 | 98 | 86 | 112 |
| Triangles (upright walls) | 99 | 102 | 161 | 96 | 86 | 132 | 162 | 96 | 87 | 111 |
| 4 outer walls, 10 % infill | 108 | 114 | 138 | 112 | 109 | - | 128 | 106 | 99 | 110 |
| Tri-hexagon (upright walls) | 100 | 97 | 164 | 96 | 86 | - | 164 | 96 | 86 | 110 |
| 4 outer walls | 123 | 125 | 152 | 122 | 131 | 111 | 122 | 105 | 100 | 109 |
| Triangles, doubled lines | 100 | 102 | 168 | 86 | 88 | - | 168 | 86 | 88 | 108 |
| Upright ribs 3 x 3, 10 % infill | 133 | 157 | 177 | 138 | 125 | 166 | 130 | 112 | 87 | 108 |
| 3 outer walls, 10 % infill | 96 | 101 | 112 | 100 | 94 | - | 117 | 103 | 99 | 106 |
| Upright ribs 2 x 2, 10 % infill | 116 | 132 | 145 | 121 | 108 | - | 125 | 108 | 89 | 106 |
| 3 outer walls | 112 | 112 | 127 | 111 | 115 | - | 113 | 102 | 100 | 105 |
| Quarter cubic | 100 | 102 | 101 | 99 | 108 | - | 101 | 99 | 108 | 103 |
| Grid (upright walls) | 100 | 100 | 163 | 71 | 92 | 133 | 163 | 71 | 92 | 102 |
| 20 mm ring column, 4 walls | 118 | 128 | 138 | 100 | 121 | 190 | 116 | 89 | 97 | 100 |
| Cubic 10 % | 83 | 88 | 83 | 88 | 78 | 76 | 100 | 100 | 100 | 100 |
| Cubic 25 % | 133 | 122 | 136 | 124 | 144 | 161 | 100 | 100 | 100 | 100 |
| Cubic 30 % | 150 | 133 | 155 | 137 | 166 | 193 | 100 | 100 | 100 | 100 |
| Cubic 40 % | 183 | 156 | 197 | 166 | 211 | 255 | 100 | 100 | 100 | 100 |
| Octet | 100 | 101 | 99 | 95 | 106 | - | 98 | 95 | 106 | 100 |
| 3 tiers (two 0.8 mm slabs) | 116 | 110 | 108 | 136 | 105 | 118 | 92 | 121 | 87 | 99 |
| Honeycomb 6 mm side, 5 % infill | 119 | 146 | 173 | 89 | 107 | - | 144 | 78 | 86 | 99 |
| Cubic, doubled lines | 97 | 107 | 92 | 99 | 94 | - | 95 | 102 | 98 | 98 |
| Honeycomb 8 mm side, 10 % infill | 125 | 149 | 168 | 98 | 116 | 189 | 132 | 83 | 87 | 98 |
| Gyroid | 101 | 110 | 108 | 98 | 84 | 108 | 107 | 98 | 83 | 95 |
| Rebar bars, wall to wall | 116 | 125 | 104 | 123 | 105 | - | 90 | 110 | 87 | 95 |
| Hollow sphere, tethered | 114 | 131 | 119 | 103 | 104 | - | 104 | 93 | 88 | 95 |
| 0.2 mm void, 2 walls, feet | 113 | 134 | 113 | 101 | 104 | - | 100 | 93 | 89 | 94 |
| 0.2 mm void, 4 walls, no feet | 128 | 159 | 159 | 104 | 108 | 175 | 122 | 86 | 79 | 94 |
| Triangles 10 % + 0.2 void rods, 4 walls | 112 | 148 | 190 | 86 | 70 | - | 168 | 79 | 60 | 93 |
| 3 mm tubes, floating (0.4.0) | 122 | 165 | 127 | 105 | 108 | 160 | 103 | 90 | 84 | 92 |
| 0.2 mm void, 3 walls, feet | 122 | 150 | 132 | 102 | 107 | - | 107 | 87 | 82 | 92 |
| 3 mm tubes, 2 walls, feet (0.5.1) | 136 | 186 | 153 | 109 | 113 | 192 | 110 | 86 | 76 | 90 |
| 0.2 mm void, 4 walls, feet | 135 | 170 | 157 | 103 | 109 | 188 | 114 | 82 | 75 | 89 |
| Thick gyroid, 20 mm cells | 94 | 120 | 90 | 86 | 70 | - | 96 | 90 | 76 | 87 |
| 0.2 mm void, 4 walls, feet, 10 % infill | 120 | 156 | 144 | 91 | 86 | - | 119 | 79 | 68 | 86 |
| 0.2 mm void, 6 walls, feet | 169 | 220 | 229 | 113 | 116 | 282 | 128 | 74 | 60 | 83 |
| 0.2 mm void, 4 walls, long 8 mm taper | 156 | 202 | 150 | 107 | 113 | 240 | 93 | 76 | 65 | 77 |

**Reading of it**

- **Direction decides.** Anything upright (tubes, rods, ribs, honeycomb, triangles, grid) is strong
  from the top and pays for it from the side or in racking. No inside wins everywhere.
- **Triangles instead of cubic** is the cheapest gain: +61 % from the top at the same weight and
  time, -4 % from the side, -14 % in racking. With 3 or 4 outer walls it is the best all-rounder
  here.
- **Tubes and rods:** 3 mm anchored tubes hold 10 % more than same-weight infill from the top. A 0.2
  mm void with more walls goes from level (2 walls) to +28 % (6 walls), so wall count did matter.
  All of them lose from the side and in racking, and cost 35 to 120 % more time.
- **Stalactite / stalagmite feet:** on rods that already reach the skins, the 2 mm feet add 5 %
  weight and no strength per gram, even under a spot load. An 8 mm long taper is worse: +21 %
  weight, and the shaft yields sooner because the stiff ends push more of the load into it. What
  matters is reaching the skins.
- **Floating tubes** are not worthless as claimed before, only poor: level with same-weight infill
  from the top, worse everywhere else.
- **Horizontal slabs and bars** do for side loads what tubes do for top loads: slabs +21 %, rebar
  +10 % at the same weight.

**A literal 0.2 mm hole does nothing in Cura 5.13.** With default settings a cutting mesh of 0.2 or
0.3 mm tubes vanishes (Cura drops outlines shorter than its *Minimum Polygon Circumference*, 1 mm).
From 0.34 to 0.5 mm it adds skin but no walls. Walls appear at 0.6 mm (next size tried). The rods
here are made the other way round, as an infill mesh with 2 to 6 walls round a 0.2 mm core.

**Against published tests.** Bowyer's [0.5 mm "phantom fibres"](https://reprapltd.com/?p=2481) made
a beam 54 % stiffer for 0.46 g on 6.06 g, but they ran *along* the beam near its most stressed
faces, not upright. That fits "direction decides" and is the strongest argument for stress-aimed
fibres. Plate lattices reach the theoretical stiffness limit and beam lattices do not ([Nature
Communications 2020](https://www.nature.com/articles/s41467-020-15434-2)), which favours walls over
strands. Honeycomb had the best strength per mass of 12 patterns at 50 % infill in [one PLA
study](https://ir.uitm.edu.my/89516/1/89516.pdf). **One study disagrees:**
[Kamer](https://www.degruyterbrill.com/document/doi/10.1515/mt-2024-0037/pdf?lang=de) found octet
best on all three axes against grid, cubic, quarter cubic and gyroid; here octet is level with cubic
and grid is far better from the top. The solver assumes perfectly fused beads and stops at first
yield, so weak line crossings and crushing after yield are not in it. That is the first thing to
print.

**Not covered:** no prints, layer-splitting, creep or impact. The big-triangle skeleton is not in
the table because it needs a plate.

### Filleted inside corners (0.5.3)

**Idea (Matthew's).** Fillet the inside corners of boxy shapes, with extra material where three
square corners meet.

**In an open box, fillet the upright corners.** A 40 x 40 x 30 mm open-topped box, solid 1.6 mm
walls and floor, sharp inside corners = 100. "Same weight" compares with simply making the walls and
floor thicker.

| Open box | Weight | Filled: strength | Filled: same weight | One wall pushed: strength | One wall pushed: same weight |
|---|---|---|---|---|---|
| **CONTROL: 1.6 mm, sharp corners** | 100 | 100 | 100 | 100 | 100 |
| 2.0 mm walls and floor | 123 | 159 | 100 | 154 | 100 |
| Upright corners, 3 mm fillet | 102 | 123 | **116** | 112 | 106 |
| Upright corners, 5 mm fillet | 106 | **148** | **127** | 128 | **111** |
| Every inside edge, 5 mm fillet | 114 | 156 | 115 | 132 | 100 |
| Wall-to-floor edges, 5 mm fillet | 108 | 111 | 92 | 103 | 87 |
| 3-way corner gussets, 14 mm legs | 119 | 118 | 78 | 108 | 74 |

The 5 mm upright fillets also make the filled box twice as stiff for 6 % more plastic. They shorten
the span each wall has to bridge and stiffen its ends. Extra material at the 3-way corners does
little, because the floor already holds the walls there.

**In a closed, infilled box they hardly pay.** Same control as the league table, fillets added solid
behind the walls. "Twist" turns the top; "corner" presses an 8 mm square down on one top corner.

| Filled box, 15 % cubic, compared with cubic infill of the same weight | Weight | Time | Top | Side | Rack | Twist | Corner |
|---|---|---|---|---|---|---|---|
| Upright fillets, 5 mm | 109 | 137 | 107 | 98 | 95 | 103 | 112 |
| Every edge, 5 mm | 120 | 152 | 96 | 101 | 83 | 96 | 112 |
| Corner gussets, 8 mm legs | 105 | 112 | 95 | 96 | 94 | 97 | 99 |
| Corner blobs, 10 mm | 128 | 140 | 74 | 81 | 75 | 86 | **123** |
| **3 outer walls instead** | 112 | 112 | **113** | 102 | 100 | **119** | 111 |

A third outer wall does the same job better and prints much faster. Big corner blobs only pay if the
part gets knocked on its corners.

**Limits.** The open box is solid geometry, not a slice. The calculation assumes perfectly fused
layers, but a real wall meets its floor at a layer join, often the first place to crack. A
wall-to-floor fillet widens that join, so it may well be worth more in print than it scores here.

Not built into the plug-in. `tests/fea/bench_tray.py` (open box) and the `fil_`, `gus`, `shell` rows
of `bench_league.py` (filled box).

### Force face instead of the arrow (0.5.0)

Matthew (2026-12-22): the rotate-the-arrow marker was hard to aim. The force is now picked like the
push area in his Cura Stress View: click the face where the force pushes; a red swirl (same colours
and swirl formula as Stress View) lies on it, never sliced. The push direction is into the face; its
X/Y part sets the triangle angle. A top or bottom face pushes straight down or up and gives no X/Y
direction, so the triangles keep their usual layout and the message says so. The arrow mesh stays in
`core` for other uses.

### Staggered thick infill (bench committed in 0.5.0)

`tests/bench_stagger.py` post-processes Cura G-code so that wide (0.8 mm) infill sits between two
wall layers (half-layer Z offset), with an optional fade to no offset at the top and bottom. Results
and the patent discussion (ADDMAN's brick-layer family) are in the Atlas's Burden paper; in short,
staggered wide infill raised the weakest layer plane by about 60 % in the proxy, and a 4-layer fade
kept that gain. Not built into the plug-in (patent caveats, not legal advice).

## Things that did not work or are open

- Cura's own slice from inside the app could not be exercised in the sandbox (engine killed by
  memory limit); the command-line engine run stands in.
- Support does not trigger inside 3 mm tubes, so the original "let support figure it out" idea
  reduces to making the cone self-supporting.
- Small holes can cause retraction/travel overhead; unmeasured.
- No physical print, no strength test.

## Prior art to avoid duplicating

My other Cura projects: *cura-hybrid-supports* (hollow support towers) and *shark-support* share the
"hollow tube printed by wall logic" idea; findings on small-hole behaviour apply to both.
