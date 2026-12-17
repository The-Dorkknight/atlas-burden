# Atlas's Burden: experimental infill geometries

**Who holds up the world inside your 3D print? Twelve ideas for stronger, faster insides, sliced in
the real CuraEngine and scored from the G-code.**

Matthew Armstrong · 2026-12-17 · version 0.1.2-wip · research paper and defensive publication

> **WORK IN PROGRESS: NOTHING IN THIS PAPER HAS BEEN PRINTED OR BROKEN YET.** Weight and print time
> come from real slicer output. Every strength figure is a *proxy* worked out from where the slicer
> puts plastic, not a measurement. Treat the rankings as a shortlist for print tests, not as
> results.

PDF: [The whole paper as one PDF](paper.pdf) (it carries this repo inside it) ·
Video pages: [Promo pictures to narrate over](docs/Atlas-promo-screen.pdf) ([tall
version](docs/Atlas-promo-shorts.pdf),
[narration](docs/promo/NARRATION.md)) · Web page: <https://the-dorkknight.github.io/atlas-burden/>

Source-available · Non-commercial. Licensed under the [PolyForm Noncommercial License
1.0.0](LICENSE.md). No warranty, no liability: you print, load and trust parts at your own risk. Not
engineering advice.

<p align="center"><img src="docs/images/atlas-cover.jpg" width="100%"><br><sub>Atlas's Burden: a
cut-away cube showing the kinds of insides this paper tests. Artwork by Matthew Armstrong.</sub></p>

## Contents

1. [The short version](#1-the-short-version)
2. [Why bother: infill is mostly single lines](#2-why-bother-infill-is-mostly-single-lines)
3. [The bench: how everything was measured](#3-the-bench-how-everything-was-measured)
4. [The twelve labours](#4-the-twelve-labours)
   - [4.1 Hidden tubes (phantom fibres)](#41-hidden-tubes-phantom-fibres)
   - [4.2 Skeleton triangles on a plate](#42-skeleton-triangles-on-a-plate)
   - [4.3 Ribs sized in walls, not millimetres](#43-ribs-sized-in-walls-not-millimetres)
   - [4.4 Lattices with no infill at all](#44-lattices-with-no-infill-at-all)
   - [4.5 An empty shell with a pillar](#45-an-empty-shell-with-a-pillar)
   - [4.6 Tiers: a column that lands on slabs](#46-tiers-a-column-that-lands-on-slabs)
   - [4.7 Thick gyroid](#47-thick-gyroid)
   - [4.8 Reinforced lines: doubled and tripled
     infill](#48-reinforced-lines-doubled-and-tripled-infill)
   - [4.9 Thicker infill layers](#49-thicker-infill-layers)
   - [4.10 The rest of Cura's patterns](#410-the-rest-of-curas-patterns)
   - [4.11 A hollow sphere with a tower](#411-a-hollow-sphere-with-a-tower)
   - [4.12 Rebar](#412-rebar)
   - [4.13 Bonus: telling triangles where the force
     goes](#413-bonus-telling-triangles-where-the-force-goes)
   - [4.14 Final test: staggered thick infill](#414-final-test-staggered-thick-infill)
5. [The big picture](#5-the-big-picture)
6. [What to print first](#6-what-to-print-first)
7. [What this paper cannot tell you](#7-what-this-paper-cannot-tell-you)
8. [Defensive publication](#8-defensive-publication)
9. [Sources](#9-sources)
10. [Appendix A: rerun the benches](#appendix-a-rerun-the-benches)
11. [Appendix B: files in this repo](#appendix-b-files-in-this-repo)

---

## 1. The short version

Atlas carried the sky on his shoulders. Inside a 3D print the job goes to a few walls and a lot of
thin, lonely infill lines. Over ten builds of a Cura plug-in called [Cura
Staligtights](https://github.com/The-Dorkknight/cura-staligtights) I tried to give Atlas better
help: hidden tubes, skeleton triangles, pillars, tiers, thick gyroid, doubled lines, hollow spheres
and rebar. Every idea was sliced in the real CuraEngine (from UltiMaker Cura 5.13) on the same base
settings as a plain control, then scored from the G-code.

What came out:

- **Most clever geometry costs more than it gives back, per gram.** The skeleton plate, hollow
  sphere, pillars, tiers and rebar all add walls, and walls print slower than infill. In the proxies
  they are level with plain infill or worse per gram, and 10 to 70 % slower.
- **The one clear win is a setting, not a shape.** Printing the infill every second layer at double
  height (Cura's *Infill Layer Thickness* at 0.4 mm on a 0.2 mm profile) was **15 % faster at the
  same weight** with no loss in any proxy.
- **Reinforced lines are the most promising "stronger" idea.** Doubling every infill line at the
  same weight (Cura's *Infill Line Multiplier* with the spacing widened to match) gave **13 to 18 %
  more layer-to-layer contact per gram** for 1 to 5 % more time. Thick gyroid with 30 mm cells did
  **+29 %** for 14 % more time. Combined with the thicker layers: 3 % lighter, 12 % faster, 22 %
  more contact.
- **Triangles are a specialist tool.** On a plate they were about 70 % as stiff as plain infill at
  the same weight. They are good when you know where the force goes, which is why the plug-in now
  has a force-direction arrow.
- **The final test, staggered thick infill, scored best of all on layer splitting:** wide infill
  beads whose
  joins sit half-way up a wall layer gave the weakest layer plane about 60 % more area at the same
  weight. It is
  also the idea closest to ADDMAN's brick-layer patents ([section
  4.14](#414-final-test-staggered-thick-infill)).
- **Nothing here is a strength test.** The proxies cannot see layer splitting, buckling, weak infill
  joints or stress at corners. Those are exactly where thick lines, tiers and rebar might earn their
  keep. [Section 6](#6-what-to-print-first) lists the five prints that would settle it.

<p align="center"><img src="docs/images/fig-map.svg" width="100%"><br><sub>Figure 1. Every variant
in every study: print time against stiffness per gram, each as a percentage of that study's own
control. Only the green corner beats the control on both. The proxy for "stiffness" differs by study
(see section 3).</sub></p>

## 2. Why bother: infill is mostly single lines

Slicer infill is a sparse 3-D pattern drawn one line wide. At 15 % a 60 mm cube is about 85 % air,
and the plastic that is there sits in strands 0.4 mm wide, joined to the layer below only where the
strand happens to overlap it. Two well-known facts make that interesting:

- **Walls carry most of the load.** PrusaSlicer's own guide puts it plainly: part strength comes
  mostly from the number of perimeters rather than infill, though infill helps in compression
  ([Prusa, Infill](https://help.prusa3d.com/en/article/infill_42)). Hobby tests agree: one tester on
  the V1 Engineering forum (thread "I sure hope my settings work") found 4 walls / 25 % about twice
  as strong as 2 walls / 50 %. A Prusa forum thread recalls CNC Kitchen's infill shoot-out finding
  gyroid best overall but no pattern beating simply adding perimeters ([Prusa
  forum](https://forum.prusa3d.com/forum/prusaslicer/prusaslicers-3d-honeycomb-infill-is-sub-optimal)).
- **Extra walls can be smuggled inside.** Adrian Bowyer's "phantom fibres" put hollow cylinders
  inside a part so the slicer prints extra walls round them ([RepRap
  Ltd](https://reprapltd.com/fibre/)). Others have done the same with spherical bubbles ([Onshape
  forum](https://forum.onshape.com/discussion/comment/80857)) and hollow cylinders ([Hackaday,
  2025-10-12](https://hackaday.com/2025/10/12/removing-infill-to-make-3d-printed-parts-much-stronger)).

So the question for every idea in this paper is the same: **at the same weight, is plastic in this
shape worth more than plastic as plain infill, and what does it cost in print time?**

## 3. The bench: how everything was measured

<p align="center"><img src="docs/images/fig-method.svg" width="100%"><br><sub>Figure 2. The bench.
Shapes are made as extra meshes with per-object settings, the real CuraEngine slices them, and
everything is scored from the G-code it writes.</sub></p>

**Slicer.** UltiMaker Cura 5.13.0 (Linux AppImage), its CuraEngine run from the command line with
the full set of settings Cura itself resolved for the default Creality Ender-3 profile: 0.4 mm
nozzle and lines, 0.2 mm layers, 4 top and 4 bottom layers, no brim, no support. Infill line spacing
is worked out from density and pattern exactly as Cura's own formula does (a first version of the
bench forgot this; see the corrections below).

**Shapes.** Each idea is made the way a Cura plug-in can make it: an extra mesh with per-object
settings.

- *cutting mesh*: subtracts its volume from the part before walls are made, so the part's own walls
  wrap it. With walls, skin and infill set to zero it leaves a void; with its own settings it prints
  its own volume (used for the recessed rebar).
- *infill mesh*: changes the infill only inside its volume (used for the pillar, column, thick
  gyroid and plain rebar).
- Model settings such as wall count, *Infill Line Multiplier* and *Infill Layer Thickness* are set
  per object.

**Scores, all from the G-code.**

| Score | What it is | Good at | Blind to |
|---|---|---|---|
| Weight | plastic actually laid down, PLA at 1.24 g/cm³ | exact | nothing |
| Time | CuraEngine's own estimate (last `TIME_ELAPSED`) | same model for every row | real acceleration differences |
| Flat bend, beam bend X / Y | part as a simply supported beam, section stiffness summed from where plastic is | where material sits | joints, layer bonding |
| Racking, in-plane bend | 2-D finite elements on the through-thickness density map, 0.8 mm elements, stiffness = fill | in-plane trusses | 3-D effects |
| Squash, side | layers as springs in series under compression; sideways load as a cantilever | columns and shells | buckling |
| Layer contact per gram | area where a layer's lines sit on lines of the layer below, inside the walls, per gram | thin versus thick strands | how strong each contact is |
| Skin bridge | widest gap the top skin must span in the last layer under it | sagging roofs | whether it actually sags |

Every proxy treats a gram of plastic as equally strong wherever it is and however it is bonded. That
**flatters plain infill**, whose joints are the weak point in real parts, and it is the main reason
the clever shapes look no better here. A sensitivity run with stiffness growing as fill squared
(infill treated as a bending foam) moved results a little toward the skeletons but did not change
any ranking.

**Corrections made along the way.** An early plate bench changed the infill percentage without
changing the engine's line spacing, so its "15 %" was really 10 %; it was fixed and the old figures
were relabelled. The line-spacing multipliers for Cubic Subdivision (3) and Lightning (1.6) were
later corrected to match Cura's formula. Thick infill layers are spread over the layers they fill
before scoring. These fixes are logged in the Staligtights changelog, copied into
[archive](archive/staligtights-CHANGELOG.md).

## 4. The twelve labours

Every table below gives percentages of that study's control unless it says grams or minutes.

### 4.1 Hidden tubes (phantom fibres)

**Idea.** Find the deep, thick parts of a model and run small vertical hollow tubes through them, 3
mm across on a 9 mm grid, with 45° cone ends so nothing needs support. The slicer wraps every tube
in walls: hidden extra walls inside the infill.

<p align="center"><img src="docs/images/tube-section.jpg" width="80%"><br><sub>Figure 3. A cut
through the tubes: hollow cores, cone ends, walls round each one.</sub></p>

<p align="center"><img src="docs/images/layer-15-walls.jpg" width="80%"><br><sub>Figure 4. One
sliced layer: every tube gets its own ring of walls, and nothing is printed inside them.</sub></p>

**Measured** (40 × 40 × 30 mm box, 10 % infill, 16 tubes, 384 mm of tube):

| Variant | Filament (mm) | Change |
|---|---|---|
| Plain | 4374 | - |
| Tubes as voids, 45° cones | 5647 | +29 % |
| Tubes as voids, 60° cones | 5653 | +29 % |
| Tubes as infill meshes | 5263 | +20 % |

Nothing was printed inside a tube, and support never switched on inside them even at a 30° support
angle, so a cone end only has to be self-supporting (45° or steeper). Time and strength were not
scored in this first study. The same "extra walls cost more than they look" pattern shows up in
every later study.

**Verdict.** Works as designed in the slicer. Whether +29 % plastic buys more than +29 % strength is
untested; Bowyer's post reports a stress-zone improvement that I have not reproduced.

### 4.2 Skeleton triangles on a plate

**Idea (Matthew's sketch).** Cut a flat part into big triangular pockets with rounded tips,
separated by solid ribs, optionally keeping a 1.5 mm floor. Triangles are a stretch-dominated truss:
Ashby's work puts stretch-dominated lattices at about three times the stiffness of bending ones
([NSF-hosted FDM lattice paper](https://par.nsf.gov/servlets/purl/10381431)), and printed PLA wing
ribs did best as trusses ([Rapid Prototyping Journal](https://doi.org/10.1108/RPJ-02-2018-0044)).
Isogrid design guidance warns that bigger pockets buckle sooner while smaller ones cost rib weight
([NASA Isogrid Design Handbook](https://ntrs.nasa.gov/citations/19730011184); [US
11577815](https://patents.google.com/patent/US11577815B2)). Rounded tips matter because a sharp
corner concentrates stress far more than a round hole, whose factor is about 3 (Hong Kong PolyU AAE
virtual lab on stress concentration).

<p align="center"><img src="docs/images/skeleton-layers.jpg" width="80%"><br><sub>Figure 5. Big
triangle "bays" with one thick diagonal rib each, rounded tips, and the 1.5 mm floor.</sub></p>

**Measured** (60 × 60 × 12 mm plate, cubic infill, every rib and the control sharing the same wall
count):

<p align="center"><img src="docs/images/fig-plate.svg" width="100%"><br><sub>Figure 6. Skeleton
plates against a plain 4 wall / 15 % plate. Racking is in-plane shear stiffness.</sub></p>

| Variant | Weight (g) | Time (min) | Flat bend | Racking | In-plane bend |
|---|---|---|---|---|---|
| Control: 4 walls, 15 % | 18.6 | 124 | 100 | 100 | 100 |
| Big triangles, 1.5 mm floor | 18.7 | 140 | 68 | 72 | 68 |
| Big triangles, cut through | 14.4 | 107 | 39 | 24 | 3 |
| Small 24 mm lattice, floor | 22.2 | 167 | 103 | 100 | 100 |

The 3 % in-plane bend of the cut-through plate is partly local: the load lands over an open pocket.

**Verdict.** At equal weight the floored skeleton is about 70 % as stiff and 12 % slower. On a thin
plate it does not save plastic against plain infill; it moves it from infill into solid ribs, and
walls print slower than infill. It should pay off against high infill, solid parts and known
in-plane loads (section 4.13), none of which were tested here.

### 4.3 Ribs sized in walls, not millimetres

**Idea.** A rib narrower than a few walls is pointless, so size it in walls: rib width = 2 × walls ×
line width (5 walls at 0.4 mm gives a 4 mm rib), and raise the part's own wall count to match so the
rib is printed as walls only, no infill.

| Ribs and walls | Weight vs same-wall control | Time | Flat | Racking | In-plane bend |
|---|---|---|---|---|---|
| 4 walls (3.2 mm rib) | 101 | 112 | 68 | 72 | 68 |
| 5 walls (4.0 mm rib) | 111 | 121 | 77 | 79 | 73 |
| 6 walls (4.8 mm rib) | 115 | 127 | 85 | 84 | 76 |

**Verdict.** Wider ribs close the gap with plain infill, but only by adding plastic and time faster
than they add stiffness.

### 4.4 Lattices with no infill at all

**Idea.** If ribs are solid walls, switch the infill off and let the triangles carry everything.

| Lattice (infill 0 %, 1.5 mm floor) | Pockets | Weight | Time | Flat | Racking | In-plane bend |
|---|---|---|---|---|---|---|
| 24 mm, 5-wall ribs | 6 | 109 | 123 | 101 | 76 | 73 |
| 24 mm, 6-wall ribs | 6 | 121 | 135 | 108 | 80 | 78 |
| 24 mm, 8-wall ribs | 6 | 140 | 156 | 120 | 90 | 91 |
| 16 mm, 5-wall ribs | 21 | 140 | 168 | 117 | 100 | 96 |
| 24 mm, 5-wall ribs, cut through | 6 | 105 | 118 | 87 | 57 | 60 |

**Verdict.** Per gram every row is below the 4 wall / 15 % control (flat 83 to 92 %, racking 54 to
71 %). Only the 16 mm lattice matches the control's racking, at 40 % more weight and 68 % more time.

### 4.5 An empty shell with a pillar

**Idea.** Drop the infill and put one thick, walls-only pillar up the middle.

**Measured** (40 × 40 mm cubes at 20, 40 and 60 mm tall, 4 walls; pillars are concentric walls
only):

| 40 mm cube | Weight | Time | Squash | Side | Squash per g |
|---|---|---|---|---|---|
| Control: 15 % (24.8 g, 160 min) | 100 | 100 | 100 | 100 | 100 |
| Empty shell | 60 | 67 | 55 | 75 | 91 |
| Shell + 8 mm pillar | 70 | 79 | 66 | 75 | 94 |
| Shell + 14 mm pillar | 89 | 101 | 88 | 77 | 99 |

The 20 and 60 mm cubes gave nearly the same percentages (full table in
[archive](archive/staligtights-DESIGN_NOTES.md)).

**Verdict.** A pillar buys squash stiffness about in proportion to its plastic, and concentric walls
print slowly. With no infill the top skin has to bridge up to about 37 mm, or 11 to 19 mm with a
pillar. The empty shell is the surprise: 40 % lighter and a third faster, and per gram not far
behind.

### 4.6 Tiers: a column that lands on slabs

**Idea (Matthew's refinement).** One cube split into three storeys by thin solid slabs, with a
central column that meets each slab over 25 % of the footprint instead of at a point. Each chamber
then needs only short bridges, and the thin outer walls are braced every third of the height.

<p align="center"><img src="docs/images/fig-cubes.svg" width="100%"><br><sub>Figure 7. Shells,
columns and tiers in a 40 mm cube, against 15 % infill.</sub></p>

| 40 mm cube, 0 % infill | Weight | Time | Squash | Side | Squash per g | Wall buckling margin |
|---|---|---|---|---|---|---|
| 20 mm column (25 %), solid | 138 | 128 | 144 | 90 | 104 | 1× |
| 20 mm column, 4 mm walled ring | 109 | 123 | 111 | 89 | 102 | 1× |
| Same ring, 3 tiers (two 1.2 mm slabs) | 123 | 134 | 116 | 92 | 94 | 9× |
| Solid column, 3 tiers | 150 | 138 | 150 | 94 | 100 | 9× |

*Wall buckling margin* is geometry only: the unsupported wall height drops from 40 to about 13 mm,
and Euler buckling load goes as one over height squared.

**Verdict.** A 25 % column is heavy and only level with infill per gram. Tiers cost about 12 %
weight and 9 % time and add little in the proxies. They shrink the bridges to about 8 mm and, if the
estimate holds, make the walls far harder to buckle, which is the real case for them and is
untested.

### 4.7 Thick gyroid

**Idea (Matthew's).** Instead of many thin single-line cells, use a few big gyroid cells with thick
walls, each "wavy line" 3 to 7 layers thick: about three cells up a 100 mm block. The point is that
a reinforced strand should beat the same mass of single lines.

**How.** The gyroid sheet (where |sin x cos y + sin y cos z + sin z cos x| is below a level chosen
to fill 15 % of the volume) is built as a mesh with marching cubes and printed solid as an infill
mesh, with the part's own infill off. 20 mm cells give walls about 1.0 mm thick (about 5 layers, 2.5
lines); 30 mm cells about 1.5 mm (7 layers, 3.6 lines). The code for this is new: the Gyroid Filter
project uses the slicer's own gyroid and has no mesh generator to reuse.

| 60 mm cube, equal weight within 2 % | Time | Squash | Side | Layer contact per g | Skin bridge |
|---|---|---|---|---|---|
| Control: Cura cubic 15 % (69.9 g, 406 min) | 100 | 100 | 100 | 100 | 0.2 mm |
| Cura gyroid 15 %, single line | 111 | 101 | 102 | 108 | 0.2 mm |
| Thick gyroid, 20 mm cells, infill speed | 123 | 100 | 97 | 105 | 9.3 mm |
| Thick gyroid, 30 mm cells, infill speed | 114 | 101 | 101 | 129 | 13.6 mm |
| (either, printed at wall speed) | 138 to 146 | | | | |

**Verdict.** At equal density a gyroid's stiffness does not depend on its cell size, so the squash
and side proxies cannot separate these, as expected. The difference shows in layer contact: 30 mm
cells with 1.5 mm walls sit **29 % better on the layer below per gram** than cubic and 19 % better
than Cura's gyroid. Costs: 14 % more time, a 14 mm skin bridge (Cura adds a dense layer under the
skin for normal infill, not for this), and only two or three cells across a part, so the edge cells
are cut open. In a Box-Behnken study of printed gyroid, diamond and octet lattices, cell size had
the strongest effect on maximum force, ahead of wall thickness
([PMC12157007](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12157007/)). Nobody I found has tested
big-cell thick-wall infill against single-line infill at equal mass.

### 4.8 Reinforced lines: doubled and tripled infill

**Idea.** The same thought as thick gyroid, with no new geometry: print every infill line two or
three times side by side and space the lines two or three times wider, so the weight stays the same.
In Cura that is *Infill Line Multiplier* with the density divided by the same number, because Cura's
line spacing ignores the multiplier.

<p align="center"><img src="docs/images/fig-bond.svg" width="100%"><br><sub>Figure 8. Layer-to-layer
contact per gram, the one proxy that sees thin versus thick strands. Print time change in
brackets.</sub></p>

| 40 mm cube, equal weight | Weight | Time | Squash per g | Side per g | Layer contact per g |
|---|---|---|---|---|---|
| Cubic, lines doubled | 97 | 105 | 99 | 102 | 113 |
| Cubic, lines tripled | 97 | 101 | 99 | 101 | 115 |
| Gyroid, lines doubled | 100 | 104 | 100 | 101 | 118 |

**Verdict.** The cheapest way to get thick strands: no geometry, a few per cent of time, 13 to 18 %
more contact per gram. OrcaSlicer's documentation says 2 or 3 infill lines can improve strength and
print speed without using more material ([OrcaSlicer
wiki](https://www.orcaslicer.com/wiki/print_settings/strength/strength_settings_infill.html)), and a
2023 *Polymers* study varied Cura's multiplier along with density and pattern
([PMC10302498](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10302498/)). In Cura it was not faster.

### 4.9 Thicker infill layers

**Idea.** Print the infill only every second layer, at double height. Walls and skin keep the fine
layers, and the infill takes half the trips. PrusaSlicer calls this *combine infill every n layers*
([Prusa, Infill](https://help.prusa3d.com/en/article/infill_42)); Cura calls it *Infill Layer
Thickness*.

| 40 mm cube | Weight | Time | Squash per g | Side per g |
|---|---|---|---|---|
| Cubic, 0.4 mm infill layers | 100 | **85** | 100 | 100 |
| Cubic, lines doubled + 0.4 mm infill layers | 97 | **88** | 100 | 102 |

On the 60 mm cube the combination was 97 % weight, 88 % time and 122 % layer contact per gram.

**Verdict.** The clearest win in the paper. One caution: Cura shows a warning when the infill layer
is more than 0.75 × the nozzle (0.3 mm for a 0.4 mm nozzle), so 0.4 mm on a 0.4 mm nozzle is past
Cura's comfort zone. It sliced without complaint, but whether it prints well is untested.

### 4.10 The rest of Cura's patterns

<p align="center"><img src="docs/images/fig-infills.svg" width="100%"><br><sub>Figure 9. Cura's
patterns, the two setting tricks and the hollow sphere, all at 15 % in a 40 mm cube.</sub></p>

| 40 mm cube, 15 % | Weight | Time | Squash per g | Layer contact per g |
|---|---|---|---|---|
| Gyroid | 101 | 107 | 100 | 108 |
| Cubic subdivision (adaptive) | 93 | 93 | 99 | 104 |
| Octet | 100 | 100 | 100 | 99 |
| Quarter cubic | 100 | 101 | 100 | 99 |
| Lightning | 65 | 78 | 91 | 56 |

**Verdict.** Octet and quarter cubic behave like cubic. Cubic subdivision saves 7 % plastic and time
at about the same stiffness per gram, because it thins the infill far from the walls. Lightning only
holds up the top skin.

### 4.11 A hollow sphere with a tower

**Idea (Matthew's).** A big hollow sphere inside the part, its own walls acting as a shell, a small
tower up the middle to hold its roof, and infill round it.

| 40 mm cube, 26 mm void | Weight | Time | Squash per g | Side per g | Roof flatter than 45°, unsupported |
|---|---|---|---|---|---|
| Hollow sphere | 106 | 116 | 101 | 97 | 18.4 mm |
| Same + 6 mm tower | 109 | 120 | 101 | 94 | 6.2 mm ring |
| Teardrop void (45° roof), no tower | 107 | 116 | 101 | 96 | 4.8 mm cap |

**Verdict.** No gain: the sphere's own walls cost more than the infill they replace. If a void is
wanted, a teardrop roof needs no tower.

### 4.12 Rebar

**Idea (Matthew's).** Two or three solid bars 3 mm wide and 2 mm tall (wide side flat), every 20 mm
up, alternating X and Y, floating on the sparse infill. They act as rebar one way and as pillars the
other, with a small recess into the walls to keep them engaged.

**How.** "Recessed" bars are cutting meshes that run into the walls to 0.8 mm from the outside, so
the inner walls wrap round each end. "Plain" bars are infill meshes that only replace infill and
stop at the inner wall. Bar lines run along the bar.

<p align="center"><img src="docs/images/fig-rebar.svg" width="100%"><br><sub>Figure 10. Rebar in a
60 mm cube. Beam bending is the cube as a beam along X, loaded from above, which is where rebar
should help.</sub></p>

| 60 mm cube | Weight | Time | Bend X per g | Bend Y per g | Layer contact per g |
|---|---|---|---|---|---|
| 3 bars per layer, recessed | 116 | 136 | 99 | 100 | 122 |
| 2 bars per layer, recessed | 111 | 124 | 100 | 99 | 115 |
| 3 plain bars | 105 | 110 | 98 | 99 | 107 |
| 3 recessed bars + fast strong infill | 114 | 126 | 101 | 102 | 145 |

**Verdict.** The recess is expensive: Cura wraps every bar in walls and puts four skin layers above
and below it, so the bars cost about three times their own plastic. Bending stiffness rises only as
fast as the weight. Where rebar might really help is in holding sparse infill together across a
crack or a weak joint, which these proxies cannot see.

### 4.13 Bonus: telling triangles where the force goes

Triangles are excellent for a known load and poor for a general part. So the plug-in got a
**force-direction arrow**: a flat arrow in the Cura scene that is never sliced, because Cura only
sends nodes marked sliceable to the engine and the arrow is not marked. Turn it with the Rotate
tool, then skeletonise. The layout is rotated so the ribs run along the force and the diagonals
brace it, like a truss. Where whole bays do not fit at that angle, the bays are made smaller.

In real Cura a 30° arrow read back as 30.0° and the pockets came out turned to match. No strength
figures exist for this yet.

### 4.14 Final test: staggered thick infill

**Idea (Matthew's).** A hybrid of thick infill and a Z stagger: wide, tall infill beads (about 0.8
mm wide and 0.3 mm tall from a 0.4 mm nozzle) printed so that each infill join sits half-way up a
wall layer. Then no horizontal plane is a join for both walls and infill at once, which should
resist splitting between layers.

**How.** Cura already prints infill every second layer at double height, but its joins still land on
every other wall join. The bench post-processes Cura's G-code: from the second to the second-last
infill layer, each infill block is moved to the end of its layer and printed half a wall layer
higher (0.1 mm on 0.2 mm layers, 0.075 mm on 0.15 mm layers). The first and last infill layers are
left alone so the infill still meets the skins. Variants use Cura's *Infill Line Width* at 0.8 mm
(Cura's spacing formula widens the spacing to keep the same weight) or doubled lines. The G-code is
for scoring only and was not checked for printing.

**New score: weakest layer plane.** For every height where beads meet, add the area crossed by solid
beads to *r* times the area where beads only touch (r = 0.5: a layer join counted as half as strong
as the plastic), and take the weakest plane between 2 and 38 mm. It is a layer-splitting proxy, not
a test.

<p align="center"><img src="docs/images/fig-stagger.svg" width="100%"><br><sub>Figure 11. Thick,
wide and staggered infill in a 40 mm cube, 15 % cubic, against a control with the same layer
height.</sub></p>

| 40 mm cube, 15 % cubic | Weight | Time | Weakest plane (r 0.5) | Weakest plane (r 0.3) |
|---|---|---|---|---|
| 0.4 mm infill layers, not staggered | 100 | 85 | **81** | 81 |
| 0.4 mm infill layers, staggered | 100 | 85 | 149 | 240 |
| Wide 0.8 × 0.4 mm infill, not staggered | 100 | 76 | 102 | 102 |
| Wide 0.8 × 0.4 mm infill, staggered | 100 | 76 | **162** | 237 |
| Doubled lines + 0.4 mm layers, staggered | 97 | 88 | 158 | 219 |
| 0.15 mm layers: wide 0.8 × 0.3 mm, not staggered | 99 | 75 | 102 | 102 |
| 0.15 mm layers: wide 0.8 × 0.3 mm, staggered | 99 | 75 | **160** | 229 |
| 0.15 mm layers: wide 0.8 × 0.3 mm, faded over 4 layers | 99 | 75 | **160** | 229 |
| 0.15 mm layers: wide 0.8 × 0.3 mm, faded over 10 layers | 99 | 75 | 104 (160 in the middle) | 104 |

**Verdict.**

- **The stagger is the strongest result in this paper's proxies:** about 50 to 60 % more area
  holding the weakest plane at the same weight. The gain depends heavily on how weak a layer join
  really is (r), which is why the r 0.3 column is so much bigger. Only a Z-direction pull test can
  say.
- **A correction to section 4.9:** plain 0.4 mm infill layers made the weakest plane **19 %
  weaker**. Consecutive thick infill layers overlap each other less, and the plane where wall and
  infill joins coincide gets weaker. Wide 0.8 mm lines put that back (102 %). So thicker infill
  layers are a speed win that needs wide lines to stay level.
- **Print time is optimistic for the wide lines.** A 0.8 × 0.4 mm bead at Cura's 50 mm/s infill
  speed needs 16 mm³/s of melt, more than a stock hotend can usually supply; 0.8 × 0.3 needs 12
  mm³/s. The engine estimate ignores that, so expect the real saving to shrink unless the infill is
  slowed. Cura and PrusaSlicer warn about infill layers taller than 0.75 to 0.8 × the nozzle, which
  makes 0.3 mm the realistic height for a 0.4 mm nozzle.
- **The first staggered infill layer is 0.5 mm tall and the last unshifted one 0.3 mm** (on 0.2 mm
  layers), so beads of different heights appear near the bottom and top of the infill. See the
  patent note.

**Patent note (not legal advice).** I read the claims of the ADDMAN family on Google Patents on
2026-12-17, the same family as the earlier Shift-LoK research:

- **US 11,813,789** (granted, active): the claims cover halving a bead's flow, doubling its feed
  rate, or laying the bottommost and uppermost layers "in alternating bead height layers". No claim
  mentions infill or walls; the staggered offset itself is in the description (FIG. 5), not the
  claims. The 0.5 mm and 0.3 mm transition beads are nearest to this, although they sit inside the
  part rather than in its bottommost and uppermost layers.
- **US 12,017,407** (granted, active): walls of alternating width with strengthening infill in the
  gaps, abutting the narrower layers. A sideways arrangement; the walls here are uniform. Not this.
- **US 11,331,848** (granted): crosswise half-width end beads. Not this.
- **EP 4 094 924 A1** (pending, not granted, six third-party observations): claim 1 is beads that
  "overlap one another" in a potential shear plane. Staggered infill does that across every wall
  join, so it would sit inside that wording if the claim were granted as filed. Plain thick infill
  already crosses every other wall join, and Slic3r has offered "infill every n layers" since about
  2012 ([Slic3r blog](https://slic3r.org/blog/1.5-years-of-slic3r-development/)), years before the
  2019 priority date: the kind of prior art the observations raise.
- **UK:** no patent in this family was found granted for the UK. The Patents Act 1977 s.60(5)(a) and
  (b) exempt private non-commercial and experimental acts. The US has no such general exemption.

**Faded stagger: a possible design-around.** US 11,813,789's claim 3 is about the *bottommost and
uppermost*
layers being laid in alternating bead heights, and its claims 1 and 2 halve a bead's flow or double
its feed rate.
So the shift can instead *fade in and out*: the first and last infill layers sit at normal height,
and the offset
grows by a small step per infill layer until it reaches half a wall layer. With a 4-layer fade on
0.15 mm layers
the infill beads step from 0.300 mm to 0.281 or 0.319 mm (about 6 %), never doubled or halved, and
the part's
bottom and top are ordinary layers. The fixed stagger instead needs one 0.525 mm bead.

The score needed one fix for this: a crack can step across joins that are almost level, so bead ends
within 0.04
mm of a plane now count as meeting there. A tiny offset is not counted as a stagger. (The
fixed-stagger numbers
above did not change.) With that rule:

- A **4-layer fade** gave the same +60 % as the fixed stagger. In both, the weakest plane is the
  join between the
  bottom skin and the first infill, which the stagger never touches.
- A **10-layer fade** keeps +60 % in the middle, but its slow ramp leaves about 3 mm at each end
  where the offset
  is too small to count, and there it is only level with unstaggered wide infill (104 %). Parts
  break at their
  weakest plane, so a short fade is better.

This is a reading of claim wording, not a legal opinion. Courts can treat a close variant that works
the same way
as equivalent, ADDMAN has four US applications still pending, and the European application's claim 1
(beads that
overlap in a shear plane) would cover any stagger, faded or not, if it were granted as filed. Ask a
patent
attorney before relying on it.

So plain thick and wide infill uses features slicers have had for over a decade. The stagger is the
part closest to ADDMAN's idea. Publishing it as research is what this paper does; a tool that prints
it should be treated like Shift-LoK (not offered for use in the US without permission) and checked
with a patent attorney first.

## 5. The big picture

Figure 1 puts every variant on one map. Nearly everything sits on or below the 100 % per-gram line,
spread along the time axis. The ones left of the line are the cheap settings (thicker infill layers,
doubled lines with thicker layers, cubic subdivision) and the empty shell.

| Rank | Idea | Weight | Time | What it buys (proxy) | Worth a print test? |
|---|---|---|---|---|---|
| 1 | Staggered wide infill, faded over 4 layers (0.8 × 0.3 mm on 0.15 mm layers) | 99 | 75* | weakest layer plane +60 % | **Yes, first** |
| 2 | Doubled lines + 0.4 mm infill layers | 97 | 88 | same stiffness, +22 % layer contact | **Yes** |
| 2b | 0.4 mm infill layers alone | 100 | 85 | same stiffness; weakest layer plane −19 % | Only with wide lines |
| 3 | Thick gyroid, 30 mm cells | 102 | 114 | same stiffness, +29 % layer contact | **Yes** |
| 4 | Doubled or tripled lines | 97 | 101 to 105 | +13 to 18 % layer contact | Yes |
| 5 | Cubic subdivision | 93 | 93 | same per gram | Yes, cheap |
| 6 | Tiers with a 25 % ring column | 123 | 134 | 9× buckling margin (calculated) | Yes, for thin-walled boxes |
| 7 | Skeleton triangles with the force arrow | ~100 | ~112 | untested in this orientation | Yes, with a known load |
| 8 | Rebar, recessed | 116 | 136 | crack bridging (unscored) | Maybe |
| 9 | Pillars, spheres, through-cut plates | various | various | below infill per gram | Only for looks or weight |

\* Engine estimate; wide beads may need slower infill on a stock hotend (section 4.14).

## 6. What to print first

Five prints would turn this paper's proxies into evidence. Use the same printer, filament and day
for every specimen, and print at least three of each.

1. **Compression cubes, 40 mm:** cubic 15 % against doubled lines + 0.4 mm layers against thick
   gyroid (30 mm cells). Crush them flat and record the peak load and the load at 5 % strain.
2. **Layer-split bars, 20 × 20 × 100 mm, printed standing up:** the same three plus staggered wide
   infill on 0.15 mm layers, pulled apart along Z. This is where layer contact and the stagger
   should show.
3. **Three-point bend plates, 60 × 60 × 12 mm:** plain 4 walls / 15 % against big triangles with a
   floor, with the force arrow both along the span and across it.
4. **Thin-walled box, 40 mm, 2 walls:** one tier against three tiers, squashed until the walls
   buckle.
5. **Rebar beams, 20 × 20 × 120 mm:** plain against recessed bars along the length, in three-point
   bend past the first crack.

Weigh every part and time every print, so the results are per gram and per minute like everything
above.

## 7. What this paper cannot tell you

- **No part was printed or broken.** All strength-like numbers are proxies from the G-code.
- **The proxies treat every gram as equal.** They cannot see layer adhesion strength, infill-to-wall
  joints, buckling, stress concentrations, creep or impact.
- **One printer profile, one material model.** Ender-3 defaults, PLA density, 0.4 mm nozzle, 0.2 mm
  layers. Faster machines with real acceleration settings could reorder the time results.
- **Small parts.** 40 to 60 mm cubes and a 60 mm plate. Cell-size and edge effects change with part
  size.
- **Cura's own Slice button** with these meshes was not run inside the app; the command-line engine
  stood in with the same resolved settings.
- **Some sources are secondhand** (the CNC Kitchen result via a forum post; the Bowyer figure not
  re-read). They are marked as such where used.

## 8. Defensive publication

This paper is published so the techniques below stay free for everyone to use. It is intended as
prior art from its publication date (first published 2026-12-17). It describes:

1. Adding hidden vertical hollow tubes with conical ends inside thick regions of a model, as slicer
   cutting meshes, so the slicer prints extra internal walls round them, with tube placement from a
   depth (distance-to-surface) field.
2. Skeletonising a part from the top with filleted triangular pockets in a "bays" layout (roughly
   square bays each split along an alternating diagonal), with an optional floor, where the rib
   width is set from a wall count (2 × walls × line width) and the part's per-object wall count is
   raised so the ribs print as walls only.
3. A non-printing direction marker in the slicer scene, read for its orientation and used to rotate
   a pocket or lattice layout so ribs follow a stated load direction, with bay size reduced
   automatically when whole bays do not fit.
4. A one-click equal-mass "reinforced line" infill: multiplying infill lines while dividing the
   density by the same factor, optionally combined with infill layers at a multiple of the layer
   height, limited to the slicer's own warning threshold.
5. Thick-walled triply periodic (gyroid) sheets with very large cells, generated as a mesh with the
   wall level solved for a target volume fraction and printed as solid infill in place of the
   slicer's sparse infill.
6. Tiered internal structures: a central column meeting solid internal slabs over a set fraction of
   the footprint, dividing a part into chambers so bridges stay short and thin walls are braced.
7. Internal "rebar": solid bars laid flat at intervals in Z, alternating direction, either replacing
   infill or recessed into the walls as cutting meshes so the walls wrap their ends.
8. Scoring infill variants from slicer G-code alone: weight from deposited volume, layer-to-layer
   contact area per gram from rasterised layers, skin bridge span from the last layer under the
   skin, and beam, column and 2-D finite-element stiffness proxies from the deposit map.
9. Staggered thick infill: sparse infill printed at a multiple of the wall layer height and shifted
   in Z by a
   fraction of a wall layer (for example half), so infill layer joins sit inside wall beads and
   every wall join is
   crossed by a solid infill bead, made by moving each infill block to the end of its layer and
   raising it, with
   the first and last infill layers left unshifted to meet the skins, optionally with infill lines
   wider than the
   nozzle at the same infill weight; and scoring it by a weakest-plane measure (area crossed by
   solid beads plus a
   fraction of the area that only touches, per horizontal plane). The shift may also fade in over
   the first few infill
   layers and out over the last few, a small fixed step per infill layer, so the first and last
   infill layers
   are unshifted and no bead differs in height from the one below by more than the step.

## 9. Sources

- Adrian Bowyer, RepRap Ltd, "Phantom fibres": <https://reprapltd.com/fibre/>
- Onshape forum, bubble-filling FeatureScript discussion:
  <https://forum.onshape.com/discussion/comment/80857>
- Hackaday, "Removing infill to make 3D printed parts much stronger", 2025-10-12:
  <https://hackaday.com/2025/10/12/removing-infill-to-make-3d-printed-parts-much-stronger>
- Prusa Knowledge Base, Infill: <https://help.prusa3d.com/en/article/infill_42>
- OrcaSlicer wiki, infill strength settings:
  <https://www.orcaslicer.com/wiki/print_settings/strength/strength_settings_infill.html>
- *Polymers* 2023, Cura infill line multiplier study:
  <https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10302498/>
- Cellular structures under compression (gyroid, diamond, octet, Box-Behnken):
  <https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12157007/>
- FDM gyroid and the Gibson-Ashby model: <https://doi.org/10.1007/s00170-020-05239-4>
- Stretch- versus bending-dominated FDM lattices (NSF public access):
  <https://par.nsf.gov/servlets/purl/10381431>
- Truss topologies for printed PLA wing ribs, *Rapid Prototyping Journal*:
  <https://doi.org/10.1108/RPJ-02-2018-0044>
- NASA Isogrid Design Handbook: <https://ntrs.nasa.gov/citations/19730011184>
- US 11577815, isogrid patterns for structural panels:
  <https://patents.google.com/patent/US11577815B2>
- Hong Kong PolyU AAE virtual lab, stress concentration (read in December 2026; no stable link kept)
- V1 Engineering forum, "I sure hope my settings work" (walls versus infill test; no stable link
  kept)
- Prusa forum thread recalling CNC Kitchen's infill shoot-out:
  <https://forum.prusa3d.com/forum/prusaslicer/prusaslicers-3d-honeycomb-infill-is-sub-optimal>
- UltiMaker Cura 5.13 and CuraEngine (LGPL-3.0 / AGPL-3.0, used unmodified as a tool):
  <https://github.com/Ultimaker/Cura>

## Appendix A: rerun the benches

Every number in this paper came from the scripts in [archive/bench-scripts](archive/bench-scripts/)
and is stored raw in [archive/bench](archive/bench/). All charts are drawn from that data by
[tools/figures.py](tools/figures.py).

1. Download UltiMaker Cura 5.13 for Linux and unpack the AppImage (`--appimage-extract`).
2. Get Cura's resolved settings for your printer as JSON (the Staligtights self-test writes them;
   see the plug-in repo).
3. Run, for example: `python archive/bench-scripts/bench_infills.py --cura squashfs-root --settings
   <settings dir> --out out/`
4. Redraw the charts: `python tools/figures.py`.

The scripts need Python 3 with numpy, scipy, pillow and scikit-image. They run on one core and print
a line per variant; a 60 mm cube takes a few minutes per variant on a 2-core machine. The scripts
expect the [Cura Staligtights](https://github.com/The-Dorkknight/cura-staligtights) repo's `tests/`
and `plugin/` folders beside them for their helpers.

## Appendix B: files in this repo

| Path | What |
|---|---|
| [README.md](README.md) | this paper |
| [paper.pdf](paper.pdf) | this paper as a PDF; it carries the whole repo inside it |
| [docs/images](docs/images/) | cover artwork and every figure |
| [docs/index.html](docs/index.html) | the GitHub Pages picture page |
| [docs/Atlas-promo-screen.pdf](docs/Atlas-promo-screen.pdf), [docs/Atlas-promo-shorts.pdf](docs/Atlas-promo-shorts.pdf) | picture pages to screen-record and narrate over |
| [docs/promo](docs/promo/) | narration lines and captions for those |
| [evidence](evidence/) | photos of printed tests (none yet) |
| [archive/bench](archive/bench/) | raw bench results (JSON) |
| [archive/bench-scripts](archive/bench-scripts/) | the bench scripts exactly as run |
| [archive/staligtights-DESIGN_NOTES.md](archive/staligtights-DESIGN_NOTES.md) | the full research notes these chapters come from |
| [archive/staligtights-CHANGELOG.md](archive/staligtights-CHANGELOG.md) | what changed in each build, including corrections |
| [tools/figures.py](tools/figures.py) | redraws every chart |
| [tools/build_paper.py](tools/build_paper.py) | builds `paper.pdf` from this README |
| [tools/check_paper.py](tools/check_paper.py) | checks the PDF rebuilds this repo exactly |
| [tools/make_promo_pdf.py](tools/make_promo_pdf.py), [tools/wrap_md.py](tools/wrap_md.py) | promo pages; Markdown line wrapping for the PDF |
| [CITATION.cff](CITATION.cff) | how to cite this paper |
| [CHANGELOG.md](CHANGELOG.md), [docs/HISTORY.md](docs/HISTORY.md) | versions of this paper; per-build log |
| [tools/history_log.py](tools/history_log.py) | writes the per-build log |
| [LICENSE.md](LICENSE.md) | PolyForm Noncommercial 1.0.0 |

## Licence

Copyright Matthew Armstrong (<https://github.com/The-Dorkknight>). Licensed under the [PolyForm
Noncommercial License 1.0.0](LICENSE.md): free to read, use, share and build on for non-commercial
purposes, with credit. Commercial use needs separate permission. Provided as is, with no warranty
and no liability. Cura and CuraEngine belong to UltiMaker and keep their own licences; there is no
affiliation.

