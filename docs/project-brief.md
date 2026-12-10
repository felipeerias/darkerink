# Ink and watercolour on paper — project brief

**Handoff edition:** 1.2

**Updated:** 10 December 2026

**Project licence:** MPL 2.0

**Companion document:** [research/literature-review.md](../research/literature-review.md)

The [December research baseline](../research/baseline.md) records the latest measured comparisons, the CPU replay and the boundaries of the current simulation.

## Purpose and reading order

Develop a reusable web library for physically grounded ink and watercolour simulation on paper. Investigate the design and implementation space, develop an accuracy-oriented reference, then build a much more efficient implementation through continuous comparison with that reference. A separate web application will showcase the library through an attractive and useful interface.

Read this brief first for the agreed goals and broad project direction. Then read the research dossier for supporting evidence, candidate models, implementation examples, proposed experiments, and the selective PDF reading queue. Together, the two documents are a self-contained starting point for Codex; the original conversation and earlier drafts are not needed.

**The agreed order is to investigate the twelve published cases before implementing the library.** The detailed implementation plan, milestones, and acceptance criteria remain open. Record subsequent decisions in the repository as they are made.

## Current handoff status

The next implementation phase depends on an art-independent evaluation bench for watercolour and Japanese ink. Use multiple physical cases, retain experimental residuals and independently verified limits, and compare candidate software at matched physical times before judging performance. The gallery establishes possible applications and aesthetic directions. Its paintings do not set material coefficients or acceptance thresholds. [Evaluation scope](../research/evaluation-foundation.md) · [CPU bench and replay](../benchmarks/README.md)

The first integrated [painting reference and scope report](../reference/painting-v1.md) combines timed brush input, finite drops, surface and pore water, mobile and retained paints, wet mixing, dry glaze order, lifting and spectral appearance. The [versioned scene](../examples/flowering_branch/flowering-branch.json) is backed by cell fields and reproducible mass observations. New strip, drop, wash, mixture and drawing comparisons identify where the model transfers and where simpler baselines still win.

The painting reference also accepts a measured or generated paper height map. Paired washes isolate how the height affects surface pooling and the resulting distribution of dry pigment. [Paper-tooth benchmark](../reference/paper/paper-tooth.md)

The [CPU reference gallery](../examples/README.md) links the coupled thermal print, end-to-end Japanese ink strips, three finite-dose Xuan stains and a two-formulation rewetting comparison. Finite-drop area transfers reasonably across the two reserved papers. The reference still predicts a much shorter dark mark than observed for diluted Japanese ink. This discrepancy is a priority for further material modelling. Use the reports' declared calibration and evaluation splits when comparing future implementations.

The initial literature pass is complete and included in the dossier. The first material pair and comparison come from the published study below. Targeted reading, equation selection, and validation design continue.

The first strip-image measurement tool and a homogeneous capillary baseline are available. The baseline comparison identifies effects that a material reference still needs to explain. The dossier identifies missing material data and unresolved transport and coupling laws. [Strip study results and replay](../research/studies/japanese-ink-strip/README.md)

The [reference knowledge base](../research/studies/README.md) records the results of the twelve follow-up studies, the accessible subset of each experiment, and the implications for implementation. Read its evidence limits before using a fitted quantity as a material parameter.

The [CPU reference component](../reference/cases/README.md) now simulates water uptake in supplied strips. A steeper saturation-dependent transport law improves retained-mass predictions on two reserved filter-paper widths and reproduces more of the measured water distribution on a separate cellulose pad. On the latter, a hydraulic law with one rate fitted at two times predicts the reserved profile with 0.072 saturation RMSE. On [Whatman Grade 1](../reference/cases/strips/whatman-grade1.md), the early measurements select a quadratic law from the same three candidate powers. It predicts the 9- and 11-minute observations with 0.081 saturation RMSE. The materials need separate calibrations.

The reference now transports dissolved dye with the water. The first coupled comparison uses published water and extracted dye measurements from the same cuts on nitrocellulose and glass fibre. A second comparison on prewetted nitrocellulose measures the position and width of a moving dye gradient. Modelling particulate soot on Japanese paper still requires evidence for capture, release and the optical appearance of the dried deposit. [Cut-strip comparison](../reference/cases/strips/paired-dye.md) · [Prewetted-strip comparison](../reference/cases/strips/saturated-dye.md)

The finite-dose line component conserves the applied water and dye when a print exceeds sheet capacity. On treated printing paper, a steep mobility law and reversible retention give wet-width RMSE below 0.05 mm on two reserved speed settings. Dye-width RMSE rises from 0.10 to 0.16 mm as the grid and time steps are refined with coefficients fixed. A separate timed water experiment finds the predicted centre moisture about twice the measured value at 125 s. A finite-reservoir test on nitrocellulose also finds too much late front advance. Both comparisons expose where a plausible final footprint still leaves the underlying water dynamics unresolved. [Finite line](../reference/cases/printing/printed-line.md) · [Well depletion](../reference/cases/strips/finite-reservoir.md)

Follow-up printing-paper cases now test fibre storage, evaporative cooling and motion along the page. The measured water front reaches 38.94 mm along a 30 mm print path in the highest-dose run. This provides a direct benchmark for a moving nozzle and two-dimensional flow. [Water storage and drying](../reference/cases/printing/print-mechanisms.md) · [Planar reference](../reference/cases/printing/planar-line.md)

The printed-line reference now tests three source geometries against the measured peak moisture and wet end at the same droplet rate. An inverse calculation checks how much flow is needed to keep the authors’ inferred 0.25 mm contact wet. [Source and hydraulic comparisons](../reference/cases/printing/deposition-contact.md)

Complete 30 mm prints now test the published paper hydraulics against peak moisture, transverse width, downstream wet end and longitudinal moisture profiles. The larger published scale shortens the wet end at low dose and gives a slow print several times too wide. An independent continuous-source calculation checks the near-nozzle peaks, where a coarse transient calculation gave misleading agreement. [Complete moving-print results](../reference/cases/printing/hydraulic-prints.md)

A depth-resolved NMR experiment on a different cellulose sheet distinguishes penetration from structural swelling. Water crossed the thickness in about 65 ms and swelling continued for about 30 s. A separate reference calculation tests the measured thickness response. [NMR observations](../research/studies/depth/README.md) · [Thickness-response comparison](../reference/cases/strips/swelling.md)

### First study agreed on 27 November 2026

Start with Uchiyama and Yamauchi’s Japanese calligraphy-paper strip study. Use published experiments and models as the source of physical evidence throughout the project. This first case will also exercise our tools for tracing a result from the publication through a simulation to a comparison that someone else can repeat. [Study and methods](https://doi.org/10.2115/fiber.66.199) · [Machine-readable strip observations](../research/studies/japanese-ink-strip/observations.toml)

The comparison is against a dried mark after the authors immersed the strip to a marked line and then removed it from the ink. Their table gives the maximum visible rise above that line, the roughness of the dark boundary, and how much farther a paler stain extends. The benchmark records both ink dilutions, the authors’ image thresholds, and specimen variation.

The strip tool recovers the known dark rise, faint band width and box dimension on a synthetic image. A first replay fits the stock ink’s rise and uses the same capillary coefficient for the diluted ink. Its large error on dilution is recorded alongside its optical assumptions. Future candidates can generate dry-strip images for the same measurements. The solver and acceptance tolerances remain open.

## Agreed direction

- **Initial focus:** ink on paper, including the behaviours relevant to Japanese calligraphy. Use selected watercolour cases to investigate whether a shared engine can represent both media.
- **Research workflow:** use the web review and dossier as the starting evidence base. Codex can download the papers relevant to the chosen model and perform targeted follow-up research as needed.
- **Implementation workflow:** use Codex on the local computer throughout implementation, testing, optimisation, and deployment.
- **Core web technology:** treat WebGPU as the leading technology for the efficient web library. The reference may use a different execution environment, precision, or numerical method.
- **Reference priority:** strive for physical and numerical accuracy within a stated material and behavioural scope, accepting low frame rates or execution slower than real time.
- **Main software outcome:** a reusable library suitable for embedding in an ordinary web page. The showcase is a consumer of that library.
- **Licence:** MPL 2.0. Record the provenance and applicable terms of incorporated third-party code, data, and assets.
- **Open design choices:** keep equations, solvers, data layouts, precision, frameworks, packaging, and detailed API decisions open until the investigation supplies a reason to choose.

The original lightweight, efficient, cross-platform goal remains relevant to the final library. Define practical device and browser targets before aggressive optimisation; this handoff does not establish a mandatory WebGL fallback or a particular compatibility matrix.

## Research recommendations for discussion

Investigate a shared framework for deposition, water and pigment transport, drying, material history, and optical appearance. Determine which differences between inks, pigments, papers, and techniques can be expressed through material parameters and which require additional mechanisms.

The dossier recommends investigating a coupled continuum reference first, with an artistic simulator as a useful comparator and more detailed local models available for specific uncertainties. This is a hypothesis to evaluate. It does not commit the project to one PDE family, a particular lattice-Boltzmann implementation, or a monolithic model of every microscopic process.

Keep brush deposition, material transport, and optical rendering distinguishable in both implementation and validation. A reference should be a documented comparison target whose accuracy can be assessed and improved; its computational expense alone does not make it ground truth.

## Project phases

| Phase | Main work | Result and current status |
| --- | --- | --- |
| Investigation | Review candidate models against selected effects; audit relevant equations, assumptions, and material evidence. | Initial review available in the dossier. Focused model selection and derivation remain. |
| Reference implementation | Implement the chosen initial regime with accuracy as the priority; develop verification, validation, and a diagnostic interface alongside it. | A versioned reference, reproducible scenarios, and documented evidence and limitations. |
| Continuous optimisation | Develop an efficient WebGPU implementation and compare alternatives against the accepted reference and physical evidence. | A reusable library with measured quality and cost across supported scenarios. |
| Showcase and deployment | Build a useful interface around the library and prepare documentation, examples, and distribution. | A demonstrator and a library usable by other web applications. |

These are broad phases, not agreed milestones or delivery commitments. The table's activities and outputs describe possible work within that progression. The detailed sequence, scope, and completion criteria remain to be discussed. Validation may reopen a modelling decision, and research and implementation may overlap.

## Research tasks after the strip baseline

The list below records the questions as originally proposed. The first strip study found a 13.49 mm shortfall for diluted ink. Its dry scan combines the history of the liquid, transport of the pigment, and conversion of the deposit to a visible mark. Tasks 1–4 examine those processes independently and task 5 brings them back to the Japanese paper. The study records describe changes required by the published evidence. [Completed baseline and measurement tool](../research/studies/japanese-ink-strip/README.md) · [Findings for tasks 1–12](../research/studies/README.md)

### Explain the strip result

1. **Predict wet-front height and absorbed mass together.** Reconstruct Liu et al.’s measurements for 2, 5 and 10 mm filter-paper strips supplied with coloured water. Fit the 5 mm case, including any inferred porosity, and predict the other two widths. Compare the square-root baseline with a model that includes evaporation. Report error in both the width-averaged height and the balance reading over time. This gives us a transport test before a dark-stain threshold enters the calculation. [Liu et al., Figs. 5–8](https://doi.org/10.1016/j.applthermaleng.2014.09.057)

2. **Predict what happens after the strip leaves the reservoir.** Digitise the supplied and withdrawn front trajectories in Kasetsirikul et al. Compare the current assumption of immediate arrest with a conservative calculation that can redistribute the liquid already in the strip. Constrain the model on the supplied case and reserve the advance after withdrawal. Report the additional distance, its timing, and the water budget after the supply stops. This tests a mechanism on the authors’ materials. Its coefficients need separate evidence on calligraphy paper. [Kasetsirikul et al., Fig. 2 and §3.5](https://www.mdpi.com/2227-9040/8/3/65)

3. **Predict black-ink tone under dilution and overlap.** Wada measured single and crossed brush marks optically. Select a named ink and paper for which the plotted dilutions can be recovered. Fit the light and dark preparations, reserve the intermediate one, and compare a simple linear response with one that saturates. Score reflectance and the change where two strokes cross. The study records relative ink preparations. Absolute deposited soot mass remains unknown. This task can run alongside task 1. [Wada, Figs. 5–6](https://da.lib.kobe-u.ac.jp/da/kernel/81002883/81002883.pdf)

4. **Make the wet front and the colour front travel separately.** Replay Venditti et al.’s dye lines on their named printing paper. Compare a colourant moving with the water to one that can bind to the sheet. Fit a subset of deposition rates, then report the error in both measured widths at reserved rates. Check conservation of water and colourant independently. This isolates retention in a dissolved dye system. The calligraphic ink needs its own particulate retention model. [Venditti et al., Fig. 3f](https://pure.tue.nl/ws/portalfiles/portal/190181256/acs.langmuir.1c01624.pdf)

5. **Revisit the Japanese strip and distinguish competing explanations.** Use the existing scan routine and the published thresholds for both dilutions. Change the rate of liquid motion, pigment retention, and the response of brightness to a deposit in separate runs. Then compare uniform paper with a sheet whose uptake varies over a fixed physical length scale. Reuse that same sheet at each grid resolution and compare distributions across paper realisations. Report all three existing errors and which mechanisms the measurements can distinguish. A second capillary coefficient fitted to the diluted height counts as calibration. The already-seen diluted endpoints remain retrospective checks. [Uchiyama and Yamauchi, Tables 1–2](https://doi.org/10.2115/fiber.66.199) · [Current predictions](../research/studies/japanese-ink-strip/README.md)

### Extend ink from strips to marks

6. **Predict a finite ink drop on different papers.** Reproduce Wu et al.’s equal 50 µL drops on three Xuan papers. Compare a deposit that immediately enters the sheet with one that can also spread on its surface. Use reported material observations to constrain the papers, record any assumed values, and score final stain area and edge irregularity separately. The paper with the largest area had the smoothest boundary. Reproducing that ordering is a more demanding check than matching a diameter. [Wu et al., Fig. 1 and §3.1](https://doi.org/10.1016/j.jmst.2015.12.014)

7. **Calibrate a brush footprint against real marks.** Fit width, drag and offset against brush height using selected measurements from Wang et al. Predict the reserved heights with both a simple symmetric footprint and a deformable one. Report dimensional errors before using either footprint to deposit liquid. This study can proceed independently of paper transport. Brush depletion and broken marks require a separate comparison. [Wang et al., §IV-B3 and Fig. 4](https://arxiv.org/html/1911.08002v2)

8. **Test which marks move when rewetted.** Liu and Liu show two ink formulations on the same semi-processed Xuan paper before and after adding water. Compare permanent and partly remobilisable deposits. Check whether the model reproduces the observed ordering of dark pigment spreading beyond the old mark and can distinguish it from a water mark. This is a qualitative material test. The reported dose and waiting-time information is insufficient to infer a release rate. [Liu and Liu, Fig. 6](https://doi.org/10.1186/s40494-022-00739-w)

### Challenge the shared engine with watercolour and complete strokes

9. **Predict the rim of a drying watercolour drop.** For one pigment on the reported Fabriano paper, replay the 50 µL drops in González-Gutiérrez et al. Test whether liquid flow can transport pigment towards the perimeter. Fit selected concentrations and predict rim thickness at a reserved concentration. Compare the centre-to-edge intensity profile where published, holding the optical conversion fixed. Account for evaporated water and deposited pigment separately. [González-Gutiérrez et al., Figs. 2–3](https://arxiv.org/html/1909.09098)

10. **Predict how prewetting changes a wash.** Use the same study’s time series for pigment deposited onto puddled, surface-damp and internally wet paper. Compare one wetness field with separate surface and absorbed water. Reserve a preparation and compare stain diameter over time and final morphology. Figure 6 includes different water distributions at the same overall loading. Estimate uncertainty in the initial distribution before attributing error to the solver. [González-Gutiérrez et al., Figs. 4–6](https://arxiv.org/html/1909.09098)

11. **Predict dry watercolour spectra for unseen mixtures.** Use the measured watercolour subset of Asadi Shahmirzadi et al., comprising 397 swatches from nine tube paints. Test a simple colour-mixing baseline against a scattering-and-absorption model. Fit selected recipes and reserve whole mixture recipes, keeping the paper and measurement geometry fixed. Report spectral error and colour difference under a stated illuminant. This optical task can run in parallel and later serve as a separate test of a cheaper browser renderer. [Authors’ measurements and paper](https://www.azadehasadi.net/paintdatasets.html)

12. **Replay complete ink strokes with the components fixed.** Combine brush deposition, paper transport and optics. Use a recorded stroke sequence to score width, uninked gaps along the path, and changes at crossings. Reserve entire drawings including their paper and brush variants. Use annotated masks for scoring and recorded paths for input. Madono and Simo-Serra provide a candidate dataset with controlled brush and paper comparisons. Access is gated. The open paper supports an initial visual comparison while quantitative replay depends on access and documented inputs. Unmeasured brush loading limits claims about depletion. [Paper](https://esslab.jp/publications/MadonoPG2023.pdf) · [Authors’ dataset and access terms](https://huggingface.co/datasets/madorin0130/pg23-ink-painting-dataset)

### What makes a study complete

Each study produces a cited source and extraction record, a reproducible scenario, a simple baseline, one model comparison, an independent measurement or numerical check, and a report of signed errors and unresolved assumptions. Select calibration and evaluation conditions before fitting. Preserve specimen variability and plot-digitisation uncertainty. A result that rules out a mechanism or shows that two mechanisms are indistinguishable closes a study. Record redistribution terms for any third-party files incorporated into the MPL project.

In the implementation phase, before accepting a numerical reference for a material regime, check a known limiting solution, water and pigment budgets through wetting and drying, and separate spatial and temporal refinement. Freeze the scenarios, observations and quality criteria for that regime. A subsequent WebGPU replay can compare error at matched physical times and measure simulated time per wall second, stroke latency, memory and dry-idle cost on selected browsers and devices.

## Planning discussion with Codex

Use the two documents to examine:

- Which research conclusions are well supported, and which need further checking before they influence the implementation?
- Which choices need to be made early, and which can remain open?
- What are the plausible starting approaches, and what would each help us learn?
- What implementation sequence would best serve the project's goals, given the available evidence and resources?

The dossier also suggests prescribed water and pigment deposits. Their scope and timing can be discussed after the strip study.

The questions and working practices below are planning recommendations. Keep them distinguishable from the user's agreed high-level goals.

## Questions to resolve through the investigation

### Materials and target behaviour

Which inks, pigments, papers, and brush behaviours should broaden the accuracy target after the strip study? Candidate effects include drying, pigment deposition, broken brush marks, overlapping strokes, and rewetting.

Use a small, explicit set of materials and marks to make accuracy assessable. Expand it as evidence supports broader claims.

### Shared model and necessary state

What information must persist for later strokes or added water to produce the right response? Which details can be represented statistically, and which require explicit state? What observations would distinguish competing transport or deposition laws?

Use the dossier's proposed state vocabulary as an investigation aid. Add or remove fields according to the evidence, rather than assuming the first proposal is final.

### Numerical and physical evidence

How will we determine whether the reference solves its equations correctly, whether those equations reproduce the selected materials, and whether the renderer predicts an appropriate appearance? Which evidence can come from limiting cases, convergence, published experiments, controlled samples, or visual assessment?

### Quality and cost

Which costs matter most in an ordinary web page: download size, startup, input latency, sustained frame time, GPU memory, CPU work, or activity after marks dry? Which devices and browsers represent the intended use? What accuracy settings should an application control?

### Library boundaries

What should applications control, and what should the library own? How should interactive input and scripted experiments express equivalent actions? Where should brush mechanics and appearance rendering live? What observations must be exposed for validation without making the public API depend on solver internals?

## Reference, validation, and optimisation

Maintain three separate comparisons:

1. **Numerical verification:** does the implementation solve the chosen model accurately enough, including under timestep and spatial refinement?
2. **Physical validation:** does that model reproduce the selected material observations?
3. **Approximation assessment:** what behaviour changes when the efficient implementation reduces computational cost?

Define comparisons at matching physical times and scales, even when implementations run at different speeds. Assess the evolution of marks as well as their final appearance. Maintain independent checks capable of revealing errors shared by both implementations.

Reference and efficient implementations need equivalent experiment semantics and comparable observations. They may use different grids, timesteps, state representations, numerical methods, and runtimes. The reference can be a separate program that exchanges scenario descriptions and observation data with the web library's test harness.

Freeze a reference version, scenario definitions, and acceptance criteria for each optimisation campaign. Distinguish implementation changes that preserve the model from deliberate approximations that trade fidelity for cost. Both are legitimate, but they support different claims.

Include held-out scenarios and periodically inspect their results. Record implementation revisions, inputs, material parameters, random seeds where relevant, device, browser/runtime, and execution settings. Serialise performance measurements on shared hardware.

Judge progress through measured quality–cost trade-offs. Reference changes should have their own justification and validation, separate from a proposed speedup.

## Library and interface

Investigate a library boundary that lets applications describe materials, initialise scenes, submit time-dependent input, advance simulated time, render, and obtain validation observations. Keep detailed method signatures and module boundaries open.

Use a small diagnostic interface during reference development for replay, parameter inspection, field visualisation, and output comparison. It should make the investigation observable and exercise the scenario boundary without forcing the reference into the production web runtime.

The final showcase should demonstrate the library through useful interactions and attractive presentation. It should remain replaceable without rewriting the simulation.

## Research use and agent workflow

The dossier is the source for the model comparison (§§2–6), proposed validation programme (§§7–8), implementation inventory (§10), annotated sources and download priorities (§11), and outstanding gaps (§12). It records which findings came from full-text sections, abstracts, selected code, or project descriptions. Read the relevant primary sources before implementing equations or incorporating code.

Use agents for complementary roles: model and derivation review, reference implementation, numerical and physical validation, efficient implementation, and performance analysis. A coordinating role should integrate evidence, record decisions, and preserve unresolved disagreements.

Keep the brief, dossier, experiment definitions, decisions, and results in the repository, recording which proposals have become decisions. Shared scenarios make alternatives comparable; independent validation and held-out cases reduce correlated errors. Human visual assessment remains part of evaluating marks and interaction.

The strip study is the starting point for this workflow. The milestone schedule and later experiments remain open.
