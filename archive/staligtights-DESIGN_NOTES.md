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
