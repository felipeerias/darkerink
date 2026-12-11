// SPDX-License-Identifier: MPL-2.0
// CPU-order, implicit face solves for a flat single-colour sheet.
export const capabilities = {contract: "flat-transport-v1", maxActivePigments: 1, maxSealedCoats: 1};
export const requirements = {requiredFeatures: [], requiredLimits: {}};

export async function create(device, spec) {
    const {nx, ny, spacing, step, paper, colourant} = spec;
    if (!Number.isSafeInteger(nx) || !Number.isSafeInteger(ny) || nx < 2 || ny < 2 ||
        !Number.isFinite(step) || step <= 0 || !Number.isFinite(spacing) || spacing <= 0) {
        throw new Error("Directional sweeps need a positive timestep and a rectangular grid");
    }
    if (colourant.surface_dispersion_mm2_s !== 0 || paper.clog_mass_ug_mm2 != null) {
        throw new Error("This pilot supports zero surface dispersion and unclogged pores");
    }

    const response = await fetch(new URL("./sweeps.wgsl", import.meta.url));
    if (!response.ok) throw new Error("Could not load the directional sweep shader");
    const module = device.createShaderModule({label: "Directional sweeps", code: await response.text()});
    const bindGroupLayout = device.createBindGroupLayout({
        entries: ["storage", "storage", "uniform", "read-only-storage", "storage"].map(
            (type, binding) => ({binding, visibility: GPUShaderStage.COMPUTE, buffer: {type}})),
    });
    const layout = device.createPipelineLayout({bindGroupLayouts: [bindGroupLayout]});
    const entryPoints = ["addDose", "firstSweep", "secondSweep", "exchangeAndDry", "finishStep"];
    const pipelines = await Promise.all(entryPoints.map(entryPoint => device.createComputePipelineAsync({
        label: entryPoint, layout, compute: {module, entryPoint},
    })));

    const cells = nx * ny;
    const fieldBytes = 32 * cells;
    const workBytes = 24 * cells;
    if (fieldBytes > Math.min(device.limits.maxStorageBufferBindingSize, device.limits.maxBufferSize)) {
        throw new RangeError("Sheet fields exceed this device's buffer limit");
    }
    const storage = GPUBufferUsage.STORAGE;
    const fields = device.createBuffer({label: "Sheet fields", size: fieldBytes,
        usage: storage | GPUBufferUsage.COPY_SRC});
    const work = device.createBuffer({label: "Sweep factors and wet history", size: workBytes, usage: storage});
    const parameters = device.createBuffer({label: "Material and timestep", size: 64,
        usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST});
    const doses = device.createBuffer({label: "Surface water and pigment dose", size: 8 * cells,
        usage: storage | GPUBufferUsage.COPY_DST});
    const order = device.createBuffer({label: "Wet step order", size: 8, usage: storage});
    const buffers = [fields, work, parameters, doses, order];
    const bindGroup = device.createBindGroup({
        layout: bindGroupLayout,
        entries: buffers.map((buffer, binding) => ({binding, resource: {buffer}})),
    });

    const material = new ArrayBuffer(64);
    new Uint32Array(material, 0, 2).set([nx, ny]);
    new Float32Array(material, 8).set([
        spacing, paper.capacity_ug_mm2, paper.surface_diffusivity_mm2_s,
        paper.pore_diffusivity_mm2_s, paper.crossgrain_ratio, paper.infiltration_per_s,
        paper.evaporation_ug_mm2_s, colourant.capture_per_s, colourant.release_per_s, colourant.passage,
    ]);
    device.queue.writeBuffer(parameters, 0, material);
    const tilesX = Math.ceil(nx / 8);
    const tilesY = Math.ceil(ny / 8);
    const lines = Math.ceil(Math.max(nx, ny) / 32);

    function apply(water, pigment) {
        if (water.length !== cells || pigment.length !== cells) throw new Error("Dose dimensions differ");
        device.queue.writeBuffer(doses, 0, water);
        device.queue.writeBuffer(doses, cells * 4, pigment);
        const encoder = device.createCommandEncoder();
        const pass = encoder.beginComputePass();
        pass.setBindGroup(0, bindGroup);
        pass.setPipeline(pipelines[0]);
        pass.dispatchWorkgroups(tilesX, tilesY);
        pass.end();
        device.queue.submit([encoder.finish()]);
    }

    function advanceSteps(count, dt) {
        if (!count) return;
        // Each queue write precedes exactly the batch that uses that timestep.
        device.queue.writeBuffer(parameters, 48, new Float32Array([dt]));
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

    return {
        allocatedBufferBytes: buffers.reduce((sum, buffer) => sum + buffer.size, 0),
        apply,
        advance(durationSeconds) {
            if (!Number.isFinite(durationSeconds) || durationSeconds < 0) throw new Error("Invalid duration");
            const whole = Math.floor(durationSeconds / step);
            advanceSteps(whole, step);
            const tail = durationSeconds - whole * step;
            if (tail > 0) advanceSteps(1, tail);
        },
        pack() { return fields; },
        dispose() { for (const buffer of buffers) buffer.destroy(); },
    };
}
