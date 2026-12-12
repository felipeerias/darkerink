// SPDX-License-Identifier: MPL-2.0
import {Brush} from "./brush.js";
import {createPainting} from "./painting.js";
import {createRenderer} from "./optics.js";
import {layout} from "./transport.js";

const get = id => document.getElementById(id);
const canvas = document.querySelector("canvas"), progress = document.querySelector("progress");
const study = get("study"), engine = get("engine"), play = get("play"), reset = get("reset");
const notes = {
    "wet-cross-flat": "Ultramarine goes down first. Watch the lemon yellow meet the wet blue band.",
    simultaneous: "Two loaded brushes move together. The pigments share one film of water.",
    "brush-turn-edge": "A carbon brush enters from the left, presses into the bend and lifts before touching down again.",
    "brush-deposit-only": "The same ink stroke with flow, capture and evaporation disabled. Only contact changes the mark.",
    sketch: "Draw with a pen, mouse or touch. Each stroke starts with a fresh load. Red pixels mark cells beyond eight dry coats.",
};
const tick = 1/64;
let paint = 0, pointer, live, running = false, restart = true;

function fail(error) {
    running = false;
    play.disabled = reset.disabled = true;
    get("failure").hidden = false;
    get("failure").textContent = error.message || String(error);
}

// Copy packed sRGB directly to the canvas on the GPU. No CPU pixel readback.
async function screen(device, spec, image) {
    const context = canvas.getContext("webgpu");
    const format = navigator.gpu.getPreferredCanvasFormat();
    const count = spec.colourants?.length ?? 1;
    const {stride} = layout(count, spec.coats);
    canvas.width = spec.nx;
    canvas.height = spec.ny;
    context.configure({device, format});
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
    return fields => {
        if (!groups.has(fields)) {
            groups.set(fields, device.createBindGroup({layout: pipeline.getBindGroupLayout(0),
                entries: [image, fields].map((buffer, binding) => ({binding, resource: {buffer}}))}));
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

// Queue input in physical time. The same samples are consumed in the same
// order even if several fixed ticks fall between screen refreshes.
function sketch(solver, spec) {
    let time = 0, brush, last, started = false;
    const events = [];
    function sample(e, kind, time) {
        const r = canvas.getBoundingClientRect();
        const x = (e.clientX-r.left)*16/r.width, y = (e.clientY-r.top)*12/r.height;
        const depth = e.pointerType === "pen" ? 0.3+2.4*e.pressure : 1.7;
        events.push({time, kind, x, y, depth, paint});
    }
    async function advanceThrough(target) {
        while (time+tick <= target) {
            const end = time+tick;
            while (events.length && events[0].time <= end) {
                const ev = events.shift();
                if (ev.kind === "down") {
                    const pigment = [0, 0, 0];
                    pigment[ev.paint] = [7.2, 9.6, 21][ev.paint];
                    brush = new Brush(spec, {points: [[time, ev.x, ev.y, 0]], turning: true,
                        water: ev.paint === 2 ? 210 : 350, pigment, dwell: 1, transfer: 7});
                }
                last = ev;
                // Preserve a short tap and a release even between two ticks.
                if (ev.kind !== "move") break;
            }
            if (brush) {
                const dose = brush.moveTo([end, last.x, last.y, last.kind === "up" ? 0 : last.depth]);
                if (dose) {
                    await solver.apply(dose.water, dose.pigment);
                    started = true;
                }
                if (last.kind === "up") brush = null;
            }
            if (started) await solver.advance(tick);
            time = end;
        }
        return time;
    }
    return {sample, advanceThrough, reservoirs: () => brush?.remaining() ?? []};
}

function requestReset() {
    restart = true;
    running = false;
    pointer = live = null;
    play.disabled = reset.disabled = true;
}
study.onchange = engine.onchange = reset.onclick = requestReset;
for (const button of document.querySelectorAll("#paints button")) {
    button.onclick = () => {
        paint = Number(button.dataset.paint);
        for (const other of button.parentElement.children) other.setAttribute("aria-pressed", other === button);
    };
}

async function main() {
    const adapter = await navigator.gpu?.requestAdapter({powerPreference: "high-performance"});
    if (!adapter) throw new Error("WebGPU is unavailable. Open this loopback address in a WebGPU-enabled browser.");
    const device = await adapter.requestDevice();
    device.lost.then(info => fail(new Error("WebGPU device lost. " + info.message)));
    device.addEventListener("uncapturederror", e => fail(e.error));
    const info = adapter.info;
    get("device").textContent = "WebGPU · " + ([info.vendor, info.architecture].filter(Boolean).join(" ") || "local adapter");
    const cases = await (await fetch("inputs.json")).json();
    let solver, renderer, present, painting, previous, time, elapsed, total, channels;
    function event(e, kind) {
        if (!live || !running) return;
        if (kind === "down" && pointer == null && e.button === 0) {
            pointer = e.pointerId;
            canvas.setPointerCapture(pointer);
        }
        if (pointer !== e.pointerId) return;
        live.sample(e, kind, elapsed+Math.min(0.1, Math.max(0, e.timeStamp-previous)/1000));
        if (kind === "up") pointer = null;
    }
    canvas.onpointerdown = e => event(e, "down");
    canvas.onpointermove = e => event(e, "move");
    canvas.onlostpointercapture = canvas.onpointerup = canvas.onpointercancel = e => event(e, "up");
    play.onclick = () => {
        if (time === total) return requestReset();
        running = !running;
        play.textContent = running ? "Pause" : "Play";
        previous = performance.now();
    };
    async function start() {
        restart = false;
        solver?.dispose();
        renderer?.dispose();
        const name = study.value, drawing = name === "sketch";
        const backend = await import(`./candidates/${engine.value}/index.js`);
        const bundle = cases[name];
        // Fine brush intervals can rewet a fringe several times during a fold.
        const spec = {...bundle.spec, step: 1/32, coats: 8};
        channels = (spec.colourants?.length ?? 1)+1;
        solver = await backend.create(device, spec);
        renderer = await createRenderer(device, bundle.optics, spec.nx*spec.ny, spec.coats);
        present = await screen(device, spec, renderer.image);
        if (restart) return;
        live = drawing ? sketch(solver, spec) : null;
        elapsed = time = 0;
        total = drawing ? Infinity : 12;
        const times = [...bundle.times.filter(t => t < total), total];
        painting = live ?? createPainting(solver, {...bundle, spec, times, brushStep: tick, idleStep: 1/8}, []);
        progress.hidden = play.hidden = drawing;
        get("paints").hidden = !drawing;
        canvas.classList.toggle("draw", drawing);
        get("note").textContent = notes[name];
        get("grid").textContent = `Flat sheet · 16 × 12 mm · ${spec.nx} × ${spec.ny} cells`;
        reset.textContent = drawing ? "Clear sheet" : "Restart";
        play.textContent = "Pause";
        reset.disabled = play.disabled = false;
        previous = performance.now();
        running = true;
    }
    async function draw(now) {
        if (restart) {
            await start();
            now = previous;
        }
        if (!running || restart) return;
        elapsed = Math.min(total, elapsed + Math.min(0.1, Math.max(0, now-previous)/1000));
        previous = now;
        time = await painting.advanceThrough(elapsed);
        const fields = await solver.pack();
        renderer.render(fields);
        present(fields);
        const loads = Array.from(painting.reservoirs()).filter((_, i) => i%channels === 0);
        get("load").textContent = loads.length ? "Water left · " + loads.map(x => x.toFixed(1)).join(" / ") + " µg" : "";
        progress.value = time/total;
        get("clock").textContent = time.toFixed(2) + " s";
        if (time === total) {
            running = false;
            play.textContent = "Replay";
        }
        await device.queue.onSubmittedWorkDone();
    }
    function frame(now) {
        draw(now).then(() => requestAnimationFrame(frame), fail);
    }
    requestAnimationFrame(frame);
}
main().catch(fail);
