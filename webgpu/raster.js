// SPDX-License-Identifier: MPL-2.0
import {withBuffers} from "./resources.js";
import {strips} from "./brush.js";

// Experimental fast path for prints wholly on the sheet. Keep pose, area
// weights and reservoir integration in double precision. A strip has constant
// weight and equally spaced samples. Send its start and step, not its pixels.
const capacity = 65535;
const words = 10;
const unit = 2**19, fine = 2**16;

// Round to the nearest signed integer with ties toward positive infinity.
// Only used for bounded integer codes, where +0 and -0 encode identically.
function roundInt(value) {
    const lower = Math.floor(value);
    return lower + Number(value - lower >= 0.5);
}

function axis(data, i, start, step, n, size) {
    // Split cell coordinates into 19 fractional bits plus a residual so
    // rounding a step does not accumulate into a one-pixel registration error.
    const end = start + (n-1)*step;
    if (Math.min(start, end) < 1e-6 || Math.max(start, end) >= size-1e-6) {
        throw new RangeError("Strip raster requires fully on-sheet contact");
    }
    const a = roundInt(start*unit), b = roundInt(step*unit);
    data[i] = a;
    data[i+2] = b;
    data[i+4] = roundInt((start*unit-a)*fine);
    data[i+6] = roundInt((step*unit-b)*fine);
}

export function batch(brush, time, data, weights) {
    const {spacing: h, nx, ny} = brush.spec;
    if (nx > 4095 || ny > 4095) throw new RangeError("Strip coordinates exceed fixed point range");
    let rows = 0, loss = 0, bound = 0, samples = 0;
    for (const {contact, dt} of brush.intervals(time)) {
        const first = rows;
        const {tx, ty} = contact;
        let peak = 0;
        const total = strips(contact, h, (x, y, span, scale, n) => {
            if (rows >= weights.length || n > 8192) throw new RangeError("Strip batch too large");
            const across = span*(.5/n-.5);
            const i = rows*words;
            axis(data, i, (x-ty*across)/h, -ty*span/(n*h), n, nx);
            axis(data, i+1, (y+tx*across)/h, tx*span/(n*h), n, ny);
            data[i+8] = n;
            weights[rows++] = scale;
            // A unit square intercepts at most its diagonal along the strip.
            const hits = Math.min(n, 1+Math.ceil(1.415*n*h/span));
            peak += scale*hits;
            samples += hits;
        });
        const released = brush.release(contact, dt, 1);
        loss += released;
        const factor = released/total;
        bound += peak*factor;
        for (let r = first; r < rows; r++) weights[r] *= factor;
    }
    if (!loss) return null;
    // Integer atomics make order irrelevant. Reserve one rounding unit per
    // possible hit and renormalise to exactly the released amount per dose.
    const gain = (0xffffffff-samples)/bound;
    let sum = 0;
    for (let r = 0; r < rows; r++) {
        const code = roundInt(weights[r]*gain);
        data[r*words+9] = code;
        sum += code*data[r*words+8];
    }
    if (!(gain > 0 && sum > 0 && Number.isSafeInteger(sum))) throw new RangeError("Unrepresentable strip dose");
    return {rows, scales: new Float32Array(brush.load.map(m => m*loss/(sum*h*h)))};
}

export async function createRaster(device, spec) {
    return withBuffers(device, allocate => buildRaster(device, spec, allocate));
}

async function buildRaster(device, spec, allocate) {
    const cells = spec.nx*spec.ny, planes = 1+(spec.colourants?.length ?? 1);
    const data = new Int32Array(capacity*words);
    const weights = new Float64Array(capacity);
    const module = device.createShaderModule({code: `
        struct Strip { origin: vec2i, step: vec2i, low: vec2i, delta: vec2i, count: i32, weight: u32 }
        @group(0) @binding(0) var<storage, read> rows: array<Strip>;
        @group(0) @binding(1) var<storage, read_write> sums: array<atomic<u32>>;
        @group(0) @binding(2) var<storage, read> scales: array<f32>;
        @group(0) @binding(3) var<storage, read_write> dose: array<f32>;

        @compute @workgroup_size(64)
        fn scatter(@builtin(workgroup_id) group: vec3u, @builtin(local_invocation_index) lane: u32) {
            let r = rows[group.x];
            for (var j = i32(lane); j < r.count; j += 64) {
                let residual = (r.low + j*r.delta) >> vec2u(16);
                let xy = (r.origin + j*r.step + residual) >> vec2u(19);
                atomicAdd(&sums[u32(xy.y)*${spec.nx}u+u32(xy.x)], r.weight);
            }
        }

        @compute @workgroup_size(128)
        fn resolve(@builtin(global_invocation_id) gid: vec3u) {
            let i = gid.x;
            if i >= ${cells}u { return; }
            let value = f32(atomicExchange(&sums[i], 0u));
            for (var p = 0u; p < ${planes}u; p++) { dose[p*${cells}u+i] = value*scales[p]; }
        }`});
    const pipelines = await Promise.all(["scatter", "resolve"].map(entryPoint =>
        device.createComputePipelineAsync({layout: "auto", compute: {module, entryPoint}})));
    const buffers = [data.byteLength, 4*cells, 4*planes].map(size => allocate({
        size, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST}));
    let groups;
    return {
        deposit(brush, time, solver) {
            const print = batch(brush, time, data, weights);
            if (!print) return;
            device.queue.writeBuffer(buffers[0], 0, data, 0, print.rows*words);
            device.queue.writeBuffer(buffers[2], 0, print.scales);
            solver.applyRaster((encoder, dose) => {
                groups ??= pipelines.map((pipeline, i) => device.createBindGroup({
                    layout: pipeline.getBindGroupLayout(0),
                    entries: [...buffers, dose].map((buffer, binding) => ({binding, resource: {buffer}}))
                        .slice(i, i ? 4 : 2),
                }));
                const pass = encoder.beginComputePass();
                for (const i of [0, 1]) {
                    pass.setPipeline(pipelines[i]);
                    pass.setBindGroup(0, groups[i]);
                    pass.dispatchWorkgroups(i ? Math.ceil(cells/128) : print.rows);
                }
                pass.end();
            });
        },
    };
}
