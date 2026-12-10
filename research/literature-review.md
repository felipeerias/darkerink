# Ink and watercolour on paper — research dossier

**Handoff edition:** 1.1

**Updated:** 27 November 2026

**Project licence:** MPL 2.0

**Companion document:** [docs/project-brief.md](../docs/project-brief.md)

## Status and how to use this dossier

**Subsequent research.** The project selected the published Japanese ink-strip study (R09) as its first workflow trial, then agreed to investigate twelve published cases ahead of library implementation. The sections below preserve the initial literature review and its open questions as of that review. [Current brief](../docs/project-brief.md) · [Original strip benchmark](../studies/japanese-ink-strip/README.md) · [Findings and evidence limits for the twelve cases](../studies/reference/README.md)

Read [docs/project-brief.md](../docs/project-brief.md) first for the agreed goals and broad project direction. This companion dossier supplies the evidence, model comparison, annotated reading queue, implementation inventory, and proposed experiments. Together they are a self-contained starting point for Codex; the original conversation and earlier drafts are not needed.

The initial literature pass is complete. Focused source review, model selection, derivation, and validation design remain open work. The next discussion with Codex should assess the research and help shape an implementation plan; §12 provides questions and a possible starting approach.

**The broad project phases and initial research cases are agreed.** The candidate architecture, state variables, equations and working practices in this dossier are recommendations. Detailed implementation milestones and acceptance criteria remain open.

The review examined relevant methods, results, and limitations in primary research papers, plus selected source files in three existing implementations. It is not an independent reproduction of the papers, a complete audit of their proofs or software, or an exhaustive systematic review. Access limitations are recorded below.

**At the time of this initial review, implementation, calibration and benchmarking had yet to begin.** The proposed architecture and experiments are research recommendations, not established results.

The central recommendation is to develop a **versioned reference with a stated material scope and measured error**. Increasing the cost or resolution of an artistic simulator alone would not establish physical accuracy. A reference can serve as the comparison target for optimisation while remaining accountable to independent numerical checks and material observations.

## 1. Decisions carried forward and questions still open

| Established direction | Still to determine |
| --- | --- |
| Ink on paper, including Japanese calligraphy behaviours, is the initial focus; selected watercolour cases test the shared-engine hypothesis. | Which inks, pigments, papers, brushes, and observable effects define the first accuracy target? |
| WebGPU is the leading technology for the reusable web library. | Which parts of the reference should run in a browser, on a CPU, or in a native numerical environment? |
| Reference quality takes priority over interactive performance. | Which physical approximations and constitutive laws are sufficient for the chosen materials? |
| The fast implementation is continuously compared with the reference. | What numerical, behavioural, visual, and performance tolerances constitute acceptance? |
| The final showcase consumes the library. | The detailed API, packaging, quality controls, and supported-device budget. |
| The repository will use MPL 2.0. | The provenance and applicable terms of any third-party code, material measurements, images, or datasets actually incorporated. |

The immediate research question is not whether every microscopic process can be simulated. It is **which omitted processes change the observations we want to reproduce**.

### Can one engine represent both calligraphy and watercolour?

A shared architecture is a credible research direction. Both can be described through liquid deposition, transport on and within a substrate, movement and retention of colourant, drying, and optical appearance. The literature gives partial precedents for these components, including an earlier layered system whose authors describe watercolour, gouache, and black-ink support. That is evidence of scope, not proof of universal physical accuracy. [R01][R02][R04]

The material differences matter more to the governing model than the artistic labels. Sumi should not be treated as a molecular dye: measured traditional inks contain soot aggregates and collagen-based glue, and the glue affects the dispersion. Inkjet dye transport is therefore informative without being a direct substitute for soot transport. [R08][R10]

**Working hypothesis:** share the conservation and coupling framework, while allowing material-specific transport, deposition, rewetting, and optical laws. Whether the same reduced set of state variables is sufficient for both media is an experimental question.

## 2. What the main model families contribute

These categories mix physical assumptions and computational representations. In particular, lattice Boltzmann is a numerical framework; choosing it does not by itself specify the correct physics of paper.

| Family or source | Useful contribution | Boundary of the evidence |
| --- | --- | --- |
| Curtis et al., 1997 | Layered watercolour state, pigment exchange, capillary spreading, and optical glazes. | Explicitly empirical; edge treatment and other rules are designed for appearance. [R01] |
| MoXi, 2005 | Interactive ink dispersion using a modified lattice-Boltzmann model and several pigment/water layers. | Deliberate artistic modifications and rendering enhancement; not a strict scientific simulation. [R02] |
| Van Laerhoven et al., 2004–2005 | Practical layered paper simulation, active wet regions, and parallel/GPU precedents. | Physical and heuristic rules are mixed; the 2004 report excludes pigment entry into paper. [R03][R04] |
| Vantzos et al., 2018 | Local thin-film updates with mass preservation, nonnegative height, and controlled discrete energy. | Stabilisation changes the model; these numerical properties do not validate paper or pigment behaviour. [R05] |
| Herson et al., 2026 | Dimensioned thin-film controls, fingering, and a useful parameter-space numerical-bias analysis. | Its quantitative material comparison concerns silicone oil; its pigment treatment remains simplified. [R06] |
| Unsaturated porous transport | Explicit moisture, colourant, adsorption, and exchange equations. | Available experiments include dyes and printing papers, with assumptions that need retesting for art materials. [R10] |
| Pore-network models | A way to investigate how microscopic structure affects continuum assumptions. | The reviewed example concerns paper coatings and pure liquid, without a complete artistic surface/paint model. [R11] |
| Procedural/vector watercolour | A deliberately lightweight appearance and interaction comparator. | Its goal is watercolour-like behaviour, not physical duplication. [R17] |

### What follows from this comparison

Use established graphics papers to identify effects and obtain practical baselines. Use materials experiments to decide whether the reference reproduces the selected medium. Use numerical analysis to determine whether the implementation accurately solves its chosen equations.

A conservative, stable solver can still solve an inadequate model. Conversely, a plausible model can give poor results because its discretisation, parameters, initial conditions, or renderer are wrong. The project needs evidence that distinguishes these possibilities.

## 3. Material distinctions the reference must be able to investigate

### Surface water and absorbed water

The controlled watercolour-droplet study distinguishes surface puddles, water held in surface cavities, and water inside the paper. Its results show different stain structures depending on water distribution, even when overall water content is similar. A single undifferentiated wetness value is therefore a risky starting point for the reference. [R07]

**Design implication:** initially preserve the distinction between water above the paper and water within it. Add a separate fibre-bound reservoir only if the selected observations justify it. Do not equate maximum detail with maximum accuracy.

### Water motion and colourant motion

The inkjet chromatography study measures different solvent and colourant fronts and models reversible adsorption. A visible stain boundary is consequently not automatically a water boundary. [R10]

**Design implication:** keep water and colourant accounting separate. Decide experimentally whether a particular pigment travels through the substrate, remains near its surface, or needs several retention mechanisms.

### Deposition can affect later transport

Experiments on pigment-based printing inks show that pigment/polymer deposits can slow subsequent liquid uptake on some microporous receivers. The same surface layer did not form on larger-pored media. This is a material-dependent mechanism, not a universal rule for all sumi or watercolour. [R12]

**Design implication:** leave room for deposition-dependent permeability or surface resistance, but do not activate a complicated clogging model without evidence that it matters for the chosen art materials.

### Paper structure and feathered boundaries

The calligraphy-paper experiment evaluates penetration distance, boundary irregularity, and tonal spread separately. Its specimens include several Chinese papers, a Japanese paper, and a laboratory handsheet, using commercial ink at two dilutions. [R09]

**Design implication:** paper should have an identified physical scale and orientation. Treat spread distance, edge structure, and tonal gradients as separate observations. Random texture should have reproducible physical statistics rather than changing arbitrarily with grid resolution.

### Wet appearance and dry appearance

Transport fields do not uniquely determine displayed RGB. The optical model also needs assumptions about pigment, paper, layering, illumination, and possibly wet surface reflection.

**Design implication:** the first transport benchmark should use a controlled renderer. A separate optical benchmark should hold the physical state fixed. This prevents an attractive colour correction from hiding an incorrect transport model.

## 4. A defensible reference-model investigation

### Candidate A — a coupled continuum reference

This is the recommended **first candidate to investigate**, not a selected final solver.

Represent a thin surface liquid layer coupled to an unsaturated paper model, with separate mobile and retained colourant. Investigate the need for binder and fibre-moisture state through isolated experiments. Use independently testable brush deposition and optical modules.

The reasons to try this candidate are practical: it offers explicit mass accounting, identifiable coupling terms, and a path to matching both drop experiments and whole strokes. It also allows parts of the model to be simplified independently.

The key uncertainty is the closure laws: permeability versus saturation, capillary pressure, evaporation, deposition, redissolution or lifting, and surface-to-paper transfer. The reviewed papers do not provide a universal set of these functions for Japanese calligraphy papers and watercolour papers.

### Candidate B — a MoXi-derived comparator

A MoXi-derived implementation is valuable as an artistic and computational baseline. Its role should be explicit: compare the range of visible behaviours, controls, and implementation cost against Candidate A.

Keep a record of empirical rules and rendering enhancements. If one is adopted by the fast implementation, describe it as an approximation or artistic control and measure the behaviour it changes.

### Candidate C — small-scale physical investigations

Use pore-scale or more detailed fluid/brush models only where they resolve a specific uncertainty: for example, whether a proposed continuum permeability law captures the relevant directional uptake, or whether an inexpensive footprint can reproduce a loaded brush.

These investigations need not become the whole-canvas reference. They can instead constrain constitutive laws or identify the domain where a simpler model fails.

### A hierarchy of reference evidence

The project may benefit from several references with different jobs:

1. Analytical or manufactured cases for numerical verification.
2. A well-resolved continuum calculation for whole-stroke comparisons.
3. More detailed local calculations for selected coupling assumptions.
4. Physical observations for material validation.
5. Artist assessment for expressiveness and interaction.

This hierarchy avoids making every fast implementation inherit one unchecked set of assumptions.

## 5. Proposed state and coupling vocabulary

The following equations are **an original accounting scaffold**, not a transcription of a complete model from any one paper. They are deliberately unclosed: flux laws, coefficients, interface conditions, and numerical methods remain to be selected.

Let the paper occupy a two-dimensional domain \(\Omega\), with physical coordinates in metres.

| Symbol | Proposed meaning | Units |
| --- | --- | --- |
| \(h\) | Water volume above the sheet per unit area, represented as equivalent depth | m |
| \(w\) | Pore water volume per unit area | m |
| \(b\) | Optional fibre-bound water volume per unit area | m |
| \(m_s^k\) | Mobile mass of colourant species \(k\) above the sheet per unit area | kg/m² |
| \(m_p^k\) | Mobile mass of species \(k\) within the paper per unit area | kg/m² |
| \(d^k\) | Retained/deposited mass of species \(k\) per unit area | kg/m² |
| \(\mathbf q_s,\mathbf q_p\) | Depth-integrated water fluxes | m²/s |
| Material fields | Topography, thickness, capacity, orientation, permeability, and selected optical properties | Defined per field |

A possible water-volume balance, assuming constant water density, is

\[
\partial_t h+\nabla\cdot\mathbf q_s
  =j_{\mathrm{input}}-j_{\mathrm{pickup}}-j_{\mathrm{sp}}-e_s,
\]

\[
\partial_t w+\nabla\cdot\mathbf q_p
  =j_{\mathrm{sp}}-j_{\mathrm{pf}}-e_p,
\qquad
\partial_t b=j_{\mathrm{pf}}-e_b.
\]

All \(j\) and \(e\) terms here have units of m/s; \(j_{\mathrm{pickup}}\) records water removed from the sheet by the brush. The \(b\) equation assumes local fibre exchange; any lateral transport of that reservoir would require its own flux. Omitting a reservoir must mean replacing its physics with an explicit approximation, not silently losing water.

For a nonreacting pigment species,

\[
\partial_t(m_s^k+m_p^k+d^k)+
\nabla\cdot\mathbf J^k
=s_{\mathrm{input}}^k-s_{\mathrm{pickup}}^k.
\]

Here \(\mathbf J^k\) is mass flux per unit boundary length, in kg/(m·s), and the source terms are kg/(m²·s). Deposition, internal remobilisation, and interlayer exchange cancel in this total balance. Pigment lifted off the sheet by the brush belongs in \(s_{\mathrm{pickup}}^k\). Evaporation removes water, not nonvolatile pigment.

If the brush itself is included in the accounting domain, its transfers become internal exchanges. Otherwise record deposited and picked-up water and pigment as boundary/source terms.

### Questions needed to close this model

- Does surface flow need lubrication/thin-film assumptions, shallow-water inertia, or a more detailed treatment in the target regime?
- Is a depth-integrated paper model adequate, and when does through-thickness structure matter?
- Which paper variables can be identified from attainable measurements?
- What governs water transfer across the surface–paper interface?
- Which pigment classes need substrate transport, settling, adsorption, filtration, or aggregation?
- Is binder represented explicitly or through calibrated effective properties?
- What changes after drying, and what can later water mobilise?
- What contact-line, pinning, and boundary conditions are required?
- Are paper deformation and wet gloss initially outside scope, or essential observables?

### Where the implementable equations live

Use these locations for a focused derivation audit before coding:

| Source | Sections to inspect | Extraction task |
| --- | --- | --- |
| Curtis 1997 [R01] | §§3–4, especially §§4.3, 4.5–4.6; §5 for optics | Record state, update order, pigment exchange, capillary rules, and resolution dependence. Label empirical terms. |
| MoXi 2005 [R02] | §§4–6 | Recover lattice definitions and every modification from an authoritative PDF. Separate simulation from output enhancement. |
| Van Laerhoven report [R03] | §§5.6–7 and §§9–10 | Extract water/pigment transfers, drying, capillary tanks, active regions, and boundary exchanges. |
| Vantzos 2018 [R05] | §§2.1–2.4; §§3.1, 3.6–3.7 | Audit discrete fluxes, positivity and energy arguments, stabilisation, and dry-cell propagation. |
| Herson 2026 [R06] | §4, §5.2, and §6 | Recover units, scaling, flux limitations, bias test, and the separate pigment approximation. |
| Venditti 2021 [R10] | Equations 3–12, pp.11727–11729 | Extract depth-integrated moisture, pore/fibre exchange, evaporation, colourant transport, and adsorption, with all initial assumptions. |
| Yin 2018 [R11] | §§2–4 | Recover pore conductance, capillary entry, saturation, and trapped-air assumptions for a small diagnostic model. |

**Before accepting a formulation:** document variables, units, signs, sources/sinks, initial and boundary conditions, parameter provenance, intended regime, and an independently checkable limiting case. A paper's equation numbers alone are not an implementation specification.

## 6. Brush deposition and optical rendering

### Brush deposition

Chu and Tai's 2002 model is a useful empirical precedent for tuft deformation and footprint transfer; paper diffusion was not integrated in that prototype. [R13]

The robot-calligraphy study is more directly useful for validation: it calibrates footprint quantities from real marks, then compares simulated and physically executed writing. Optimisation can fit a simulated target closely while substantial physical discrepancies remain. The authors also reset the brush between strokes, exposing an important limitation in the evaluated brush-state history. [R14]

**Proposed sequence:** begin transport work with prescribed deposits. Then validate an inexpensive brush footprint model on straight strokes, corners, pressure/height changes, and repeated marks without reloading. Investigate bristle-level mechanics if this model cannot reproduce important observations.

Wetbrush is a relevant detailed brush/fluid-coupling lead, but it is principally an oil-paint system. The full PDF still needs a focused review before reusing its assumptions. [R15]

### Optical rendering

Tominaga et al. provide direct watercolour reflectance measurements and a Kubelka–Munk-based estimation method. Because thickness is difficult to identify, the paper estimates products \(KX\) and \(SX\), not independently measured \(K\), \(S\), and physical thickness. [R16]

**Proposed sequence:** establish a spectral or otherwise well-characterised optical reference for stationary swatches. Test whether a smaller spectral basis or other approximation can reproduce it within an agreed appearance error. Keep measured material data distinct from synthetic spectra.

IMPaSTo provides a useful precedent for measured pigment optics followed by a cheaper representation. Its author page also supplies an essential correction to the published optical equations: equation 8 requires coth, and equation 9 requires csch. Its oil-paint constants are not watercolour constants. [R18]

The RIT artist-paint database also needs careful interpretation: it starts with measured acrylic paints but generates many of its 770 spectra computationally. It is useful for colour-pipeline exercises, not independent proof that the same optical model describes wet watercolour. [R19]

## 7. Verification and validation programme

Maintain three explicit claims:

| Claim | Evidence required | What it does not establish |
| --- | --- | --- |
| The implementation solves the chosen equations accurately. | Conservation/consistency checks, limiting cases, refinement, and independent numerical comparisons. | That the equations describe the chosen paper and paint. |
| The model predicts the selected material observations. | Calibrated inputs, repeated physical measurements, uncertainty estimates, and held-out experiments. | That every material or technique is covered. |
| The fast engine approximates the accepted reference. | Equivalent scenarios, comparable observations, error thresholds, and reproducible performance measurements. | That errors in the reference have disappeared. |

This distinction follows established simulation verification practice. NASA's tutorial explicitly treats conservation, convergence, analytical comparisons, and code-to-code comparison as verification tools; agreement between codes alone is insufficient. [R20]

### Proposed experiment suite

The suite below is an engineering proposal. None of these new tests has been executed for this project.

| ID | Question | Setup and observables |
| --- | --- | --- |
| N01 | Does coupling conserve quantities? | Closed domain, known reservoirs, no evaporation; check water and each pigment budget during repeated exchange. |
| N02 | Does the solution converge? | Run the same physical case at successively finer space and time resolutions; separate these studies before joint refinement. |
| N03 | Are dry and near-dry states well behaved? | Dry equilibrium, tiny deposits, merging wet regions, and complete drying; check nonnegativity, finite values, and threshold dependence. |
| P01 | Can the paper model distinguish water storage? | Controlled deposit on dry, absorbed-moisture, and surface-wet preparations. Record mass and time-resolved spread, not only final images. |
| P02 | Do liquid and colourant travel differently? | Track independently observable wet and stain fronts where the measurement method permits it; vary dilution and paper orientation. |
| P03 | Does drying leave the right deposit? | Known-volume droplets and wash patches; compare final footprint, radial intensity or concentration profile, rim width, and drying history. |
| P04 | Does paper structure produce the right feathering? | Repeated marks on identified papers; compare directional spread, boundary roughness over a stated scale range, and tonal extent. |
| H01 | Does history matter correctly? | Wet-over-wet, wet-over-dry, and rewetting sequences with controlled delays; test pickup, lifting, and redistribution. |
| B01 | Does the brush deposit the right material? | Recorded height/force, tilt, speed, loading, and turns; inspect contact footprint and deposited amount, including repeated strokes. |
| O01 | Does the renderer predict stationary appearance? | Measured swatches with named materials, paper, illumination, and measurement geometry; compare reflectance and colour separately. |
| I01 | Is the interaction usable? | Replay high-speed strokes and pauses; measure input latency, gaps, catch-up work, and effects of a growing wet area. |

P01–P04 are motivated by the physical studies [R07][R09][R10][R12]; their exact protocols and acceptance thresholds remain to be designed for the chosen materials.

### Possible diagnostic experiment

One option is to investigate **prescribed deposition on identified paper**, separately from a complex brush. This is a research recommendation to discuss; no first experiment has been selected.

A possible protocol would use a small set of measured deposits and separately recorded initial water distributions. An ink/paper pair and a specified watercolour/paper pair could challenge the shared model. Calibration could use a subset, reserving different deposited quantities, orientations, or timings for evaluation.

The question would be whether a candidate model predicts the time evolution and final footprint without changing its fitted parameters for every case. Comparing a model that separates surface and absorbed water with a deliberately simplified alternative could make the value of extra state testable.

If physical measurements are not initially available, the numerical portions could be investigated independently. Their outputs would need to be labelled **numerically verified model results**, without claiming physical validation.

### Experimental records

Record material identity and batch where available; paper side, orientation, thickness and preparation; ink/paint dilution; deposited volume or mass; environment temperature and relative humidity; timestamps; spatial calibration; illumination; and any image processing.

Repeat physical samples. Paper microstructure and brush loading may make a distribution of outcomes more appropriate than one golden photograph. A fit to one specimen is not a population-level validation.

Published images can guide qualitative comparisons. Without original material details, calibration, and reuse permissions, they should not automatically become precise downloadable benchmark data.

## 8. Comparing the reference and fast implementations

### Equivalent experiments, not identical internals

Use matching physical domains, inputs, materials, initial conditions, and observation times. A fast engine can use different grids, timesteps, state layouts, and algorithms.

When comparing fields at different resolutions, map them to a common observation grid with conservative aggregation where mass is involved. Changing canvas resolution must not silently change the physical paper size, deposited amount, roughness scale, or elapsed time.

### Measures to retain

Use several measures with an explicit purpose:

- **Accounting error:** unexplained water and pigment change after sources, evaporation, pickup, and boundary fluxes are included.
- **Field error:** differences in water and mobile/deposited pigment amounts, with absolute and normalised forms.
- **Geometry:** wet/stain area, boundary displacement, overlap, radial profiles, directional spread, and edge statistics.
- **Timing:** front-arrival, drying, transfer, and rewetting response.
- **Optics:** spectral discrepancy where measurements exist, and colour discrepancy under specified viewing assumptions.
- **Interaction and cost:** latency, frame-time distribution, throughput per simulated second, memory, startup, and download size.

Normalisation needs explicit behaviour for empty or nearly empty states. Thresholded wet masks need a defined physical threshold. Image similarity alone should not reward smoothing away the characteristic structures.

### Refinement and uncertainty

Use at least three refinement levels where feasible to look for a trend, rather than declaring the finest affordable run exact. Document whether the result is in a convergence regime. Test timestep and spatial resolution independently, and keep random material fields consistent across physical scales.

For noisy or structurally variable cases, compare statistical observables as well as deterministic traces. Repeat runs across relevant devices; do not assume cross-device bitwise identity.

### Avoiding an optimisation loop that weakens its own test

Freeze a reference version, scenario definitions, and accepted tolerances for each optimisation campaign. Keep development cases and holdout cases separate. Changes to the physical model or reference baselines need their own explanation and validation.

Let implementation agents propose optimisations; let an independent validation role inspect failures, conserved quantities, and held-out behaviour. Performance measurements on shared hardware should be serialised so competing experiments do not distort results.

Report a performance–error frontier. A change that halves cost while increasing a visible bias is a trade-off to assess, not automatically a success.

## 9. WebGPU and efficiency implications

WebGPU remains a sensible implementation direction for the web library, but its choice does not settle the reference's numerical environment.

The current WGSL specification exposes runtime f32 and optional f16 floating-point types, with specified freedoms in floating-point evaluation. It does not provide a general runtime f64 scalar type. This supports retaining an independent higher-precision path if conditioning or convergence studies justify one. [R21]

**Architecture proposals to test after establishing correctness:**

1. Keep persistent simulation state on the GPU and avoid unnecessary readback in interactive use.
2. Separate simulation cadence from presentation cadence; report how much simulated time is advanced.
3. Investigate active wet regions or tiles, while retaining any dry state needed for later rewetting.
4. Compare field layouts, pass fusion, workgroup dimensions, and compact representations using measured bottlenecks.
5. Test reduced precision per field rather than applying it indiscriminately.
6. Cache optical work only where the underlying state and required lighting allow it.
7. Make reduced-resolution or simplified-physics modes explicit in the quality contract.
8. Measure behaviour when the browser is suspended, a device is lost, or computation cannot keep up with input.

These are hypotheses for benchmarking, not demonstrated speedups.

### Performance questions to settle before aggressive optimisation

- What physical canvas size and displayed resolution represent normal use?
- What fraction of the page is usually wet?
- Is the target a decorative single-page effect, an interactive painting tool, or both?
- What input-to-visible latency is acceptable?
- Which device classes define the minimum and preferred experience?
- What download, startup, CPU, memory, and energy costs are acceptable for an embedded library?
- Can dry areas become inactive without breaking later edits?
- Which accuracy settings should be application-controlled?

Keep a small diagnostic UI early. It should display relevant fields, replay inputs, inspect parameters, and compare runs. The final showcase's visual design can follow once the library's behaviour is credible.

## 10. Existing implementations and reuse evidence

**Inspection date:** 27 November 2026. These projects were not benchmarked in this review. Selected source files were inspected for the first three entries; the remaining entries are repository/project descriptions unless stated otherwise. Current branch URLs should be replaced by pinned revisions during a reuse audit.

| Project | What was established | Licence/provenance status | Best use |
| --- | --- | --- | --- |
| [Wet Edge][I01] | WGSL compute code for actual simulation; README describes Curtis-derived transport and 16-band optics. | MIT file inspected. Spectral data cites acrylic/printing-ink inputs; a referenced provenance document was unavailable. | WebGPU architecture and diagnostics study; independently check model and material data. |
| [Washes][I02] | CPU path plus optional WebGL2 simulation shaders; GPU rendering and GPU simulation are distinct features. | Engine MIT file inspected; other bundled material was not covered by that inspection. | Library/API structure, replay and CPU/GPU comparison patterns. |
| [Real-time Viscous Thin Films demo][I03] | GLSL local solver and repeated framebuffer updates inspected; author-linked source and live endpoint exist. | ISC declared in package metadata; standalone licence notice and separate asset terms not verified. | Thin-film solver and GPU stencil study. |
| [inkwash][I04] | Single-file browser ink application; explanation describes mobile/fixed ink, wetness, flow, and image effects. | Repository identifies MIT. Full code and dependency audit not performed. | Compact interaction and deployment example. |
| [Unity MoXi Ink][I05] | Repository describes a Unity lattice-Boltzmann MoXi implementation. | Repository identifies MIT; algorithmic fidelity not audited. | Practical MoXi implementation lead outside the browser. |
| [Ink Painting Taichi][I06] | Public repository includes an LBM solver and paper texture. | A reuse licence was not established in this review. | Readable experimental lead; resolve terms before incorporating code or assets. |
| [Dripping Thin Films 2026][I07] | Research page, paper, public webpage repository, and demo assets are available. | A reusable solver licence was not established from the inspected repository. | Thin-film behaviour and validation-method study. |
| [Expresii][I08] | Public paint/brush engine descriptions and artwork demonstrations. | No reusable source solver established here. | Visual and interaction reference; not a benchmark oracle. |

### Source locations for the inspected implementations

- Wet Edge: [compute shaders](https://raw.githubusercontent.com/lambentLogic/wet-edge/main/src/shaders.js), [spectral inputs](https://raw.githubusercontent.com/lambentLogic/wet-edge/main/src/spectra-data.js), [licence](https://github.com/lambentLogic/wet-edge/blob/main/LICENSE).
- Washes: [GPU simulation module](https://raw.githubusercontent.com/castavridis/washes-js/main/engine/src/washes-gpu-sim.js), [engine licence](https://github.com/castavridis/washes-js/blob/main/engine/LICENSE).
- Thin films 2018: [solver shader](https://gitlab.com/thin-films-gpu/thin-films-app/-/raw/master/src/shaders/thin_films.frag), [package metadata](https://gitlab.com/thin-films-gpu/thin-films-app/-/raw/master/package.json).

### MPL 2.0 project record

The project's chosen licence is MPL 2.0. This inventory is not a blanket compatibility assessment of the listed projects.

For any incorporated component, record its exact revision, origin, licence file, notices, modifications, and any separate data/asset terms. Keep scientific citations alongside implementation provenance. A published equation, downloadable paper, repository source file, and spectral dataset are different kinds of material; inspect the terms relevant to the item actually used.

The reference implementation's own measurements and generated benchmark outputs should also carry explicit provenance and distribution terms. Do not assume that a repository's code licence covers all externally sourced material inside it.

## 11. Annotated sources and selective download queue

**Download first:** R01, R07, R09, R10, and R16. These establish the main graphics baseline and directly useful physical/optical evidence.

**Download when evaluating surface flow:** R06, then R05.

**Obtain an authoritative copy before implementation:** R02. The canonical MoXi PDF could not be retrieved during this review; detailed findings used a mirrored transcription of the authors' manuscript, cross-checked against the institutional record.

The remaining papers are focused follow-ups. There is no reason to download every linked paper or the large optical datasets before deciding which question they answer.

### R01 — Curtis et al. (1997), Computer-Generated Watercolor

[Full paper][R01]. Methods and limitations reviewed. Read §§3–5 for state, algorithms, and optics; §6.1 for interaction. Especially useful as an effect taxonomy. The authors explicitly describe an empirical simulation and acknowledge optical limitations. Visual swatches are not calibrated physical validation.

### R02 — Chu and Tai (2005), MoXi: Real-Time Ink Dispersion in Absorbent Paper

[Institutional record][R02]; DOI 10.1145/1073204.1073221; [manuscript transcription][R02m]. §§4–7 reviewed through the mirror. Surface, flow, and fixture layers; modified D2Q9 transport; artistic controls and output enhancement. The surface reservoir has no lateral flow. The base fixture rule is irreversible; optional rewetting explicitly reverses that transfer. Obtain the canonical PDF to audit equations and figures.

### R03 — Van Laerhoven, Liesenborgs and Van Reeth (2004), layered paper model

[Conference paper][R03]; [technical report][R03t]. Relevant report sections reviewed, though retrieval later returned 403. The longer report supplies transfer and capillary details absent from the short paper. Its particle-exclusion assumption matters for a shared ink model. Useful optimisation precedents include active wet cells and partitioned paper domains; no material calibration was established.

### R04 — Van Laerhoven and Van Reeth (2005), Real-time Simulation of Watery Paint

[Publisher record][R04]; DOI 10.1002/cav.95. Abstract-level review only. A GPU/layered successor worth obtaining, rather than assuming the 2004 implementation details carry over unchanged. The author's [dissertation][R04t], especially the canvas and GPU chapters, is a targeted alternative; its full contents were not audited here.

### R05 — Vantzos, Raz and Ben-Chen (2018), Real-time Viscous Thin Films

[Author-uploaded full text][R05]; DOI 10.1145/3272127.3275086. Relevant derivation and implementation sections reviewed. The height-field formulation uses a gradient-flow flux with an added stabilisation term. The paper expressly distinguishes that modification from physical accuracy. Useful for numerical invariants and dry-front behaviour; porous paper and pigment remain outside its model.

### R06 — Herson, Paris and Michel (2026), Dripping Thin Films for Real-time Digital Painting

[Full paper][R06]; [project][R06p]. §§4–7 reviewed. The physical fingering comparison leaves initial height/volume unmatched; the numerical study compares different timesteps at equal simulated duration. Pigment transport and colour mixing are simplified. Use the solver and bias-study methods without treating them as a complete watercolour validation.

### R07 — González-Gutiérrez et al. (2019 preprint), Pattern Formation by Droplet Evaporation and Imbibition in Watercolor Paintings

[Full preprint][R07]. Methods pp.13–15 and results reviewed. Four pigments, 50 µL drops, a specified Fabriano paper, and controlled conditions provide a useful calibration design. Observations include drying mass, stain size, radial intensity, and texture. Scope is limited to the tested materials; reusable raw data were not located. Cite the 2019 preprint date, not a later HTML compilation date.

### R08 — Swider, Hackley and Winter (2003), Characterization of Chinese Ink in Size and Surface

[NIST record][R08]; [author-uploaded text][R08t]; DOI 10.1016/S1296-2074(03)00044-X. Selected methods and conclusions reviewed. Establishes the importance of soot aggregation and glue coating through microscopy and dispersion measurements. Sample preparation affects interpretation. This is material characterisation, not a validation of simulated wet brushstrokes.

### R09 — Uchiyama and Yamauchi (2010), Chinese Ink Blurring on Paper and Its Evaluation

[Publisher PDF][R09]; DOI 10.2115/fiber.66.199. Original title: 紙における墨のにじみとその評価 (“Ink blurring on paper and its evaluation”). Entire short paper reviewed. §§2–3 and Tables 2–3 are useful for metric design. Reservoir-fed strip uptake differs from brush deposition; the tested commercial ink uses a synthetic dispersing adhesive.

### R10 — Venditti, Murali and Darhuber (2021), Chromatographic Effects in Inkjet Printing

[Institutional PDF][R10]; DOI 10.1021/acs.langmuir.1c01624. Model and results reviewed. The model includes pore and fibre moisture, adsorption, heat transfer, and dye transport. It assumes thickness equilibration and no initial surface liquid. Its conclusion supports qualitative reproduction of tested effects, not a universal quantitative fit for painting materials.

### R11 — Yin et al. (2018), Droplet Imbibition into Paper Coating Layer: Pore-Network Modeling Simulation

[Publisher PDF][R11]; DOI 10.1007/s11242-018-1116-0. Methods and results reviewed. Image-derived pore statistics inform a dynamic network. The work tests sharp-front assumptions and includes trapped air while assuming spatially uniform, constant air pressure. It does not include a full surface-spreading, pigment, and drying model. Useful when a continuum closure needs investigation.

### R12 — Desie et al. (2003), Imbibition of Dye and Pigment-Based Aqueous Inks into Porous Substrates

[Publisher PDF][R12], pp.209–214. Methods and filter-layer observations reviewed. Particularly useful for testing whether deposited material changes subsequent uptake. Industrial formulations and coated receivers limit direct transfer to art paper. Treat the reported filtration mechanism as a candidate to test, not an obligatory component of every ink model.

### R13 — Chu and Tai (2002), An Efficient Brush Model for Physically-Based 3D Painting

[Author PDF][R13]. Relevant model, deposition, and limitations sections reviewed. See §§3–4 and §4.3 for footprint transfer. The skeleton/surface model targets artistically important deformation and splitting. Useful for specifying calligraphic behaviour; not measured proof of brush-fluid accuracy.

### R14 — Wang et al. (IROS 2020), Robot Calligraphy using Pseudospectral Optimal Control in Conjunction with a Novel Dynamic Brush Model

[Preprint][R14]. Use arXiv 1911.08002v2. §IV-B3/Fig.4 gives footprint calibration; §VI/Fig.9 compares simulated and physical writing. The duplicate arXiv submission 2003.01565 was withdrawn as a duplicate. Important evidence for separating simulation fit from real brush validation.

### R15 — Chen et al. (2015), Wetbrush: GPU-Based 3D Painting Simulation at the Bristle Level

[Author page][R15]; [PDF][R15p]. Author page and indexed passages reviewed; complete PDF retrieval exceeded the browser limit. Detailed methods review remains outstanding. A selected download is justified if bristle-level liquid transfer becomes necessary. Its oil-paint assumptions and reported workflow constraints need to be considered explicitly.

### R16 — Tominaga et al. (2016), Modeling and Estimation for Surface-Spectral Reflectance of Watercolor Paintings

[Publisher PDF][R16]. Model and experiments reviewed, especially pp.1–5 and Table 1. Four paints and two papers provide direct optical evidence. The experiment's “water ratio” terminology denotes paint weight fraction; it is not a time-resolved wet-to-dry dataset. Raw measurements were not located.

### R17 — DiVerdi et al. (2013), Painting with Polygons: A Procedural Watercolor Engine

[Author/employer page][R17]. Abstract-level review only. Vector representation and procedural motion make it an interesting performance/appearance comparator. Full algorithm and reusable code were not obtained. It should not be used as the accuracy reference.

### R18 — Baxter, Wendt and Lin (2004), IMPaSTo: A Realistic, Interactive Model for Paint

[Project and errata][R18]; [full paper][R18p]. Selected optical measurement and limitation sections reviewed. The paper fits optical parameters from measured oil-paint mixtures and reduces the representation for interaction. Carry the published erratum into any implementation notes.

### R19 — Berns (2016), Artist Paint Spectral Database

[Institutional paper][R19]. Measurement/model sections reviewed. Distinguish measured acrylic samples from model-generated mixtures. Useful for spectral conversion and compression experiments; not a ready-made watercolour calibration dataset.

### R20 — NASA/NPARC, Verification Assessment

[Verification tutorial][R20]; [grid-convergence tutorial][R20g]. Methodological reference for implementation verification, conservation checks, comparison evidence, and refinement. Adapt its principles to the chosen equations and observables rather than importing arbitrary numerical tolerances.

### R21 — W3C GPU for the Web, WebGPU Shading Language

[Living specification][R21]. Relevant portions: §6.2.4 and §15.7. Recheck at implementation time and record the runtime/browser versions used. Numeric portability should be tested within stated tolerances, not inferred from identical shader source.

### Additional leads, not initial dependencies

- [Oko, Swerin and Claesson (2011)][A01], Imbibition and Evaporation of Water Droplets on Paper and Solid Substrates: methods partly reviewed; later results retrieval failed. Useful separation of uptake and evaporation, but picolitre pure-water drops are not millimetre brushstrokes.
- [Painting tools and hyperspectral dataset][A02]: repository inspected by the research team. Code is MIT, while data is labelled CC-BY-NC-SA. It concerns oil-paint reconstructions, includes large downloads, and is low priority for this project's first experiments. Independent data validation was not established.

## 12. Known gaps and implementation-planning questions

### Gaps that affect model selection

1. A specific initial set of inks, pigments, papers, and brush behaviours has not been chosen.
2. We do not yet have a repeatable physical dataset for those materials.
3. Surface-to-paper coupling and pigment retention laws remain candidate formulations.
4. Wet optics and drying/rewetting chemistry have not received the same depth of review as transport.
5. Several valuable sources need authoritative full PDFs or a deeper derivation audit, especially MoXi, the 2005 watery-paint successor, and Wetbrush.
6. Existing implementations have not been reproduced, benchmarked, or comprehensively audited.
7. No quantitative performance target or supported-device matrix has been fixed.

### Planning discussion with Codex

Use this dossier with [docs/project-brief.md](../docs/project-brief.md) to assess the evidence, identify consequential choices, and discuss a practical implementation plan. No milestones or initial deliverables have been agreed. The initial task is to clarify that plan with the user.

### One possible starting approach

A small diagnostic reference using prescribed water and pigment deposition could help evaluate a candidate model without simultaneously developing a sophisticated brush. Its value should be compared with other possible starting approaches. The material scope and timing remain open.

If this approach is chosen, potential outputs could include:

1. **Model note:** the initial regime, equations, units, assumptions, parameter provenance, and unresolved alternatives.
2. **Reproducible scenario:** physical dimensions, initial reservoirs, scripted deposits, observation times, material parameters, and input provenance.
3. **Diagnostic implementation:** a small reference with explicit water and pigment accounting, reproducible output, and an interface for replay and field inspection.
4. **Numerical evidence:** independent checks, appropriate limiting cases, and documented spatial and temporal refinement.
5. **Material evidence and gaps:** a first physical comparison where suitable observations are available; otherwise an explicit statement that material accuracy remains unvalidated and a plan to obtain the needed evidence.
6. **Decision record:** what the experiment supports, what it rules out, and which uncertainty the next experiment should resolve.

This list describes possible evidence and documentation for the proposed experiment; it is not an agreed delivery commitment or completion checklist. Numerical investigation could proceed without physical samples, provided its claims remain separate from physical validation and any illustrative material parameters are labelled accordingly.

### Agent roles for the implementation phase

Assign independent responsibilities to model/derivation review, reference implementation, numerical and physical validation, and efficient implementation. Keep accepted equations and experiment definitions in the repository. Let a coordinating role resolve inconsistent assumptions and record decisions.

Only begin a sustained automated optimisation campaign once there is a versioned comparison target and meaningful acceptance evidence. Reference changes can continue, but they should be reviewed independently of a proposed speedup.

---

## Source links

[R01]: https://grail.cs.washington.edu/wp-content/uploads/2015/08/curtis-1997-cgw.pdf
[R02]: https://researchportal.hkust.edu.hk/en/publications/moxi-real-time-ink-dispersion-in-absorbent-paper/
[R02m]: https://doczz.net/doc/2039446/moxi--real-time-ink-dispersion-in-absorbent-paper
[R03]: https://www.cs.ucf.edu/courses/cap6105/fall09/readings/watercolor_sim.pdf
[R03t]: https://citeseerx.ist.psu.edu/document?doi=76b3da4fa416aef7699fa2822962f4cdad022d8f&repid=rep1&type=pdf
[R04]: https://onlinelibrary.wiley.com/doi/abs/10.1002/cav.95
[R04t]: https://documentserver.uhasselt.be/bitstream/1942/21072/1/phd-%20Tom%20Van%20Laerhoven.pdf
[R05]: https://www.academia.edu/51691867/Real_time_viscous_thin_films
[R06]: https://eliemichel.github.io/dripping-thin-films/documents/herson26dripping_thin_films.pdf
[R06p]: https://eliemichel.github.io/dripping-thin-films/
[R07]: https://arxiv.org/pdf/1909.09098
[R08]: https://www.nist.gov/publications/characterization-chinese-ink-size-and-surface
[R08t]: https://www.researchgate.net/publication/228787516_Characterization_of_Chinese_ink_in_size_and_surface
[R09]: https://www.jstage.jst.go.jp/article/fiber/66/8/66_8_199/_pdf/-char/ja
[R10]: https://pure.tue.nl/ws/portalfiles/portal/190181256/acs.langmuir.1c01624.pdf
[R11]: https://link.springer.com/content/pdf/10.1007/s11242-018-1116-0.pdf
[R12]: https://library.imaging.org/admin/apis/public/api/ist/website/downloadArticle/print4fab/19/1/art00051_1
[R13]: https://cse.hkust.edu.hk/VCB/PG02.pdf
[R14]: https://arxiv.org/pdf/1911.08002
[R15]: https://wanghmin.github.io/publication/chen-2015-wgb/
[R15p]: https://wanghmin.github.io/publication/chen-2015-wgb/Chen-2015-WGB.pdf
[R16]: https://library.imaging.org/admin/apis/public/api/ist/website/downloadArticle/ei/28/9/art00012
[R17]: https://research.adobe.com/publication/a-procedural-watercolor-engine/
[R18]: https://gamma-web.iacs.umd.edu/IMPASTO/
[R18p]: https://gamma-web.iacs.umd.edu/IMPASTO/publications/Baxter-IMPaSTo_Web-NPAR04.pdf
[R19]: https://www.rit.edu/science/sites/rit.edu.science/files/2019-03/ArtistSpectralDatabase.pdf
[R20]: https://www.grc.nasa.gov/www/wind/valid/tutorial/verassess.html
[R20g]: https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html
[R21]: https://gpuweb.github.io/gpuweb/wgsl/
[I01]: https://github.com/lambentLogic/wet-edge
[I02]: https://github.com/castavridis/washes-js
[I03]: https://thin-films-gpu.gitlab.io/thin-films-app/
[I04]: https://github.com/johnowhitaker/inkwash
[I05]: https://github.com/komietty/unity-moxi-ink
[I06]: https://github.com/youy028/Ink_Painting_Taichi
[I07]: https://github.com/eliemichel/dripping-thin-films
[I08]: https://www.expresii.com/showcase.html
[A01]: https://library.imaging.org/admin/apis/public/api/ist/website/downloadArticle/jist/55/1/art00002
[A02]: https://github.com/rubenwiersma/painting_tools
