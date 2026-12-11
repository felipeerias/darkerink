// SPDX-License-Identifier: MPL-2.0
// The pilot has one optically active species and unit pore visibility.
// Identical K:S ratios compose into one finite layer on the paper backing.
const shader = `
@group(0) @binding(0) var<storage, read> fields: array<f32>;
@group(0) @binding(1) var<storage, read> bands: array<f32>;
@group(0) @binding(2) var<storage, read_write> image: array<u32>;

@compute @workgroup_size(64)
fn main(@builtin(global_invocation_id) gid: vec3<u32>) {
    let i = gid.x;
    if (i >= arrayLength(&image)) { return; }
    let base = i * 8u;
    let load = fields[base+2u] + fields[base+3u] + fields[base+4u];
    var xyz = vec3<f32>(0.0);
    for (var band = 0u; band < 31u; band++) {
        let n = band * 6u;
        let k = load * bands[n];
        let s = load * bands[n+1u];
        let paper = bands[n+2u];
        let g = sqrt(k) * sqrt(k + 2.0 * s);
        var t = 1.0;
        if (g > 0.0) { t = tanh(g)/g; }
        let inv = 1.0/(1.0+(k+s)*t);
        let r = s*t*inv;
        let e = exp(-g);
        let tau = (2.0*e/(1.0+e*e))*inv;
        let reflectance = r + paper*tau*tau/(1.0-r*paper);
        xyz += reflectance * vec3<f32>(bands[n+3u], bands[n+4u], bands[n+5u]);
    }
    xyz *= vec3<f32>(0.9504559271, 1.0, 1.0890577508);
    let linear = clamp(vec3<f32>(dot(xyz, vec3<f32>(3.24096994,-1.53738318,-0.49861076)),
                                 dot(xyz, vec3<f32>(-0.96924364,1.87596750,0.04155506)),
                                 dot(xyz, vec3<f32>(0.05563008,-0.20397696,1.05697151))), vec3<f32>(0), vec3<f32>(1));
    let rgb = select(1.055*pow(linear, vec3<f32>(1.0/2.4))-0.055, 12.92*linear, linear <= vec3<f32>(0.0031308));
    image[i] = pack4x8unorm(vec4<f32>(rgb, 1.0));
}`;

export async function createRenderer(device, optics, cells) {
    if (optics.visibility !== 1) throw new Error("Pilot optics requires full pore visibility");
    const packed = new Float32Array(31 * 6);
    for (let i = 0; i < 31; i++) {
        packed.set([optics.k[i]/optics.scale, optics.s[i]/optics.scale,
                    optics.backing[i], ...optics.weights[i]], i * 6);
    }
    const module = device.createShaderModule({code: shader, label: "single-pigment spectral reflectance"});
    const pipeline = await device.createComputePipelineAsync({layout: "auto", compute: {module, entryPoint: "main"}});
    const bands = device.createBuffer({size: packed.byteLength, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST});
    device.queue.writeBuffer(bands, 0, packed);
    const image = device.createBuffer({size: cells * 4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC});
    const groups = new WeakMap();
    return {
        image,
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
