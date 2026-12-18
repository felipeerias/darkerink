// SPDX-License-Identifier: MPL-2.0
import {post} from "./observation.js";
import * as sweeps from "./candidates/sweeps/index.js";
import * as unsplit from "./candidates/unsplit/index.js";

const checks = [];
function assert(condition, description) {
    if (!condition) throw new Error(description);
    checks.push(description);
}

async function rejected(promise, message) {
    try { await promise; } catch (error) {
        if (!error.message.includes(message)) throw error;
        checks.push("Rejected " + message);
        return;
    }
    throw new Error("Expected rejection for " + message);
}

async function read(device, buffer) {
    const copy = device.createBuffer({size: buffer.size, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ});
    try {
        const encoder = device.createCommandEncoder();
        encoder.copyBufferToBuffer(buffer, 0, copy, 0, copy.size);
        device.queue.submit([encoder.finish()]);
        await copy.mapAsync(GPUMapMode.READ);
        return new Float32Array(copy.getMappedRange().slice(0));
    } finally { copy.destroy(); }
}

async function failures(device, spec) {
    const n = spec.nx*spec.ny;
    const water = new Float32Array(n), pigment = new Float32Array(n);
    water[2] = spec.paper.capacity_ug_mm2+5;
    for (const backend of [sweeps, unsplit]) {
        const solver = await backend.create(device, spec);
        try {
            solver.apply(water, pigment, true);
            await rejected(solver.status.check(), "pore overflow");
        } finally { solver.dispose(); }
    }

    // Force the exact non-convergence branch on an isolated shader build.
    const original = globalThis.fetch;
    globalThis.fetch = async (url, options) => {
        const response = await original(url, options);
        if (!String(url).endsWith("/relief.wgsl")) return response;
        return new Response((await response.text()).replace("attempt < 12u", "attempt < 0u"));
    };
    let solver;
    try {
        const paper = {...spec.paper, infiltration_per_s: 0, evaporation_ug_mm2_s: 0};
        solver = await sweeps.create(device, {...spec, paper, surface: new Float32Array(n*2)}, {parallel:true});
    } finally { globalThis.fetch = original; }
    try {
        water[2] = 2;
        pigment[2] = 1;
        solver.apply(water, pigment);
        const initial = await read(device, solver.pack());
        solver.advance(.01);
        await rejected(solver.status.check(), "spill solve failed");
        const after = await read(device, solver.pack());
        assert(initial.every((v, i) => v === after[i]), "Rejected line transfers leave fields unchanged");
    } finally { solver.dispose(); }
}

async function run() {
    const bundle = await (await fetch("bundle")).json();
    const adapter = await navigator.gpu?.requestAdapter({powerPreference:"high-performance"});
    if (!adapter) throw new Error("No WebGPU adapter available");
    const {vendor, architecture, isFallbackAdapter} = adapter.info;
    if (Boolean(isFallbackAdapter || architecture === "swiftshader") !== bundle.software)
        throw new Error("Wrong adapter class");
    const device = await adapter.requestDevice();
    try {
        device.pushErrorScope("validation");
        const spec = {...bundle.spec, colourant: {...bundle.spec.colourant, capture_per_s:0}};
        await failures(device, spec);
        const error = await device.popErrorScope();
        if (error) throw new Error(error.message);
        await post("smoke", JSON.stringify({adapter: vendor+" "+architecture, checks}));
    } finally { device.destroy(); }
}
run().catch(error => post("error", String(error.stack || error.message || error)));
