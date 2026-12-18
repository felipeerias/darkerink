// SPDX-License-Identifier: MPL-2.0
// Specialise the shader at pipeline creation. A dose has one water plane,
// followed by one plane per colourant in the declared order.
export function layout(count, coats = count === 1 ? 1 : 2) {
    if (!Number.isInteger(count) || count < 1 || count > 10) {
        throw new RangeError("Expected one to ten active pigments");
    }
    if (!Number.isInteger(coats) || coats < 1 || coats > 8) throw new RangeError("Expected one to eight sealed coats");
    // Cell has vec2 alignment. Round its total size to an even number of floats.
    const stride = 2 * Math.ceil((3 + count * (4 + coats)) / 2);
    return {count, coats, stride};
}

export function validateGrid(device, spec, limits) {
    const {nx, ny, spacing, step} = spec;
    if (!Number.isSafeInteger(nx) || !Number.isSafeInteger(ny) || nx < 2 || ny < 2 ||
        !Number.isFinite(step) || step <= 0 || !Number.isFinite(spacing) || spacing <= 0)
        throw new RangeError("Invalid painting grid or physical step");
    const {count, coats, stride} = layout(spec.colourants?.length ?? 1, spec.coats);
    if (Math.max(nx, ny) > limits.maxAxis || count > limits.maxActivePigments || coats > limits.maxSealedCoats)
        throw new RangeError("Grid, pigments or coats exceed this solver's limits");
    if (spec.surface && (!limits.relief || !(spec.surface instanceof Float32Array) || spec.surface.length !== 2*nx*ny))
        throw new RangeError("Paper relief needs parallel sweeps and a height and mobility per cell");
    if (spec.lifting && !limits.lift) throw new RangeError("Blotting unsupported");
    if (4*stride*nx*ny > Math.min(device.limits.maxStorageBufferBindingSize, device.limits.maxBufferSize))
        throw new RangeError("Sheet fields exceed this device's buffer limit");
    if (Math.max(Math.ceil(nx*ny/64), Math.ceil(nx/8), Math.ceil(ny/8)) > device.limits.maxComputeWorkgroupsPerDimension)
        throw new RangeError("Image exceeds this device's dispatch limit");
}

export async function transportShader(device, spec, url, binding, allocate) {
    const paints = spec.colourants ?? [spec.colourant];
    const {count, coats, stride} = layout(paints.length, spec.coats);
    if (spec.paper.clog_mass_ug_mm2 != null || paints.some(p => p.surface_dispersion_mm2_s !== 0)) {
        throw new Error("Flat transport requires unclogged pores and zero surface dispersion");
    }
    const paths = [new URL("./pigment.wgsl", import.meta.url)].concat(url);
    const sources = await Promise.all(paths.map(async path => {
        const response = await fetch(path);
        if (!response.ok) throw new Error("Cannot load " + path.pathname);
        return response.text();
    }));
    const header = `const N: u32 = ${count}u;
        const COATS: u32 = ${coats}u;
        @group(0) @binding(${binding}) var<storage, read> paints: array<Paint>;
        @group(0) @binding(8) var<storage, read_write> faults: atomic<u32>;`;
    const module = device.createShaderModule({label: paths.at(-1).pathname, code: [header, ...sources].join("\n")});
    const data = new Float32Array(paints.flatMap(p => [p.capture_per_s, p.release_per_s, p.passage]));
    const rates = allocate({label: "Pigment rates", size: data.byteLength,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST});
    device.queue.writeBuffer(rates, 0, data);
    return {module, rates, count, stride};
}

// Binding 8 is shared across backends, independent of their private field layouts.
export const statusLayout = () => ({binding: 8, visibility: GPUShaderStage.COMPUTE, buffer: {type: "storage"}});

export function createStatus(device, allocate) {
    const buffer = allocate({label: "Painting failures", size: 4,
        usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC});
    async function check() {
        const read = device.createBuffer({size: 4, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST});
        try {
            const encoder = device.createCommandEncoder();
            encoder.copyBufferToBuffer(buffer, 0, read, 0, 4);
            device.queue.submit([encoder.finish()]);
            await read.mapAsync(GPUMapMode.READ);
            const flags = new Uint32Array(read.getMappedRange())[0];
            if (flags) {
                const names = ["coat overflow", "pore overflow", "spill solve failed", "outflow limiter failed"];
                throw new Error("Invalid painting (" + flags + ") " + names.filter((_, i) => flags & (1 << i)).join(", "));
            }
        } finally {
            read.destroy();
        }
    }
    return {buffer, check};
}

// Only discard roundoff following at least one full step. A genuine short
// interval, even much shorter than this tolerance, is still a physical step.
export function splitDuration(duration, step) {
    const whole = Math.floor(duration / step);
    if (!Number.isSafeInteger(whole)) throw new RangeError("Unrepresentable step count");
    const rest = duration - whole*step;
    return [whole, whole && rest <= 8*Number.EPSILON*duration ? 0 : rest];
}
