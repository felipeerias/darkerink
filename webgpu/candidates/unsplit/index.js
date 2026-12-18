// SPDX-License-Identifier: MPL-2.0
// Explicit finite-volume transport in both sheet directions on the same time level.
import {withBuffers} from "../../resources.js";
import {createBlotter} from "../../blot.js";
import {createStatus, splitDuration, statusLayout, transportShader, validateGrid} from "../../transport.js";

export const capabilities = {contract: "flat-transport-v1", maxActivePigments: 10, maxSealedCoats: 8, lift: true, maxAxis: Number.MAX_SAFE_INTEGER, relief: false, raster: false};
export const requirements = {requiredFeatures: [], requiredLimits: {}};

export function capabilitiesFor({parallel = false} = {}) {
    if (parallel) throw new Error("Parallel line solves require sweeps");
    return capabilities;
}

export function create(device, spec, options = {}) {
    validateGrid(device, spec, capabilitiesFor(options));
    return withBuffers(device, allocate => build(device, spec, allocate));
}

async function build(device, spec, allocate) {
    const {nx, ny, spacing, step, paper} = spec;
    const {module: shader, rates, count, stride} = await transportShader(
        device, spec, new URL("./transport.wgsl", import.meta.url), 7, allocate);
    const entries = ["uniform", "read-only-storage", "storage", "read-only-storage",
                     "storage", "read-only-storage", "read-only-storage", "read-only-storage"];
    const bindings = device.createBindGroupLayout({
        entries: entries.map((type, binding) => ({binding, visibility: GPUShaderStage.COMPUTE, buffer: {type}})).concat(statusLayout()),
    });
    const layout = device.createPipelineLayout({bindGroupLayouts: [bindings]});
    const [applyPipeline, advancePipeline] = await Promise.all(["apply", "advance"].map(entryPoint =>
        device.createComputePipelineAsync({layout, compute: {module: shader, entryPoint}})));

    const n = nx * ny;
    const storage = GPUBufferUsage.STORAGE;
    const upload = GPUBufferUsage.COPY_DST;
    const buffer = (label, size, usage) => allocate({label, size, usage});
    const currentAndNext = [0, 1].map(i =>
        buffer("Unsplit sheet " + i, n * stride * 4, storage | GPUBufferUsage.COPY_SRC));
    const history = [0, 1].map(i => buffer("Water precision and prior wet episode " + i, n * 16, storage));
    const doseWater = buffer("Surface water dose", n * 4, storage | upload);
    const dosePigment = buffer("Surface pigment dose", n * count * 4, storage | upload);
    const params = buffer("Unsplit material and timestep", 64, GPUBufferUsage.UNIFORM | upload);

    const uniforms = new Float32Array(16);
    const integers = new Uint32Array(uniforms.buffer);
    integers[0] = nx;
    integers[1] = ny;
    uniforms.set([1 / (spacing * spacing), paper.capacity_ug_mm2, paper.surface_diffusivity_mm2_s,
                  paper.pore_diffusivity_mm2_s, paper.crossgrain_ratio, paper.infiltration_per_s,
                  paper.evaporation_ug_mm2_s], 3);

    const status = createStatus(device, allocate);
    const groups = [0, 1].map(i => {
        const buffers = [params, currentAndNext[i], currentAndNext[1-i],
                         history[i], history[1-i], doseWater, dosePigment, rates];
        return device.createBindGroup({
            layout: bindings,
            entries: buffers.map((buffer, binding) => ({binding, resource: {buffer}}))
                .concat({binding: 8, resource: {buffer: status.buffer}}),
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
    function apply(water, pigment, pore = false, spill = false) {
        if (!(water instanceof Float32Array) || water.length !== n ||
            !(pigment instanceof Float32Array) || pigment.length !== count * n) {
            throw new Error("Dose dimensions differ");
        }
        let maxDose = 0;
        if (pore && pigment.some(x => x !== 0)) throw new Error("Only clear water can prewet pores");
        for (let i = 0; i < n; i++) {
            maxDose = Math.max(maxDose, water[i]);
            if (water[i] !== water[0]) uniformSheet = false;
        }
        // A positive, sealed diffusion step obeys a maximum principle, and
        // both infiltration and evaporation reduce the maximum film thickness.
        maxFilm += maxDose;
        integers[10] = Number(uniformSheet);
        integers[11] = pore ? (spill ? 2 : 1) : 0;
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
        const [count, remainder] = splitDuration(duration, maxDt);
        integers[10] = Number(uniformSheet);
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
    const blot = spec.lifting ? await createBlotter(device, allocate, n, count, stride, true) : null;
    return {
        prewetPores: (water, pigment) => apply(water, pigment, true, true),
        lift(water) {
            blot.apply(water, currentAndNext[current], history[current]);
            uniformSheet = false;
        },
        lifted: blot?.lifted,
        status,
        apply, advance, pack: () => currentAndNext[current],
        dispose() { for (const b of buffers) b.destroy(); }
    };
}
