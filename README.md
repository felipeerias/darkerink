# darkerink
Physically grounded ink and watercolour simulation on paper.

The [research baseline](studies/reference/research-baseline.md) summarises the measured brush, ink, wash, colour and paper comparisons, including the cases the CPU model misses. It also gives the commands for reproducing a painting and checking its physical and spatial checkpoints.

The [physical evaluation bench](reference/benchmarks/README.md) replays controlled watercolour and ink cases and compares their wet and dry fields. Its [material evidence](studies/reference/evaluation-foundation.md) and numerical controls supply the quality references for future performance work.

*Copper in the Current* follows a giant Pacific octopus through broken bands of violet, jade and amber. The mantle, curling arms and reflections are painted with a single model of a loaded round brush. [Watch the film](reference/gallery/copper-in-the-current.mp4) · [Open the dry watercolour](reference/gallery/copper-in-the-current.png) · [References and replay](reference/gallery/README.md#copper-in-the-current)

*After the Rain* paints a single coral hibiscus in flowing washes. Pale folds open around a carmine throat, and a few touches of gold pick out the pollen. [Watch the painting](reference/gallery/after-the-rain.mp4) · [View the dry watercolour](reference/gallery/after-the-rain.png) · [Flower references and replay](reference/gallery/README.md#after-the-rain)

*The Last Pool* follows a grey heron in a saltmarsh at low tide. Sky washes mingle over the water, then the hills, banks and reeds take shape. [Watch the landscape develop](reference/gallery/the-last-pool.mp4) · [View the dry painting in HD](reference/gallery/the-last-pool.png)

*Switchwater* layers seven fluid washes and eight slower-flowing foreground strokes on generated cold-pressed paper at 0.5 µm RMS. The blue and vermilion zigzags cross with the same brush. [Watch the painting](reference/gallery/switchwater.mp4) · [View the dry painting in HD](reference/gallery/switchwater.png)

Five brush strokes lay down three watercolour gradients on subtly textured paper. A single large drop of clear water spreads across the dry rose–violet edge. [Watch the gradient study](reference/gallery/gradients-and-water.mp4) · [View the dry sheet in full HD](reference/gallery/gradients-and-water.png)

A blue and yellow wet-on-wet crossing compares identical brush doses on flat and textured white paper. The controls show each dry pigment pattern on both backgrounds. [Crossed strokes](reference/gallery/crossed-strokes.png) · [Watch the two sheets](reference/gallery/crossed-strokes.mp4) · [Paper appearance control](reference/gallery/crossed-strokes-controls.png)

The same crossing on four tooth heights at three surface flow settings shows how the dry colour changes as water redistributes pigment. [Tooth and paint flow grid](reference/gallery/tooth-fluidity.png) · [Magnified crossings](reference/gallery/tooth-fluidity-detail.png)

A finer grid explores the region around 0.75 µm tooth and 0.25× surface flow. [Sixteen dry crossings](reference/gallery/tooth-fluidity-fine.png) · [Magnified crossings](reference/gallery/tooth-fluidity-fine-detail.png)

At the same RMS tooth height, broader ridges give a smoother blue wash. [Side-by-side strokes](reference/gallery/paper-relief-audit.png) · [Solver checks and measured artist papers](reference/paper-relief-audit.md)

Mixed and directional fibres give gentle slopes at the same tooth heights. Compare both with the earlier tooth and the grain of a scanned cold-pressed sheet. [Sixteen crossed strokes](reference/gallery/fibre-grain-strokes.png) · [Paper topographies](reference/gallery/fibre-grain-relief.png) · [Measurements and replay](reference/fibre-grain.md)

Surface relief can now collect water and pigment in paper valleys. A controlled comparison and a two-stroke scene show how the same height map affects a wash and a partially depleted brush. [Paper-tooth comparison](reference/paper-tooth.md) · [Brush movie](reference/gallery/paper-tooth.mp4)

Watch carbon ink, ultramarine and permanent carmin follow the same stroke, or follow the individual brush gestures that paint two circling koi. [Three strokes, one gesture](reference/gallery/three-materials.mp4) · [The Quiet Turn](reference/gallery/the-quiet-turn.mp4) · [Final koi painting](reference/gallery/the-quiet-turn.png)

The [v1 painting reference and scope](reference/painting-v1.md) brings finite brush strokes, surface and pore water, mobile and retained colourants, rewetting, lifting and spectral colour onto one sheet. Run the [example scene](reference/scenes/flowering-branch.json) from the repository root.

```sh
python3 -m reference.painting reference/scenes/flowering-branch.json --out /tmp/darkerink-branch --fields
```

The [reference gallery](reference/gallery/README.md) includes the flowering-branch film and field plots, a watercolour rim and prewetting comparison, a thermal print, Japanese ink strips and finite drops on three Xuan papers. Each case links to its inputs, comparison and replay.

The [CPU reference simulation](reference/README.md) advances water and dissolved dye through a
paper strip. Run `python3 -m reference.liu --catalogue-capacity --power 8` to
compare height and retained mass with Liu’s filter-paper experiment, or
`python3 -m reference.rath` to compare the water held in individual sections
of a cellulose pad with published measurements. Run
`python3 -m reference.rath_curves` to predict uptake directly from the
published pressure and permeability curves. The [Whatman Grade 1 comparison](reference/whatman-grade1.md)
tests the same approach on another material and scores predicted water profiles
at three later times. Run `python3 -m reference.whatman`.

Run `python3 -m reference.paired_dye` to compare water and dye in the same
10 mm cuts on nitrocellulose and glass fibre. A second experiment on prewetted
nitrocellulose tests the speed and width of a moving dye gradient. Run
`python3 -m reference.saturated_dye`. [Cut-strip results](reference/paired-dye.md) · [Prewetted-strip results](reference/saturated-dye.md)

The finite-dose reference accounts for water on the surface, water in the sheet
and dissolved dye in a printed line. Run `python3 -m reference.printed_line`
for maximum wet and dye widths and `python3 -m reference.print_water` for
water width and centre moisture at known times. A separate reservoir benchmark
tests when the inlet runs dry. [Printed lines](reference/printed-line.md) · [Finite reservoir](reference/finite-reservoir.md)

The moving-nozzle reference tests water flow along a printed line as well as across it. Two measurements on the same printing paper also test delayed fibre uptake and evaporation. [Moving print](reference/planar-line.md) · [Fibre exchange and drying](reference/print-mechanisms.md)

A deposition comparison tests the nozzle footprint against peak moisture. Complete moving prints then test two published hydraulic parameter sets against the peak, wet end and transverse width together. The larger hydraulic scale shortens the low-dose wet region but spreads the line too far across the paper. [Deposition comparison](reference/deposition-contact.md) · [Complete hydraulic prints](reference/hydraulic-prints.md)

A separate NMR benchmark tests how long a cellulose sheet takes to swell after
water reaches it. Run `python3 -m reference.swelling`. [Measured wetting and thickness change](reference/swelling.md)

The [reference knowledge base](studies/reference/README.md) indexes twelve
literature-based studies, their reproducible comparisons, and the limits of
the available measurements. Use it alongside the [project brief](PROJECT_BRIEF.md)
when choosing the first simulation regime.

The [Japanese ink-strip study](studies/japanese-ink-strip/README.md) contains
the first reproducible image measurements, a simulated strip, and a comparison
with published calligraphy-paper observations.

## Sources and licences

Project code and fitted model parameters use the [Mozilla Public License 2.0](LICENSE). The [CIE-based display integration weights](reference/paint-d65-weights.csv) have their own CC BY-SA 4.0 attribution. The [KanjiVG stroke data and derived poem media](reference/data/torinaku/README.md) use CC BY-SA 3.0. The [Terschelling relief crop](studies/reference/appearance/terschelling-relative-height.txt) includes Nanyang Technological University's permission notice, which also accompanies images that include the crop. The [measured brush-turn data](studies/reference/brush-turns/README.md) derive from Karimov et al. under CC BY 4.0. Individual study reports credit the primary measurements, distinguish adaptations and link the upstream originals for replay. Publisher PDFs stay external.
