// SPDX-License-Identifier: MPL-2.0
import {layout} from "./transport.js";

const shader = `
@group(0) @binding(0) var<storage, read> fields: array<f32>;
@group(0) @binding(1) var<storage, read> bands: array<f32>;
@group(0) @binding(2) var<storage, read_write> image: array<u32>;

fn layer(k: f32, s: f32, paper: f32) -> f32 {
    if k == 0.0 && s == 0.0 { return paper; }
    let g = sqrt(k) * sqrt(k + 2.0 * s);
    var t = 1.0;
    if g > 0.0 { t = tanh(g)/g; }
    let inv = 1.0/(1.0+(k+s)*t);
    let r = s*t*inv;
    let e = exp(-g);
    let tau = (2.0*e/(1.0+e*e))*inv;
    return r + paper*tau*tau/(1.0-r*paper);
}

fn colour(value: vec3f) -> u32 {
    let xyz = value * vec3<f32>(0.9504559271, 1.0, 1.0890577508);
    let linear = clamp(vec3<f32>(dot(xyz, vec3<f32>(3.24096994,-1.53738318,-0.49861076)),
                                 dot(xyz, vec3<f32>(-0.96924364,1.87596750,0.04155506)),
                                 dot(xyz, vec3<f32>(0.05563008,-0.20397696,1.05697151))), vec3<f32>(0), vec3<f32>(1));
    let rgb = select(1.055*pow(linear, vec3<f32>(1.0/2.4))-0.055, 12.92*linear, linear <= vec3<f32>(0.0031308));
    return pack4x8unorm(vec4<f32>(rgb, 1.0));
}

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = gid.x;
    if i >= arrayLength(&image) { return; }
    let base = i * STRIDE;
    var loads: array<array<f32, N>, LAYERS>;
    for (var k = 0u; k < N; k++) {
        let p = base + 2u + k * 4u;
        var deposit = fields[p+2u];
        // With one paint all optical depths commute and can be summed.
        for (var j = 0u; j + 1u < LAYERS; j++) {
            let sealed = fields[base + 3u + 4u*N + j*N + k];
            loads[j][k] = sealed;
            deposit -= sealed;
        }
        loads[LAYERS-1u][k] = fields[p] + fields[p+1u] + max(0.0, deposit);
    }
    var first = 0u;
    if SPARSE {
        first = LAYERS;
        for (var j = 0u; j < LAYERS; j++) {
            for (var k = 0u; k < N; k++) {
                if loads[j][k] != 0.0 { first = min(first, j); }
            }
        }
        if first == LAYERS { image[i] = colour(BACKING); return; }
    }
    var xyz = vec3f(0.0);
    for (var band = 0u; band < 31u; band++) {
        let n = band * (4u + 2u*N);
        var reflectance = bands[n];
        for (var j = first; j < LAYERS; j++) {
            var depth = vec2f(0.0);
            for (var k = 0u; k < N; k++) {
                let offset = n + 4u + k * 2u;
                depth += loads[j][k] * vec2f(bands[offset], bands[offset+1u]);
            }
            reflectance = layer(depth.x, depth.y, reflectance);
        }
        xyz += reflectance * vec3f(bands[n+1u], bands[n+2u], bands[n+3u]);
    }
    image[i] = colour(xyz);
}`;

export async function createRenderer(device, optics, cells, sealedCoats, sparse = false) {
    if (optics.visibility !== 1) throw new Error("Pilot optics requires full pore visibility");
    const paints = optics.spectra ?? [optics];
    const {count, stride, coats} = layout(paints.length, sealedCoats);
    const bandSize = 4 + 2 * count;
    const packed = new Float32Array(31 * bandSize);
    for (let i = 0; i < 31; i++) {
        const depths = paints.flatMap(p => [p.k[i]/optics.scale, p.s[i]/optics.scale]);
        packed.set([optics.backing[i], ...optics.weights[i], ...depths], i * bandSize);
    }
    // Only the unpainted backing is constant over the sheet.
    const backing = [0, 1, 2].map(k => optics.backing.reduce((s, b, i) => s + b*optics.weights[i][k], 0));
    const header = `const N = ${count}u;
        const SPARSE = ${sparse};
        const BACKING = vec3f(${backing});
        const STRIDE = ${stride}u;
        const LAYERS = ${count === 1 ? 1 : coats + 1}u;`;
    const module = device.createShaderModule({code: header + shader, label: "Layered spectral reflectance"});
    const pipeline = await device.createComputePipelineAsync({layout: "auto", compute: {module, entryPoint: "main"}});
    const bands = device.createBuffer({size: packed.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST});
    device.queue.writeBuffer(bands, 0, packed);
    const image = device.createBuffer({size: cells * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC});
    const groups = new WeakMap();
    return {
        image,
        allocatedBufferBytes: image.size + bands.size,
        render(fields) {
            if (!groups.has(fields)) {
                groups.set(fields, device.createBindGroup({layout: pipeline.getBindGroupLayout(0), entries:
                    [fields, bands, image].map((buffer, binding) => ({binding, resource: {buffer}}))}));
            }
            const encoder = device.createCommandEncoder();
            const pass = encoder.beginComputePass();
            pass.setPipeline(pipeline);
            pass.setBindGroup(0, groups.get(fields));
            pass.dispatchWorkgroups(Math.ceil(cells/64));
            pass.end();
            device.queue.submit([encoder.finish()]);
        },
        dispose() { bands.destroy(); image.destroy(); }
    };
}
