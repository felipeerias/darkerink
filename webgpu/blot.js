// SPDX-License-Identifier: MPL-2.0
// Only allocate a removal ledger for workloads that can blot. Both existing
// candidates expose their live packed fields. Unsplit also tracks a fine
// part of the film, which must be rebased when the film is depleted.
export async function createBlotter(device, cells, count, stride, compensated = false) {
    const shader = `
@group(0) @binding(0) var<storage, read_write> sheet: array<f32>;
@group(0) @binding(1) var<storage, read> demand: array<f32>;
@group(0) @binding(2) var<storage, read_write> removed: array<f32>;
${compensated ? "@group(0) @binding(3) var<storage, read_write> history: array<vec4u>;" : ""}

@compute @workgroup_size(64)
fn blot(@builtin(global_invocation_id) gid: vec3u) {
    let i = gid.x;
    let cells = arrayLength(&demand);
    if i >= cells { return; }
    let base = i * ${stride}u;
    let water = sheet[base];
    let taken = min(water, demand[i]);
    if taken <= 0.0 { return; }
    let film = water - taken;
    sheet[base] = film;
    removed[i] += taken;
    ${compensated ? `let anchor = bitcast<f32>(bitcast<u32>(film) & 0xfffff000u);
    history[i].x = bitcast<u32>(film - anchor);` : ""}
    for (var k = 0u; k < ${count}u; k++) {
        let slot = base + 2u + k*4u;
        let mass = sheet[slot];
        let loss = mass * (taken / water);
        sheet[slot] = select(mass - loss, mass * (film / water), taken > 0.5*water);
        removed[(1u+k)*cells+i] += loss;
    }
}`;
    const module = device.createShaderModule({label: "Surface blot", code: shader});
    const pipeline = await device.createComputePipelineAsync({layout: "auto", compute: {module, entryPoint: "blot"}});
    const demand = device.createBuffer({size: cells*4, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST});
    const lifted = device.createBuffer({size: cells*4*(count+1), usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC});
    return {
        lifted, buffers: [demand, lifted],
        apply(water, fields, history) {
            if (water.length !== cells) throw new Error("Blot dimensions differ");
            device.queue.writeBuffer(demand, 0, water);
            const buffers = [fields, demand, lifted];
            if (compensated) buffers.push(history);
            const encoder = device.createCommandEncoder();
            const pass = encoder.beginComputePass();
            pass.setPipeline(pipeline);
            pass.setBindGroup(0, device.createBindGroup({
                layout: pipeline.getBindGroupLayout(0),
                entries: buffers.map((buffer, binding) => ({binding, resource: {buffer}})),
            }));
            pass.dispatchWorkgroups(Math.ceil(cells/64));
            pass.end();
            device.queue.submit([encoder.finish()]);
        }
    };
}
