// SPDX-License-Identifier: MPL-2.0
import {createPainting, resolveActions} from "./painting.js";
import {createSession, requestDevice} from "./session.js";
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

    // Force each non-convergence branch on an isolated shader build.
    for (const [loop, message] of [["attempt < 12u", "spill solve failed"],
                                    ["iteration < 1024u", "outflow limiter failed"]]) {
        await rejectedLine(device, spec, loop, message);
    }
}

async function rejectedLine(device, spec, loop, message) {
    const n = spec.nx*spec.ny;
    const water = new Float32Array(n), pigment = new Float32Array(n);
    const original = globalThis.fetch;
    globalThis.fetch = async (url, options) => {
        const response = await original(url, options);
        if (!String(url).endsWith("/relief.wgsl")) return response;
        return new Response((await response.text()).replace(loop, "false"));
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
        await rejected(solver.status.check(), message);
        const after = await read(device, solver.pack());
        assert(initial.every((v, i) => v === after[i]), "Rejected line transfers leave fields unchanged");
    } finally { solver.dispose(); }
}

async function edgeCases(device, spec) {
    const {nx, ny, spacing} = spec;
    const n = nx*ny, capacity = spec.paper.capacity_ug_mm2;
    const paper = {...spec.paper, evaporation_ug_mm2_s:0, infiltration_per_s:0, surface_diffusivity_mm2_s:1};
    const config = {...spec, paper, step:.1, lifting:true};
    const zero = new Float32Array(n);
    for (const [backend, parallel] of [[unsplit,false], [sweeps,false], [sweeps,true]]) {
        const solver = await backend.create(device, config, {parallel});
        try {
            const rect = [0,0,nx*spacing,ny*spacing];
            const actions = [capacity-2, 7].map(loading => ({rect, loading, time:0, layer:"pore"}));
            const painting = createPainting(solver, {spec:config, times:[0]}, resolveActions(actions, config));
            await painting.advanceThrough(0);
            await solver.status.check();
            const state = await read(device, solver.pack());
            assert(state[0] === 5 && state[1] === capacity, "Prewet fills available pores then spills");
        } finally { solver.dispose(); }
    }

    const at = nx*3+4;
    async function blotted(force) {
        const solver = await unsplit.create(device, config);
        try {
            const demand = new Float32Array(n);
            demand[at] = 1;
            const water = new Float32Array(n).fill(4);
            if (force) {
                solver.apply(demand, zero);
                water[at]--;
            }
            solver.apply(water, zero);
            solver.lift(demand);
            solver.advance(.05);
            await solver.status.check();
            return await read(device, solver.pack());
        } finally { solver.dispose(); }
    }
    const ordinary = await blotted(false);
    const spatial = await blotted(true);
    assert(ordinary[at*8] > 3 && ordinary.every((v,i) => v === spatial[i]), "Local blot restarts spatial flow");

    async function swept(dt) {
        const solver = await sweeps.create(device, config, {parallel:true});
        try {
            const water = new Float32Array(n);
            water[at] = 10;
            solver.apply(water, zero);
            solver.advance(dt);
            solver.advance(.1);
            await solver.status.check();
            return await read(device, solver.pack());
        } finally { solver.dispose(); }
    }
    const exact = await swept(.1), tail = await swept(.4-.3);
    assert(exact.every((v,i) => v === tail[i]), "Wet sweep order survives a rounded boundary");
}

async function coatOverflow(device, input) {
    const paper = {...input.spec.paper, evaporation_ug_mm2_s: 10, infiltration_per_s: 0,
        surface_diffusivity_mm2_s: 0, pore_diffusivity_mm2_s: 0};
    const colourants = input.spec.colourants.map(p => ({...p, release_per_s: 0}));
    const spec = {...input.spec, paper, colourants, step: 1, coats: 1};
    const times = [0, 1, 2];
    const actions = times.map(time => ({time, indices: [1], water: [1], pigment: [1, 0]}));
    for (const solver of ["sweeps", "unsplit"]) {
        const painting = await createSession(device, {spec, optics: input.optics, times, actions}, {solver});
        try {
            await painting.advanceThrough(1);
            await painting.check();
            await painting.advanceThrough(2);
            await rejected(painting.check(), "coat overflow");
            await rejected(painting.render(), "coat overflow");
        } finally { painting.dispose(); }
    }
}

async function sessions(device, input, relief, carbon) {
    const variant = {solver: "sweeps", parallel: true, raster: true, sparse: true};
    const canvas = document.createElement("canvas");
    const first = await createSession(device, input, variant);
    const second = await createSession(device, input, variant);
    const time = input.times[35];
    async function draw(session) {
        const present = await session.presenter(canvas);
        await session.advanceThrough(time);
        await session.render();
        present();
        await session.check();
        return new Uint32Array((await read(device, session.image)).buffer);
    }
    try {
        await rejected(first.advanceThrough(-1), "Invalid painting time");
        const before = await draw(first);
        assert(before.some(pixel => pixel !== before[0]), "Strip raster made a mark");
        first.dispose();
        first.dispose();
        await rejected(first.render(), "disposed");
        const after = await draw(second);
        assert(before.every((pixel,i) => pixel === after[i]), "Same-device replay is independent");
        assert(canvas.width === input.spec.nx && canvas.height === input.spec.ny, "Presenter sets grid size");
    } finally {
        first.dispose();
        second.dispose();
    }
    for (const study of [relief, carbon]) {
        const painting = await createSession(device, study, variant, {lightPaper: true});
        try {
            const image = await draw(painting);
            assert(image.some(pixel => pixel !== image[0]), study === relief ?
                "Rendered two pigments on relief" : "Rendered carbon on a pore prewet");
        } finally { painting.dispose(); }
    }
    for (const solver of ["unsplit", "sweeps"]) {
        const painting = await createSession(device, input, {solver});
        try { await draw(painting); }
        finally { painting.dispose(); }
        checks.push("Rendered ordinary brush with " + solver);
    }
}

async function run() {
    const bundle = await (await fetch("bundle")).json();
    const adapter = await navigator.gpu?.requestAdapter({powerPreference:"high-performance"});
    if (!adapter) throw new Error("No WebGPU adapter available");
    const {vendor, architecture, isFallbackAdapter} = adapter.info;
    if (Boolean(isFallbackAdapter || architecture === "swiftshader") !== bundle.software)
        throw new Error("Wrong adapter class");
    const device = await requestDevice(adapter, {solver: "sweeps", parallel: true});
    try {
        device.pushErrorScope("validation");
        const spec = {...bundle.spec, colourant: {...bundle.spec.colourant, capture_per_s:0}};
        await failures(device, spec);
        await edgeCases(device, spec);
        await coatOverflow(device, bundle.example);
        await sessions(device, bundle.example, bundle.relief, bundle.carbon);
        const error = await device.popErrorScope();
        if (error) throw new Error(error.message);
        await post("smoke", JSON.stringify({adapter: vendor+" "+architecture, checks}));
    } finally { device.destroy(); }
}
run().catch(error => post("error", String(error.stack || error.message || error)));
