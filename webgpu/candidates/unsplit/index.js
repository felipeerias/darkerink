// SPDX-License-Identifier: MPL-2.0
// Explicit finite-volume transport in both sheet directions on the same time level.
export const capabilities = {contract: "flat-transport-v1", maxActivePigments: 1, maxSealedCoats: 1};
export const requirements = {requiredFeatures: [], requiredLimits: {}};

export async function create(device, spec) {
    const {nx, ny, spacing, step, paper, colourant} = spec;
    if (paper.clog_mass_ug_mm2 != null || colourant.surface_dispersion_mm2_s !== 0) {
        throw new Error("The unsplit pilot requires unclogged paper and zero surface dispersion");
    }
    const response = await fetch(new URL("./transport.wgsl", import.meta.url));
    if (!response.ok) throw new Error("Cannot load the unsplit transport shader");
    const shader = device.createShaderModule({label: "Unsplit pigment transport", code: await response.text()});
    const entries = ["uniform", "read-only-storage", "storage", "read-only-storage",
                     "storage", "read-only-storage", "read-only-storage"];
    const bindings = device.createBindGroupLayout({
        entries: entries.map((type, binding) => ({binding, visibility: GPUShaderStage.COMPUTE, buffer: {type}})),
    });
    const layout = device.createPipelineLayout({bindGroupLayouts: [bindings]});
    const [applyPipeline, advancePipeline] = await Promise.all(["apply", "advance"].map(entryPoint =>
        device.createComputePipelineAsync({layout, compute: {module: shader, entryPoint}})));

    const n = nx * ny;
    const storage = GPUBufferUsage.STORAGE;
    const upload = GPUBufferUsage.COPY_DST;
    const buffer = (label, size, usage) => device.createBuffer({label, size, usage});
    const currentAndNext = [0, 1].map(i =>
        buffer("Unsplit sheet " + i, n * 32, storage | GPUBufferUsage.COPY_SRC));
    const history = [0, 1].map(i => buffer("Water precision and prior wet episode " + i, n * 16, storage));
    const doseWater = buffer("Surface water dose", n * 4, storage | upload);
    const dosePigment = buffer("Surface pigment dose", n * 4, storage | upload);
    const params = buffer("Unsplit material and timestep", 64, GPUBufferUsage.UNIFORM | upload);

    const uniforms = new Float32Array(16);
    const integers = new Uint32Array(uniforms.buffer);
    integers[0] = nx;
    integers[1] = ny;
    uniforms.set([1 / (spacing * spacing), paper.capacity_ug_mm2, paper.surface_diffusivity_mm2_s,
                  paper.pore_diffusivity_mm2_s, paper.crossgrain_ratio, paper.infiltration_per_s,
                  paper.evaporation_ug_mm2_s, colourant.capture_per_s, colourant.release_per_s,
                  colourant.passage], 3);

    const groups = [0, 1].map(i => {
        const buffers = [params, currentAndNext[i], currentAndNext[1-i],
                         history[i], history[1-i], doseWater, dosePigment];
        return device.createBindGroup({
            layout: bindings,
            entries: buffers.map((buffer, binding) => ({binding, resource: {buffer}})),
        });
    });

    let current = 0;
    let uniformSheet = true;
    let maxFilm = 0;
    function submit(pipeline, count) {
        const encoder = device.createCommandEncoder();
        const pass = encoder.beginComputePass();
        pass.setPipeline(pipeline);
        for (let i = 0; i < count; i++) {
            pass.setBindGroup(0, groups[current]);
            pass.dispatchWorkgroups(Math.ceil(nx/8), Math.ceil(ny/8));
            current = 1 - current;
        }
        pass.end();
        device.queue.submit([encoder.finish()]);
    }
    function apply(water, pigment) {
        if (!(water instanceof Float32Array) || water.length !== n ||
            !(pigment instanceof Float32Array) || pigment.length !== n) {
            throw new Error("Expected one float32 surface dose per cell");
        }
        let maxDose = 0;
        for (let i = 0; i < n; i++) {
            maxDose = Math.max(maxDose, water[i]);
            if (water[i] !== water[0] || pigment[i] !== pigment[0]) uniformSheet = false;
        }
        // A positive, sealed diffusion step obeys a maximum principle, and
        // both infiltration and evaporation reduce the maximum film thickness.
        maxFilm += maxDose;
        integers[13] = Number(uniformSheet);
        device.queue.writeBuffer(params, 0, uniforms);
        device.queue.writeBuffer(doseWater, 0, water);
        device.queue.writeBuffer(dosePigment, 0, pigment);
        submit(applyPipeline, 1);
    }
    function advance(duration) {
        if (!(Number.isFinite(duration) && duration >= 0)) throw new Error("Invalid duration");
        if (!duration || maxFilm === 0) return;

        // The outgoing coefficients sum to at most 4*Ds in the film and
        // 2*(1+crossgrain)*2*Dp in the pores (pore loading <= capacity).
        // With dt*sum/dx² below one, the update and its donor pigment
        // transport preserve nonnegativity in all four neighbours at once.
        const filmMobility = paper.surface_diffusivity_mm2_s * maxFilm / (paper.capacity_ug_mm2 + maxFilm);
        const poreMobility = 2 * (1 + paper.crossgrain_ratio) * 2 * paper.pore_diffusivity_mm2_s;
        const maxCoefficients = Math.max(4 * filmMobility, poreMobility);
        const cfl = 0.9 * spacing * spacing / maxCoefficients;
        const maxDt = uniformSheet ? step : Math.min(step, cfl);
        const count = Math.floor(duration / maxDt);
        const remainder = duration - count * maxDt;
        integers[13] = Number(uniformSheet);
        if (count > 0) {
            uniforms[2] = maxDt;
            device.queue.writeBuffer(params, 0, uniforms);
            // Bound command-buffer sizes on small-spacing workloads.
            for (let i = 0; i < count; i += 256) submit(advancePipeline, Math.min(256, count-i));
        }
        if (remainder > 0) {
            uniforms[2] = remainder;
            device.queue.writeBuffer(params, 0, uniforms);
            submit(advancePipeline, 1);
        }
    }
    const buffers = [...currentAndNext, ...history, doseWater, dosePigment, params];
    return {
        allocatedBufferBytes: buffers.reduce((sum, buffer) => sum + buffer.size, 0),
        apply, advance, pack: () => currentAndNext[current],
        dispose() { for (const b of buffers) b.destroy(); }
    };
}
