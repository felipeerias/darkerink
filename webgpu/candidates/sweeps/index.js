// SPDX-License-Identifier: MPL-2.0
// CPU-order, implicit face solves for a multi-pigment sheet.
import {createBlotter} from "../../blot.js";
import {createStatus, splitDuration, statusLayout, transportShader} from "../../transport.js";

export const capabilities = {contract: "flat-transport-v1", maxActivePigments: 10, maxSealedCoats: 8, lift: true};
export const requirements = {requiredFeatures: [], requiredLimits: {}};

export async function create(device, spec, {parallel = false} = {}) {
    const {nx, ny, spacing, step, paper} = spec;
    if (!Number.isSafeInteger(nx) || !Number.isSafeInteger(ny) || nx < 2 || ny < 2 ||
        !Number.isFinite(step) || step <= 0 || !Number.isFinite(spacing) || spacing <= 0) {
        throw new Error("Directional sweeps need a positive timestep and a rectangular grid");
    }
    if (parallel && (Math.max(nx, ny) > 1024 || spec.colourants?.length > 2)) {
        throw new RangeError("Parallel sweeps support up to 1024 cells per axis and two pigments");
    }
    if (spec.surface && (!parallel || !(spec.surface instanceof Float32Array) || spec.surface.length !== 2*nx*ny)) {
        throw new RangeError("Paper relief needs parallel sweeps and a height and mobility per cell");
    }
    const kernels = parallel ? ["parallel", spec.surface ? "relief" : "flat"] : ["sweeps"];
    const shaders = ["sheet", ...kernels].map(name => new URL(`./${name}.wgsl`, import.meta.url));
    const {module, rates, count, stride} = await transportShader(device, spec, shaders, 5);
    const types = ["storage", "storage", "uniform", "read-only-storage", "storage", "read-only-storage"];
    if (spec.surface) types.push("read-only-storage");
    const bindGroupLayout = device.createBindGroupLayout({
        entries: types.map(
            (type, binding) => ({binding, visibility: GPUShaderStage.COMPUTE, buffer: {type}})).concat(statusLayout()),
    });
    const layout = device.createPipelineLayout({bindGroupLayouts: [bindGroupLayout]});
    const entryPoints = ["addDose", "firstSweep", "secondSweep", "exchangeAndDry", "finishStep", "wetPores", "prewetPores"];
    const pipelines = await Promise.all(entryPoints.map(entryPoint => device.createComputePipelineAsync({
        label: entryPoint, layout, compute: {module, entryPoint},
    })));

    const cells = nx * ny;
    const fieldBytes = 4 * stride * cells;
    const workBytes = 4 * (parallel ? 2 : 4 + 2 * count) * cells;
    if (fieldBytes > Math.min(device.limits.maxStorageBufferBindingSize, device.limits.maxBufferSize)) {
        throw new RangeError("Sheet fields exceed this device's buffer limit");
    }
    const storage = GPUBufferUsage.STORAGE;
    const fields = device.createBuffer({label: "Sheet fields", size: fieldBytes,
        usage: storage | GPUBufferUsage.COPY_SRC});
    const work = device.createBuffer({label: "Sweep factors and wet history", size: workBytes, usage: storage});
    const parameters = device.createBuffer({label: "Material and timestep", size: 64,
        usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST});
    const doses = device.createBuffer({label: "Surface water and pigment dose", size: 4 * (1 + count) * cells,
        usage: storage | GPUBufferUsage.COPY_DST});
    const order = device.createBuffer({label: "Wet step order", size: 8, usage: storage});
    const buffers = [fields, work, parameters, doses, order, rates];
    let surface;
    if (spec.surface) {
        const buffer = device.createBuffer({label: "Height and pore mobility", size: spec.surface.byteLength,
            usage: storage | GPUBufferUsage.COPY_DST});
        device.queue.writeBuffer(buffer, 0, spec.surface);
        buffers.push(buffer);
        surface = {buffer, nx, ny, spacing};
    }
    const status = createStatus(device);
    const bindGroup = device.createBindGroup({
        layout: bindGroupLayout,
        entries: buffers.map((buffer, binding) => ({binding, resource: {buffer}}))
                .concat({binding: 8, resource: {buffer: status.buffer}}),
    });

    const material = new ArrayBuffer(64);
    new Uint32Array(material, 0, 2).set([nx, ny]);
    new Float32Array(material, 8).set([
        spacing, paper.capacity_ug_mm2, paper.surface_diffusivity_mm2_s,
        paper.pore_diffusivity_mm2_s, paper.crossgrain_ratio, paper.infiltration_per_s,
        paper.evaporation_ug_mm2_s,
    ]);
    device.queue.writeBuffer(parameters, 0, material);
    const tilesX = Math.ceil(nx / 8);
    const tilesY = Math.ceil(ny / 8);
    const lines = Math.ceil(Math.max(nx, ny) / (parallel ? 1 : 32));

    function apply(water, pigment, pore = false, spill = false) {
        if (water.length !== cells || pigment.length !== count * cells) throw new Error("Dose dimensions differ");
        if (pore && pigment.some(x => x !== 0)) throw new Error("Only clear water can prewet pores");
        device.queue.writeBuffer(doses, 0, water);
        if (!pore) device.queue.writeBuffer(doses, cells * 4, pigment);
        applyRaster(null, pipelines[pore ? (spill ? 6 : 5) : 0]);
    }

    function applyRaster(encode, pipeline = pipelines[0]) {
        const encoder = device.createCommandEncoder();
        if (encode) encode(encoder, doses);
        const pass = encoder.beginComputePass();
        pass.setBindGroup(0, bindGroup);
        pass.setPipeline(pipeline);
        pass.dispatchWorkgroups(tilesX, tilesY);
        pass.end();
        device.queue.submit([encoder.finish()]);
    }

    function advanceSteps(count, dt) {
        if (!count) return;
        // Each queue write precedes exactly the batch that uses that timestep.
        device.queue.writeBuffer(parameters, 36, new Float32Array([dt]));
        const encoder = device.createCommandEncoder();
        const pass = encoder.beginComputePass();
        pass.setBindGroup(0, bindGroup);
        for (let i = 0; i < count; i++) {
            pass.setPipeline(pipelines[1]);
            pass.dispatchWorkgroups(lines);
            pass.setPipeline(pipelines[2]);
            pass.dispatchWorkgroups(lines);
            pass.setPipeline(pipelines[3]);
            pass.dispatchWorkgroups(tilesX, tilesY);
            pass.setPipeline(pipelines[4]);
            pass.dispatchWorkgroups(1);
        }
        pass.end();
        device.queue.submit([encoder.finish()]);
    }

    const blot = spec.lifting ? await createBlotter(device, cells, count, stride) : null;
    if (blot) buffers.push(...blot.buffers);
    buffers.push(status.buffer);
    return {
        surface,
        lift: water => blot.apply(water, fields),
        lifted: blot?.lifted,
        status,
        allocatedBufferBytes: buffers.reduce((sum, buffer) => sum + buffer.size, 0),
        prewetPores: (water, pigment) => apply(water, pigment, true, true),
        apply, applyRaster,
        advance(durationSeconds) {
            if (!Number.isFinite(durationSeconds) || durationSeconds < 0) throw new Error("Invalid duration");
            const [whole, tail] = splitDuration(durationSeconds, step);
            advanceSteps(whole, step);
            if (tail > 0) advanceSteps(1, tail);
        },
        pack() { return fields; },
        dispose() { for (const buffer of buffers) buffer.destroy(); },
    };
}
