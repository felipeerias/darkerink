// SPDX-License-Identifier: MPL-2.0
import {layout} from "./transport.js";

// Copy packed sRGB directly to the canvas on the GPU. No CPU pixel readback.
export async function screen(device, spec, image, canvas) {
    const format = navigator.gpu.getPreferredCanvasFormat();
    const count = spec.colourants?.length ?? 1;
    const {stride} = layout(count, spec.coats);
    const module = device.createShaderModule({code: `
        @group(0) @binding(0) var<storage, read> rgb: array<u32>;
        @group(0) @binding(1) var<storage, read> fields: array<f32>;
        @vertex fn vertex(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
            let triangle = array(vec2f(-1,-1), vec2f(3,-1), vec2f(-1,3));
            return vec4f(triangle[i], 0, 1);
        }
        @fragment fn fragment(@builtin(position) xy: vec4f) -> @location(0) vec4f {
            let i = u32(xy.y)*${spec.nx}u + u32(xy.x);
            if fields[${stride}u*i + ${3+4*count}u] < 0.0 { return vec4f(1, 0, 0, 1); }
            return unpack4x8unorm(rgb[i]);
        }`});
    const pipeline = await device.createRenderPipelineAsync({layout: "auto",
        vertex: {module, entryPoint: "vertex"}, fragment: {module, entryPoint: "fragment", targets: [{format}]}});
    const groups = new WeakMap();
    let context;
    return fields => {
        if (!groups.has(fields)) {
            groups.set(fields, device.createBindGroup({layout: pipeline.getBindGroupLayout(0),
                entries: [image, fields].map((buffer, binding) => ({binding, resource: {buffer}}))}));
        }
        // Resizing or configuring clears the canvas. Keep the previous frame
        // through async setup and make any necessary changes on the first draw.
        if (!context) {
            if (canvas.width !== spec.nx) canvas.width = spec.nx;
            if (canvas.height !== spec.ny) canvas.height = spec.ny;
            context = canvas.getContext("webgpu");
            const current = context.getConfiguration?.();
            if (!current || current.device !== device || current.format !== format) {
                context.configure({device, format});
            }
        }
        const encoder = device.createCommandEncoder();
        const pass = encoder.beginRenderPass({colorAttachments: [{view: context.getCurrentTexture().createView(),
            clearValue: [1,1,1,1], loadOp: "clear", storeOp: "store"}]});
        pass.setPipeline(pipeline);
        pass.setBindGroup(0, groups.get(fields));
        pass.draw(3);
        pass.end();
        device.queue.submit([encoder.finish()]);
    };
}
