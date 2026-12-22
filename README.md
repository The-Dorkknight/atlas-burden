# Atlas's Burden: experimental infill geometries

**Who holds up the world inside your 3D print? 43 insides, sliced in the real CuraEngine, squashed,
pushed and prodded in a stress calculation, in one box against one control.**

Matthew Armstrong · 2026-12-22 · version 0.1.7-wip · research paper and defensive publication

> **CORRECTION: THE EARLIER VERSIONS OF THIS PAPER WERE WRONG ABOUT STRENGTH.**
>
> Versions 0.1.0 to 0.1.4 said almost no internal shape beats plain infill, gram for gram. That was
> a fault in the score, not a finding. The score only counted how much plastic was in each layer, so
> it gave nearly every shape the same mark. If you read or quoted an earlier version, please use the
> right-hand column below.

| | **WRONG** (versions 0.1.0 to 0.1.4) | **RIGHT** (stress calculation, compared with plain cubic infill of the same weight) |
|---|---|---|
| **Patterns** | "Nearly everything sits on or below the 100 % per-gram line" | Triangles hold **62 % more** from the top, 4 % less from the side, 13 % less when racked |
| **Hidden tubes** | "Even anchored, the tubes lose to simply turning the infill up" | From the top they hold **10 % more**, 28 % more with six walls round a 0.2 mm void. Less from the side and racked |
| **Column** | "Only level with infill per gram" | A 20 mm ring column holds **16 % more** from the top, 11 % less from the side |
| **Rebar** | "Bending stiffness rises only as fast as the weight" | Holds **10 % more** from the side, 10 % less from the top |
| **Thick gyroid** | Same stiffness as cubic | **Weaker** in all three directions: 4, 10 and 24 % less (20 mm cells) |

The old strength scores are no longer used anywhere in the main text. They are kept, stamped as
wrong, in [Appendix C](#appendix-c-the-old-wrong-strength-scores) at the very end. Weights, print
times and layer-contact areas were not affected.

> **WORK IN PROGRESS: NOTHING IN THIS PAPER HAS BEEN PRINTED OR BROKEN YET.** Weight and print time
> come from real slicer output. Strength is calculated, not measured. Treat the ranking as a
> shortlist for print tests.

PDF: [The whole paper as one PDF](paper.pdf) (it carries this repo inside it) · Video pages: [Promo
pictures to narrate over](docs/Atlas-promo-screen.pdf) ([tall version](docs/Atlas-promo-shorts.pdf),
[narration](docs/promo/NARRATION.md)) · Web page: <https://the-dorkknight.github.io/atlas-burden/>

Source-available · Non-commercial. Licensed under the [PolyForm Noncommercial License
1.0.0](LICENSE.md). No warranty, no liability: you print, load and trust parts at your own risk. Not
engineering advice.

<p align="center"><img src="docs/images/atlas-cover.jpg" width="100%"><br><sub>Atlas's Burden: a
cut-away cube showing the kinds of insides this paper tests. Artwork by Matthew Armstrong.</sub></p>

## Contents

- [1. The short version](#1-the-short-version)
- [2. Wrong versus right, side by side](#2-wrong-versus-right-side-by-side)
- [3. Why bother: infill is mostly single lines](#3-why-bother-infill-is-mostly-single-lines)
- [4. How everything was measured](#4-how-everything-was-measured)
- [5. The results: one box, one control](#5-the-results-one-box-one-control)
- [6. The ideas, one by one](#6-the-ideas-one-by-one)
  - [6.1 Hidden tubes and the 0.2 mm void](#61-hidden-tubes-and-the-02-mm-void)
  - [6.2 Skeleton triangles on a plate](#62-skeleton-triangles-on-a-plate)
  - [6.3 Columns and tiers](#63-columns-and-tiers)
  - [6.4 Thick gyroid](#64-thick-gyroid)
  - [6.5 Reinforced lines: doubled and tripled
    infill](#65-reinforced-lines-doubled-and-tripled-infill)
  - [6.6 Thicker infill layers](#66-thicker-infill-layers)
  - [6.7 The rest of Cura's patterns](#67-the-rest-of-curas-patterns)
  - [6.8 A hollow sphere with a tower](#68-a-hollow-sphere-with-a-tower)
  - [6.9 Rebar](#69-rebar)
  - [6.10 Staggered thick infill](#610-staggered-thick-infill)
  - [6.11 Filleted inside corners](#611-filleted-inside-corners)
- [7. What to print first](#7-what-to-print-first)
- [8. What this paper cannot tell you](#8-what-this-paper-cannot-tell-you)
- [9. Defensive publication](#9-defensive-publication)
- [10. Sources](#10-sources)
- [Appendix A: rerun the benches](#appendix-a-rerun-the-benches)
- [Appendix B: files in this repo](#appendix-b-files-in-this-repo)
- [Licence](#licence)
- [Appendix C: the old, wrong strength scores](#appendix-c-the-old-wrong-strength-scores)

---

## 1. The short version

Atlas carried the sky on his shoulders. Inside a 3D print the job goes to a few walls and a lot of
thin, lonely infill lines. A Cura plug-in called [Cura
Staligtights](https://github.com/The-Dorkknight/cura-staligtights) tries to give Atlas better help.
This paper asks which help is worth its weight.

**One box, one control.** Every strength figure is for a 40 × 40 × 30 mm box with 2 walls. **15 %
cubic infill = 100.** 20 % cubic is always shown beside it.

| Inside | Weight | Time | From the top | From the side | Racked |
|---|---|---|---|---|---|
| **CONTROL: cubic 15 %** | 100 | 100 | 100 | 100 | 100 |
| **Cubic 20 %** | 117 | 112 | 117 | 112 | 122 |
| Triangles 15 % | 99 | 102 | **161** | 96 | 86 |
| Triangles 15 % + 3 outer walls | 111 | 113 | **188** | 109 | 103 |
| Triangles 15 % + 4 outer walls | 123 | 126 | **212** | 122 | 116 |
| 3 mm tubes with feet | 136 | 186 | 153 | 109 | 113 |
| 0.2 mm void, 6 walls | 169 | 220 | **229** | 113 | 116 |

<p align="center"><img src="docs/images/fig-league-top.svg" width="100%"><br><sub>Figure 1. Load at
first yield when squashed from the top, against weight. The black line is plain cubic infill. Above
the line beats turning the infill up; below it does not.</sub></p>

- **Direction decides.** Upright insides are strong from the top and weaker from the side. No inside
  won everywhere.
- **The cheapest win is a setting.** Swap Cubic for Triangles: 61 % more load from the top at the
  same weight and time. A third outer wall wins back the side and racking.
- **Tubes work along their own length only,** and they print slowly. More walls round the void help.
- **Side loads want outer walls and flat slabs.**
- **Open boxes: fillet the upright inside corners.** 5 mm fillets add 6 % weight and hold 48 % more
  when the box is filled ([section 6.11](#611-filleted-inside-corners)).
- **Thick strands sit better on the layer below:** 13 to 29 % more contact area per gram. That is a
  measured area, not a strength.
- **Staggered thick infill has the best layer-splitting score:** about 60 % more area across the
  weakest layer join. It is also the idea closest to ADDMAN's brick-layer patents ([section
  6.10](#610-staggered-thick-infill)).

## 2. Wrong versus right, side by side

This is the only place in the main text where the old score appears. Both scores were run on
**exactly the same slices**, and both are compared with plain cubic infill of the same weight, so
100 means "no better than turning the infill up".

<p align="center"><img src="docs/images/fig-wrong-right.svg" width="100%"><br><sub>Figure 2. The
same slices scored twice. Grey: the old, wrong score. Blue: the stress calculation, squashed from
the top.</sub></p>

**What went wrong.** The old squash score added up the plastic in each layer. For a straight-sided
part that is just its weight again. A cubic infill line leans, and only half overlaps the line below
it, yet it scored the same as an upright wall. So the old score landed between 87 and 100 for all 43
insides: it could not tell them apart. The stress calculation spreads the same slices from 90 to
170.

**How it was caught.** Matthew looked at the numbers, said they were not what he would expect, and
asked for a double check and a clearly defined control. He was right on both.

**What was and was not affected**

| Figure in earlier versions | Status |
|---|---|
| Squash, side, beam bend, flat bend, racking, and anything "per gram" made from them | **Wrong.** Moved to [Appendix C](#appendix-c-the-old-wrong-strength-scores) |
| "Weakest core layer" for tubes and spheres | **Wrong as a strength score.** Moved to Appendix C |
| Skeleton plates ("about 70 % as stiff as plain infill") | **Withdrawn.** Same fault, and not yet re-calculated |
| Thicker infill layers "with no loss in any proxy" | **Strength claim withdrawn.** The 15 % time saving stands |
| Weight, print time, filament | Not affected |
| Layer contact area, skin bridges, weakest layer join | Not affected: these are areas and gaps, and are not presented as strength |

## 3. Why bother: infill is mostly single lines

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

## 4. How everything was measured

<p align="center"><img src="docs/images/fig-method.svg" width="100%"><br><sub>Figure 3. The bench.
Shapes are made as extra meshes with per-object settings, and the real CuraEngine slices
them.</sub></p>

**Slicer.** UltiMaker Cura 5.13.0 (Linux AppImage), its CuraEngine run from the command line with
the full set of settings Cura itself resolved for the default Creality Ender-3 profile: 0.4 mm
nozzle and lines, 0.2 mm layers, 4 top and 4 bottom layers, no brim, no support. Infill line spacing
is worked out from density and pattern exactly as Cura's own formula does (a first version of the
bench forgot this; see the end of this section).

**Shapes.** Each idea is made the way a Cura plug-in can make it: an extra mesh with per-object
settings.

- *cutting mesh*: subtracts its volume from the part before walls are made, so the part's own walls
  wrap it. With walls, skin and infill set to zero it leaves a void; with its own settings it prints
  its own volume (used for the recessed rebar bars).
- *infill mesh*: changes the infill only inside its volume (used for the pillar, column, thick
  gyroid and plain rebar).
- Model settings such as wall count, *Infill Line Multiplier* and *Infill Layer Thickness* are set
  per object.

**The control.** A 40 × 40 × 30 mm box, 2 walls, 4 top and 4 bottom layers, 0.2 mm layers, **15 %
cubic = 100**. 20 % cubic is always listed. "Same weight" compares with plain cubic infill of that
weight, read between real slices from 10 to 40 %.

**Strength.** Every bead of the G-code becomes a row of small blocks (0.4 mm, key rows again at 0.2
mm), and a finite-element solve finds the stress in each. "Strength" is the load when the most
stressed 2 % of the plastic reaches yield. Four loads:

- **Top:** squashed from above.
- **Side:** squashed from the side.
- **Rack:** the top pushed sideways and held level.
- **Spot:** a 12 mm square pressed into the middle of the top skin with the bottom held.

**Checks.** A solid block matches the hand calculation to 0.1 %. A strip two beads thick buckles 9 %
above the textbook load, one bead thick 24 % above. Seven key rows at 0.2 mm blocks moved no ratio
by more than 5 points. The control's buckling load is roughly 3 to 4 times its yield load, so
buckling does not decide this squat box. PLA properties are assumed, so only ratios are given.

**Other figures, straight from the G-code**

| Figure | What it is | Blind to |
|---|---|---|
| Weight | plastic actually laid down, PLA at 1.24 g/cm³ | nothing |
| Time | CuraEngine's own estimate (last `TIME_ELAPSED`) | real acceleration differences |
| Layer contact per gram | area where a layer's lines sit on lines of the layer below, inside the walls | how strong each contact is |
| Weakest layer join | area holding the weakest horizontal plane together (section 6.10) | how strong each join really is |
| Skin bridge | widest gap the top skin must span | whether it actually sags |

Some weights, times and contact areas in section 6 come from earlier 40 and 60 mm cubes with 4 walls
and their own 15 % cubic control. Each table says which part it is for.

**Smaller corrections made earlier.** An early plate bench changed the infill percentage without
changing the engine's line spacing, so its "15 %" was really 10 %. The line-spacing multipliers for
Cubic Subdivision (3) and Lightning (1.6) were later corrected to match Cura's formula. All are
logged in the [archive](archive/staligtights-CHANGELOG.md).

## 5. The results: one box, one control

<p align="center"><img src="docs/images/league-slices.jpg" width="75%"><br><sub>Figure 4. Eight of
the 43 insides, as sliced. Top: one layer from above. Below: a cut through the middle (thick patches
are walls the cut runs along).</sub></p>

<p align="center"><img src="docs/images/fig-league-side.svg" width="100%"><br><sub>Figure 5a.
Squashed from the side. (Squashed from the top is Figure 1.)</sub></p>

<p align="center"><img src="docs/images/fig-league-rack.svg" width="100%"><br><sub>Figure 5b.
Racked: the top pushed sideways and held level.</sub></p>

All 43, sorted by the all-round score (the geometric mean of top, side and rack at the same weight).
The first columns are % of the control; the "same weight" columns compare with plain cubic infill of
that weight.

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

**Against published tests.** Bowyer's 0.5 mm fibres made a beam 54 % stiffer for 0.46 g on 6.06 g.
They ran *along* the beam near its most stressed faces, which fits "direction decides". Honeycomb
had the best strength per mass of 12 patterns in one PLA study at 50 % infill. **One study
disagrees:** Kamer found octet best on all three axes against grid, cubic, quarter cubic and gyroid.
Here octet is level with cubic, and grid is far better from the top. The solve assumes perfectly
fused beads and stops at first yield, so weak line crossings and crushing after yield are not in it.

**What to use**

- **General part:** triangles with 3 or 4 outer walls.
- **A load straight up and down one known line:** tubes or rods, with more walls.
- **Side loads:** outer walls and flat slabs.

## 6. The ideas, one by one

How each idea is built, what it costs, and what the stress calculation says. Weights and times are %
of that part's own 15 % cubic control unless a unit is given.

### 6.1 Hidden tubes and the 0.2 mm void

**Idea.** Find the deep, thick parts of a model and run small vertical hollow tubes through them, 3
mm across on a 9 mm grid, with 45° cone ends so nothing needs support. The slicer wraps every tube
in walls: hidden extra walls inside the infill.

<p align="center"><img src="docs/images/layer-15-walls.jpg" width="80%"><br><sub>Figure 6. One
sliced layer: every tube gets its own ring of walls, and nothing is printed inside them.</sub></p>

**First they floated.** Looking at the sliced part in Cura, Matthew saw that each tube stopped 2.5
mm short of the top and bottom skins, so its ends sat in the sparse infill. Now each tube runs from
skin to skin, with a solid foot at each end like a stalagmite and a stalactite.

<p align="center"><img src="docs/images/fig-anchor-sketch.svg" width="100%"><br><sub>Figure 7. One
tube, side section. Left: floating (0.4.0). Right: skin to skin with flared feet (0.5.0
on).</sub></p>

| Compared with cubic infill of the same weight | Top | Side | Rack |
|---|---|---|---|
| 3 mm tubes, floating | 103 | 90 | 84 |
| 3 mm tubes, skin to skin, feet | 110 | 86 | 76 |
| 0.2 mm void, 2 walls, feet | 100 | 93 | 89 |
| 0.2 mm void, 4 walls, feet | 114 | 82 | 75 |
| 0.2 mm void, 4 walls, no feet | 122 | 86 | 79 |
| 0.2 mm void, 4 walls, long 8 mm taper | 93 | 76 | 65 |
| 0.2 mm void, 6 walls, feet | 128 | 74 | 60 |

- **More walls help** (Matthew's idea: shrink the hole and add walls). From the top, 2 walls only
  match infill of the same weight; 6 walls hold 28 % more.
- **Reaching the skins is what matters.** Feet add weight but no strength per gram, even under a
  spot load. A long taper is worse: the stiff ends push more load into the shaft, which yields
  sooner.
- **A literal 0.2 mm hole does nothing in Cura 5.13,** which drops such small outlines. Walls first
  appeared at 0.6 mm. The rods here are an infill mesh with walls built round a 0.2 mm core.
- **They are slow:** 34 to 120 % more print time than the control.
- Nothing is printed inside a tube, and support never switched on inside one, even at a 30° support
  angle.

### 6.2 Skeleton triangles on a plate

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

<p align="center"><img src="docs/images/skeleton-layers.jpg" width="80%"><br><sub>Figure 8. Big
triangle "bays" with one thick diagonal rib each, rounded tips, and the 1.5 mm floor.</sub></p>

**Ribs are sized in walls.** A rib narrower than a few walls is pointless, so rib width = 2 × walls
× line width (5 walls at 0.4 mm gives a 4 mm rib). The part's own wall count is raised to match, so
ribs print as walls only.

| 60 × 60 × 12 mm plate | Weight (g) | Time (min) |
|---|---|---|
| Control: 4 walls, 15 % | 18.6 | 124 |
| Big triangles, 1.5 mm floor | 18.7 | 140 |
| Big triangles, cut through | 14.4 | 107 |
| Small 24 mm lattice, floor | 22.2 | 167 |

**Strength: not known yet.** The earlier "about 70 % as stiff" came from the faulty score and is
withdrawn. The plate has not been put through the stress calculation.

**Telling triangles where the force goes.** Triangles are excellent for a known load and poor for a
general part. So the plug-in got a way to say where the force goes. The first try (0.4.0) was a flat
arrow in the Cura scene, turned with the Rotate tool; it proved hard to aim. Since 0.5.0 you **click
the face the force pushes on**, and a red swirl, the same push marker as Matthew's Cura Stress View,
lies on that face. Neither marker is ever sliced, because Cura only sends nodes marked sliceable to
the engine. The push goes into the face; its direction in the X/Y plane turns the layout so the ribs
run along the force and the diagonals brace it, like a truss. Where whole bays do not fit at that
angle, the bays are made smaller. A top or bottom face pushes straight down and gives no direction,
so the layout stays as it is.

In real Cura a 30° arrow read back as 30.0°, a swirl placed on the left face read back as 0°, and
the pockets came out turned to match. A real mouse click on a face has not been tested yet.

### 6.3 Columns and tiers

**Idea (Matthew's refinement).** One cube split into three storeys by thin solid slabs, with a
central column that meets each slab over 25 % of the footprint instead of at a point. Each chamber
then needs only short bridges, and the thin outer walls are braced every third of the height.

| Same box as section 5 | Weight | Time | Top, same weight | Side, same weight | Rack, same weight |
|---|---|---|---|---|---|
| 20 mm ring column, 4 walls, 15 % infill | 118 | 128 | **116** | 89 | 97 |
| 3 tiers (two 0.8 mm slabs), 15 % infill | 116 | 110 | 92 | **121** | 87 |

A column helps from the top and slabs help from the side. The first versions, a cube with **no**
infill at all, have not been put through the stress calculation. An empty 40 mm shell was 40 %
lighter and a third faster than 15 % infill, but its top skin has to bridge about 37 mm. Two slabs
shrink the bridges to about 8 mm and cut the unsupported wall height to a third. By Euler's formula
that raises the walls' buckling load about nine times, which matters for tall, thin-walled boxes and
is untested.

### 6.4 Thick gyroid

**Idea (Matthew's).** Instead of many thin single-line cells, use a few big gyroid cells with thick
walls, each "wavy line" 3 to 7 layers thick: about three cells up a 100 mm block. The point is that
a reinforced strand should beat the same mass of single lines.

**How.** The gyroid sheet (where |sin x cos y + sin y cos z + sin z cos x| is below a level chosen
to fill 15 % of the volume) is built as a mesh with marching cubes and printed solid as an infill
mesh, with the part's own infill off. 20 mm cells give walls about 1.0 mm thick (about 5 layers, 2.5
lines); 30 mm cells about 1.5 mm (7 layers, 3.6 lines). The code for this is new: the Gyroid Filter
project uses the slicer's own gyroid and has no mesh generator to reuse.

| 60 mm cube, equal weight within 2 % | Time | Layer contact per g | Skin bridge |
|---|---|---|---|
| Control: Cura cubic 15 % (69.9 g, 406 min) | 100 | 100 | 0.2 mm |
| Cura gyroid 15 %, single line | 111 | 108 | 0.2 mm |
| Thick gyroid, 20 mm cells, infill speed | 123 | 105 | 9.3 mm |
| Thick gyroid, 30 mm cells, infill speed | 114 | 129 | 13.6 mm |

**Strength (20 mm cells, section 5):** 96 % of same-weight cubic from the top, 90 % from the side,
76 % racked. The 30 mm cells sit 29 % better on the layer below per gram, but have not been put
through the stress calculation. In a Box-Behnken study of printed gyroid, diamond and octet
lattices, cell size had the strongest effect on maximum force, ahead of wall thickness
([PMC12157007](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12157007/)).

### 6.5 Reinforced lines: doubled and tripled infill

**Idea.** The same thought as thick gyroid, with no new geometry: print every infill line two or
three times side by side and space the lines two or three times wider, so the weight stays the same.
In Cura that is *Infill Line Multiplier* with the density divided by the same number, because Cura's
line spacing ignores the multiplier.

<p align="center"><img src="docs/images/fig-bond.svg" width="100%"><br><sub>Figure 9. Layer-to-layer
contact area per gram. Print time change in brackets. An area, not a strength.</sub></p>

| 40 mm cube, equal weight | Weight | Time | Layer contact per g |
|---|---|---|---|
| Cubic, lines doubled | 97 | 105 | 113 |
| Cubic, lines tripled | 97 | 101 | 115 |
| Gyroid, lines doubled | 100 | 104 | 118 |

**Strength (section 5):** doubled cubic lines are level with plain cubic (95 to 102 % at the same
weight), so any gain has to come from better-bonded layers, which only a print can show.
OrcaSlicer's documentation says 2 or 3 infill lines can improve strength and print speed without
using more material ([OrcaSlicer
wiki](https://www.orcaslicer.com/wiki/print_settings/strength/strength_settings_infill.html)), and a
2023 *Polymers* study varied Cura's multiplier along with density and pattern
([PMC10302498](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10302498/)). In Cura it was not faster.

### 6.6 Thicker infill layers

**Idea.** Print the infill only every second layer, at double height. Walls and skin keep the fine
layers, and the infill takes half the trips. PrusaSlicer calls this *combine infill every n layers*
([Prusa, Infill](https://help.prusa3d.com/en/article/infill_42)); Cura calls it *Infill Layer
Thickness*.

| 40 mm cube | Weight | Time |
|---|---|---|
| Cubic, 0.4 mm infill layers | 100 | **85** |
| Cubic, lines doubled + 0.4 mm infill layers | 97 | **88** |

**A speed win, not a proven strength win.** The time saving is real slicer output. The strength has
not been put through the stress calculation, and the weakest layer join comes out 19 % smaller
unless the lines are also widened (section 6.10). Cura warns when the infill layer is more than 0.75
× the nozzle (0.3 mm for a 0.4 mm nozzle).

### 6.7 The rest of Cura's patterns

| 15 % infill, same box as section 5 | Weight | Time | Top | Side | Rack |
|---|---|---|---|---|---|
| **CONTROL: cubic** | 100 | 100 | 100 | 100 | 100 |
| Triangles | 99 | 102 | 161 | 96 | 86 |
| Tri-hexagon | 100 | 97 | 164 | 96 | 86 |
| Grid | 100 | 100 | 163 | 71 | 92 |
| Quarter cubic | 100 | 102 | 101 | 99 | 108 |
| Octet | 100 | 101 | 99 | 95 | 106 |
| Gyroid | 101 | 110 | 108 | 98 | 84 |

Grid is as good as triangles from the top but poor from the side, because nothing braces its
squares. Two more patterns were only weighed and timed, in a 40 mm cube: cubic subdivision saves 7 %
weight and time, and lightning saves 35 % weight and 22 % time but only holds up the top skin.

### 6.8 A hollow sphere with a tower

**Idea (Matthew's).** A big hollow sphere inside the part, its own walls acting as a shell, a small
tower up the middle to hold its roof, and infill round it.

The first tower stopped at the sphere's wall, which itself floats in the infill. In section 5 the
tower runs to both skins and four solid arms tie the shell to the walls.

| Compared with cubic infill of the same weight | Top | Side | Rack |
|---|---|---|---|
| Hollow sphere, tower and arms | 104 | 93 | 88 |

**Verdict.** Not worth it: 14 % more weight and 31 % more time than the control for no all-round
gain. If a void is wanted, a teardrop roof needs no tower.

### 6.9 Rebar

**Idea (Matthew's).** Two or three solid bars 3 mm wide and 2 mm tall (wide side flat), every 20 mm
up, alternating X and Y, floating on the sparse infill. They act as rebar one way and as pillars the
other, with a small recess into the walls to keep them engaged.

"Recessed" bars run into the walls, so the inner walls wrap round each end. That is expensive: Cura
puts four skin layers above and below every bar, and three bars per layer added 16 % weight and 36 %
time in a 60 mm cube. "Plain" bars only replace infill, from wall to wall.

| Compared with cubic infill of the same weight | Top | Side | Rack |
|---|---|---|---|
| Plain bars, wall to wall | 90 | **110** | 87 |

**Verdict.** Bars do for side loads what tubes do for top loads. Recessed bars have not been put
through the stress calculation. Holding cracked infill together, where rebar might really help, is
not in it either.

### 6.10 Staggered thick infill

> This section uses its own measure, the area holding the weakest layer join together. It is not the
> old strength score, but it is not the stress calculation either.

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

<p align="center"><img src="docs/images/fig-stagger.svg" width="100%"><br><sub>Figure 10. Thick,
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

- **The stagger gives the biggest gain in this measure:** about 50 to 60 % more area holding the
  weakest plane at the same weight. The gain depends heavily on how weak a layer join really is (r),
  which is why the r 0.3 column is so much bigger. Only a Z-direction pull test can say.
- **A caution for section 6.6:** plain 0.4 mm infill layers made the weakest plane **19 % weaker**.
  Consecutive thick infill layers overlap each other less, and the plane where wall and infill joins
  coincide gets weaker. Wide 0.8 mm lines put that back (102 %). So thicker infill layers are a
  speed win that needs wide lines to stay level.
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
uppermost* layers being laid in alternating bead heights, and its claims 1 and 2 halve a bead's flow
or double its feed rate. So the shift can instead *fade in and out*: the first and last infill
layers sit at normal height, and the offset grows by a small step per infill layer until it reaches
half a wall layer. With a 4-layer fade on 0.15 mm layers the infill beads step from 0.300 mm to
0.281 or 0.319 mm (about 6 %), never doubled or halved, and the part's bottom and top are ordinary
layers. The fixed stagger instead needs one 0.525 mm bead.

The score needed one fix for this: a crack can step across joins that are almost level, so bead ends
within 0.04 mm of a plane now count as meeting there. A tiny offset is not counted as a stagger.
(The fixed-stagger numbers above did not change.) With that rule:

- A **4-layer fade** gave the same +60 % as the fixed stagger. In both, the weakest plane is the
  join between the bottom skin and the first infill, which the stagger never touches.
- A **10-layer fade** keeps +60 % in the middle, but its slow ramp leaves about 3 mm at each end
  where the offset is too small to count, and there it is only level with unstaggered wide infill
  (104 %). Parts break at their weakest plane, so a short fade is better.

This is a reading of claim wording, not a legal opinion. Courts can treat a close variant that works
the same way as equivalent, ADDMAN has four US applications still pending, and the European
application's claim 1 (beads that overlap in a shear plane) would cover any stagger, faded or not,
if it were granted as filed. Ask a patent attorney before relying on it.

So plain thick and wide infill uses features slicers have had for over a decade. The stagger is the
part closest to ADDMAN's idea. Publishing it as research is what this paper does; a tool that prints
it should be treated like Shift-LoK (not offered for use in the US without permission) and checked
with a patent attorney first.

### 6.11 Filleted inside corners

**Idea (Matthew's).** Fillet the inside corners of boxy shapes, with extra material where three
square corners meet.

<p align="center"><img src="docs/images/fig-fillets.svg" width="100%"><br><sub>Figure 11. Open box,
40 × 40 × 30 mm. Above the black line beats making the walls thicker by the same weight.</sub></p>

**In an open box, fillet the upright corners.** A 40 × 40 × 30 mm open-topped box, solid 1.6 mm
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

**In a closed, infilled box they hardly pay.** Same control as section 5, fillets added solid behind
the walls. "Twist" turns the top; "corner" presses an 8 mm square down on one top corner.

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

## 7. What to print first

Seven prints would turn these calculations into evidence. Use the same printer, filament and day for
every specimen, and print at least three of each.

1. **The results table's own test, 40 × 40 × 30 mm, squashed from the top and from the side:** cubic
   15 %, cubic 20 %, triangles 15 %, triangles 15 % + 3 outer walls, octet 15 % (to settle the
   disagreement with Kamer) and 0.2 mm void rods with 4 walls.
2. **Compression cubes, 40 mm:** cubic 15 % against doubled lines + 0.4 mm layers against thick
   gyroid (30 mm cells). Crush them flat and record the peak load and the load at 5 % strain.
3. **Layer-split bars, 20 × 20 × 100 mm, printed standing up:** the same three plus staggered wide
   infill on 0.15 mm layers, pulled apart along Z. This is where layer contact and the stagger
   should show.
4. **Three-point bend plates, 60 × 60 × 12 mm:** plain 4 walls / 15 % against big triangles with a
   floor, with the force face set both along the span and across it.
5. **Thin-walled box, 40 mm, 2 walls:** one tier against three tiers, squashed until the walls
   buckle.
6. **Open boxes, 40 × 40 × 30 mm:** sharp corners, 5 mm upright fillets, 5 mm wall-to-floor fillets,
   and 2.0 mm walls, filled or spread until a wall or the floor join lets go.
7. **Rebar beams, 20 × 20 × 120 mm:** plain against recessed bars along the length, in three-point
   bend past the first crack.

Weigh every part and time every print, so the results are per gram and per minute like everything
above.

## 8. What this paper cannot tell you

- **No part was printed or broken.** Strength is calculated from the G-code.
- **The stress calculation assumes perfectly fused beads** and stops at first yield. Layer
  splitting, weak line crossings and crushing after yield are not in it.
- **Skeleton plates, empty shells, recessed rebar, 30 mm gyroid cells and thicker infill layers have
  no valid strength figure yet.** Their old ones are withdrawn.
- **Creep, impact and stress at sharp corners** are not covered.
- **One printer profile, one material model.** Ender-3 defaults, PLA density, 0.4 mm nozzle, 0.2 mm
  layers. Faster machines with real acceleration settings could reorder the time results.
- **Small parts.** 40 to 60 mm cubes and a 60 mm plate. Cell-size and edge effects change with part
  size.
- **Cura's own Slice button** with these meshes was not run inside the app; the command-line engine
  stood in with the same resolved settings.
- **Some sources are secondhand** (the CNC Kitchen result via a forum post). They are marked as such
  where used.

## 9. Defensive publication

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
   in Z by a fraction of a wall layer (for example half), so infill layer joins sit inside wall
   beads and every wall join is crossed by a solid infill bead, made by moving each infill block to
   the end of its layer and raising it, with the first and last infill layers left unshifted to meet
   the skins, optionally with infill lines wider than the nozzle at the same infill weight; and
   scoring it by a weakest-plane measure (area crossed by solid beads plus a fraction of the area
   that only touches, per horizontal plane). The shift may also fade in over the first few infill
   layers and out over the last few, a small fixed step per infill layer, so the first and last
   infill layers are unshifted and no bead differs in height from the one below by more than the
   step.
10. Hidden tubes or rods that run from the bottom skin to the top skin, their ends set from the
    slicer's own skin thickness under the whole footprint, with solid flared feet added as a
    separate solid infill mesh clipped to the part (first published in version 0.1.3).
11. Upright rods made as an infill mesh of concentric walls round a core too small for the slicer to
    keep as a hole (0.2 mm here), with the wall count set per rod (first published in version
    0.1.5).
12. Picking the load direction for item 3 by clicking the face the force pushes on, marked by a
    non-printing swirl whose own normal gives the direction (first published in version 0.1.3).
13. Scoring internal geometries by turning the slicer's G-code beads into a voxel finite-element
    model and comparing each with plain infill of the same weight (first published in version
    0.1.5).
14. Solid fillets or gussets added by the slicer behind the walls of a part, along its inside edges
    or only where three faces meet, as an infill mesh worked out from the space inside the walls and
    skins (first published in version 0.1.7).

## 10. Sources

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
- Bowyer's beam test figures: <https://reprapltd.com/?p=2481>
- Suteja, infill parameters and compressive strength-to-mass ratio of PLA:
  <https://ir.uitm.edu.my/89516/1/89516.pdf>
- Kamer, infill pattern and compression axis:
  <https://www.degruyterbrill.com/document/doi/10.1515/mt-2024-0037/pdf?lang=de>
- Plate-nanolattices at the theoretical limit, *Nature Communications* 2020:
  <https://www.nature.com/articles/s41467-020-15434-2>

## Appendix A: rerun the benches

Every number in this paper came from the scripts in [archive/bench-scripts](archive/bench-scripts/)
and is stored raw in [archive/bench](archive/bench/). The other charts are drawn from that data by
[tools/figures.py](tools/figures.py), which stamps the old ones as wrong.

The strength figures come from [archive/bench-scripts/fea](archive/bench-scripts/fea/):
`bench_league.py` slices and solves, `league_figs.py` draws Figures 1, 4 and 5, and `wrong_right.py`
scores the same slices both ways for Figure 2. It needs gcc.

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

## Appendix C: the old, wrong strength scores

> **WRONG: do not use these strength numbers.** They are kept so that anyone who read versions 0.1.0
> to 0.1.4 can see exactly what was claimed. Section 2 explains the fault. The weights and times in
> these tables are still right; every stiffness, squash, side, bend, racking, "weakest core layer"
> and "per gram" strength column is not. Every chart carries a red stamp.

### C.1 How the old scores worked

| Old score | What it did | Why it was wrong |
|---|---|---|
| Squash | layers as springs in series, each as stiff as its area of plastic | a leaning infill line counted the same as an upright wall |
| Side, flat bend, beam bend | section stiffness summed from where plastic is | same |
| Racking, in-plane bend | 2-D finite elements on a density map, stiffness = fill | same: 15 % fill counted as 15 % of solid stiffness |
| Weakest core layer | smallest plastic area of any layer inside the walls | same |
| "Per gram" | score divided by the whole part's weight | for the reasons above, close to 100 for nearly everything |

### C.2 The old map and ranking

<p align="center"><img src="docs/images/fig-map.svg" width="100%"><br><sub>Figure C1. WRONG. This
was Figure 1 in earlier versions: print time against the old stiffness per gram. The flat line of
dots at 100 is the fault showing itself.</sub></p>

| Rank | Idea | Weight | Time | What it buys (proxy) | Worth a print test? |
|---|---|---|---|---|---|
| 1 | Staggered wide infill, faded over 4 layers (0.8 × 0.3 mm on 0.15 mm layers) | 99 | 75* | weakest layer plane +60 % | **Yes, first** |
| 2 | Doubled lines + 0.4 mm infill layers | 97 | 88 | same stiffness, +22 % layer contact | **Yes** |
| 2b | 0.4 mm infill layers alone | 100 | 85 | same stiffness; weakest layer plane −19 % | Only with wide lines |
| 3 | Thick gyroid, 30 mm cells | 102 | 114 | same stiffness, +29 % layer contact | **Yes** |
| 4 | Doubled or tripled lines | 97 | 101 to 105 | +13 to 18 % layer contact | Yes |
| 5 | Cubic subdivision | 93 | 93 | same per gram | Yes, cheap |
| 6 | Tiers with a 25 % ring column | 123 | 134 | 9× buckling margin (calculated) | Yes, for thin-walled boxes |
| 7 | Skeleton triangles aimed with the force face | ~100 | ~112 | untested in this orientation | Yes, with a known load |
| 7b | Anchored tubes with flared feet | 147 | 194 | weakest core layer +84 %, but 20 % infill does more per gram | Only against buckling or cracks |
| 8 | Rebar, recessed | 116 | 136 | crack bridging (unscored) | Maybe |
| 9 | Pillars, spheres, through-cut plates | various | various | below infill per gram | Only for looks or weight |

\* Engine estimate; wide beads may need slower infill on a stock hotend (section 6.10).

### C.3 Tubes

A new measure goes with it: the **weakest core layer**, the smallest plastic area of any layer
inside the walls and between the skins. Under compression, that layer goes first.

<p align="center"><img src="docs/images/fig-anchor.svg" width="100%"><br><sub>Figure C2. WRONG. The
40 × 40 × 30 mm box, 2 walls, 10 % cubic: floating tubes, anchored tubes, anchored with 2 mm feet,
and plain 20 % infill at about the same weight.</sub></p>

| 40 × 40 × 30 mm box | Weight | Time | Weakest core layer | Per gram | Skin-to-skin columns |
|---|---|---|---|---|---|
| Plain 10 % | 13.0 g | 88 min | 146 mm² | 100 | none |
| Floating tubes (0.4.0) | 129 | 172 | 100 | **78** | none |
| Anchored tubes | 133 | 181 | 161 | 121 | 10 mm² |
| Anchored + 2 mm feet | 147 | 194 | 184 | 125 | 150 mm² |
| Plain 20 % | 140 | 127 | 201 | **143** | none |

The first study's other rows (60° cones, support at 30°, tubes as an infill mesh) were floating too,
so they were re-run anchored with feet. Nothing is printed inside any tube, at mid-height or inside
the feet, and support never switches on inside them:

| Same box, re-run anchored | Filament | Time | Weakest core layer | Per gram |
|---|---|---|---|---|
| Voids, 45° cones (floating → anchored) | +29 % → +47 % | 172 → 194 | 100 → 184 | 78 → 125 |
| Voids, 60° cones, anchored | +46 % | 192 | 184 | 126 |
| Infill-mesh tubes (floating → anchored) | +20 % → +40 % | 140 → 162 | 100 → 166 | 83 → 119 |

On the 60 × 60 × 12 mm plate the floating planner fit no tubes at all; 36 anchored tubes lifted the
weakest core layer by 59 % (84 % with feet), and plain 20 % infill by 101 %.

**Old verdict (wrong).** Anchoring is the right fix: a floating tube is 22 % worse per gram than
doing nothing, because the weakest layer stays where it was. But even anchored, the tubes lose to
simply turning the infill up: about the same weight, less strength in every proxy here, and 35 %
more time, because every tube wall prints at wall speed. What the proxies cannot see is where tubes
could still win: a continuous wall shell resists buckling and crack growth better than infill
joints, and the feet stiffen the skin locally. Bowyer's post reports a stress-zone improvement that
I have not reproduced.

### C.4 Skeleton plates

**Measured** (60 × 60 × 12 mm plate, cubic infill, every rib and the control sharing the same wall
count):

<p align="center"><img src="docs/images/fig-plate.svg" width="100%"><br><sub>Figure C3. WRONG.
Skeleton plates against a plain 4 wall / 15 % plate. Racking is in-plane shear stiffness.</sub></p>

| Variant | Weight (g) | Time (min) | Flat bend | Racking | In-plane bend |
|---|---|---|---|---|---|
| Control: 4 walls, 15 % | 18.6 | 124 | 100 | 100 | 100 |
| Big triangles, 1.5 mm floor | 18.7 | 140 | 68 | 72 | 68 |
| Big triangles, cut through | 14.4 | 107 | 39 | 24 | 3 |
| Small 24 mm lattice, floor | 22.2 | 167 | 103 | 100 | 100 |

The 3 % in-plane bend of the cut-through plate is partly local: the load lands over an open pocket.

**Old verdict (wrong).** At equal weight the floored skeleton is about 70 % as stiff and 12 %
slower. On a thin plate it does not save plastic against plain infill; it moves it from infill into
solid ribs, and walls print slower than infill. It should pay off against high infill, solid parts
and known in-plane loads (section 6.2), none of which were tested here.

| Ribs and walls | Weight vs same-wall control | Time | Flat | Racking | In-plane bend |
|---|---|---|---|---|---|
| 4 walls (3.2 mm rib) | 101 | 112 | 68 | 72 | 68 |
| 5 walls (4.0 mm rib) | 111 | 121 | 77 | 79 | 73 |
| 6 walls (4.8 mm rib) | 115 | 127 | 85 | 84 | 76 |

**Old verdict (wrong).** Wider ribs close the gap with plain infill, but only by adding plastic and
time faster than they add stiffness.

| Lattice (infill 0 %, 1.5 mm floor) | Pockets | Weight | Time | Flat | Racking | In-plane bend |
|---|---|---|---|---|---|---|
| 24 mm, 5-wall ribs | 6 | 109 | 123 | 101 | 76 | 73 |
| 24 mm, 6-wall ribs | 6 | 121 | 135 | 108 | 80 | 78 |
| 24 mm, 8-wall ribs | 6 | 140 | 156 | 120 | 90 | 91 |
| 16 mm, 5-wall ribs | 21 | 140 | 168 | 117 | 100 | 96 |
| 24 mm, 5-wall ribs, cut through | 6 | 105 | 118 | 87 | 57 | 60 |

**Old verdict (wrong).** Per gram every row is below the 4 wall / 15 % control (flat 83 to 92 %,
racking 54 to 71 %). Only the 16 mm lattice matches the control's racking, at 40 % more weight and
68 % more time.

### C.5 Pillars and tiers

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

<p align="center"><img src="docs/images/fig-cubes.svg" width="100%"><br><sub>Figure C4. WRONG.
Shells, columns and tiers in a 40 mm cube, against 15 % infill.</sub></p>

| 40 mm cube, 0 % infill | Weight | Time | Squash | Side | Squash per g | Wall buckling margin |
|---|---|---|---|---|---|---|
| 20 mm column (25 %), solid | 138 | 128 | 144 | 90 | 104 | 1× |
| 20 mm column, 4 mm walled ring | 109 | 123 | 111 | 89 | 102 | 1× |
| Same ring, 3 tiers (two 1.2 mm slabs) | 123 | 134 | 116 | 92 | 94 | 9× |
| Solid column, 3 tiers | 150 | 138 | 150 | 94 | 100 | 9× |

*Wall buckling margin* is geometry only: the unsupported wall height drops from 40 to about 13 mm,
and Euler buckling load goes as one over height squared.

**Old verdict (wrong).** A 25 % column is heavy and only level with infill per gram. Tiers cost
about 12 % weight and 9 % time and add little in the proxies. They shrink the bridges to about 8 mm
and, if the estimate holds, make the walls far harder to buckle, which is the real case for them and
is untested.

### C.6 Thick gyroid, reinforced lines and thicker layers

| 60 mm cube, equal weight within 2 % | Time | Squash | Side | Layer contact per g | Skin bridge |
|---|---|---|---|---|---|
| Control: Cura cubic 15 % (69.9 g, 406 min) | 100 | 100 | 100 | 100 | 0.2 mm |
| Cura gyroid 15 %, single line | 111 | 101 | 102 | 108 | 0.2 mm |
| Thick gyroid, 20 mm cells, infill speed | 123 | 100 | 97 | 105 | 9.3 mm |
| Thick gyroid, 30 mm cells, infill speed | 114 | 101 | 101 | 129 | 13.6 mm |
| (either, printed at wall speed) | 138 to 146 | | | | |

| 40 mm cube, equal weight | Weight | Time | Squash per g | Side per g | Layer contact per g |
|---|---|---|---|---|---|
| Cubic, lines doubled | 97 | 105 | 99 | 102 | 113 |
| Cubic, lines tripled | 97 | 101 | 99 | 101 | 115 |
| Gyroid, lines doubled | 100 | 104 | 100 | 101 | 118 |

| 40 mm cube | Weight | Time | Squash per g | Side per g |
|---|---|---|---|---|
| Cubic, 0.4 mm infill layers | 100 | **85** | 100 | 100 |
| Cubic, lines doubled + 0.4 mm infill layers | 97 | **88** | 100 | 102 |

On the 60 mm cube the combination was 97 % weight, 88 % time and 122 % layer contact per gram.

### C.7 Patterns

<p align="center"><img src="docs/images/fig-infills.svg" width="100%"><br><sub>Figure C5. WRONG.
Cura's patterns, the two setting tricks and the hollow sphere, all at 15 % in a 40 mm
cube.</sub></p>

| 40 mm cube, 15 % | Weight | Time | Squash per g | Layer contact per g |
|---|---|---|---|---|
| Gyroid | 101 | 107 | 100 | 108 |
| Cubic subdivision (adaptive) | 93 | 93 | 99 | 104 |
| Octet | 100 | 100 | 100 | 99 |
| Quarter cubic | 100 | 101 | 100 | 99 |
| Lightning | 65 | 78 | 91 | 56 |

**Old verdict (wrong).** Octet and quarter cubic behave like cubic. Cubic subdivision saves 7 %
plastic and time at about the same stiffness per gram, because it thins the infill far from the
walls. Lightning only holds up the top skin.

### C.8 Hollow sphere

| 40 mm cube, 26 mm void | Weight | Time | Squash per g | Side per g | Roof flatter than 45°, unsupported |
|---|---|---|---|---|---|
| Hollow sphere | 106 | 116 | 101 | 97 | 18.4 mm |
| Same + 6 mm tower | 109 | 120 | 101 | 94 | 6.2 mm ring |
| Teardrop void (45° roof), no tower | 107 | 116 | 101 | 96 | 4.8 mm cap |

The tower here had the same fault as the first tubes: it stopped at the sphere's wall, which itself
sits in the infill. Re-run with the tower carried on to both skins with 45° feet:

| 40 mm cube | Weight | Time | Weakest core layer | Per gram |
|---|---|---|---|---|
| Sphere, floating shell | 106 | 116 | 100 | 94 |
| Sphere + tower (stops at the sphere) | 109 | 120 | 100 | 92 |
| Sphere + tower to the skins | 112 | 124 | 113 | 100 |
| Sphere + tower to the skins + 4 arms to the walls | 113 | 126 | 113 | 100 |
| Teardrop, floating shell | 107 | 116 | 100 | 94 |
| Teardrop + tower to the skins | 113 | 125 | 113 | 100 |

The arms are four 4 × 3 mm solid bars from the sphere's equator to the walls, so the shell is held
sideways as well as top and bottom. They cost 1 % and change no proxy; a sideways shove on the shell
is what they are for, and the proxies cannot see it.

**Old verdict (wrong).** No gain: the sphere's own walls cost more than the infill they replace.
Tethering it (tower to the skins, arms to the walls) makes it break even, no more. If a void is
wanted, a teardrop roof needs no tower. None of the other studies had a floating part: the skeleton
ribs, the pillar, the tier column and the thick gyroid all run into the skins, and the rebar was
meant to rest on the infill.

### C.9 Rebar

<p align="center"><img src="docs/images/fig-rebar.svg" width="100%"><br><sub>Figure C6. WRONG. Rebar
in a 60 mm cube. Beam bending is the cube as a beam along X, loaded from above, which is where rebar
should help.</sub></p>

| 60 mm cube | Weight | Time | Bend X per g | Bend Y per g | Layer contact per g |
|---|---|---|---|---|---|
| 3 bars per layer, recessed | 116 | 136 | 99 | 100 | 122 |
| 2 bars per layer, recessed | 111 | 124 | 100 | 99 | 115 |
| 3 plain bars | 105 | 110 | 98 | 99 | 107 |
| 3 recessed bars + fast strong infill | 114 | 126 | 101 | 102 | 145 |

**Old verdict (wrong).** The recess is expensive: Cura wraps every bar in walls and puts four skin
layers above and below it, so the bars cost about three times their own plastic. Bending stiffness
rises only as fast as the weight. Where rebar might really help is in holding sparse infill together
across a crack or a weak joint, which these proxies cannot see.
