// SPDX-License-Identifier: MPL-2.0
import {createPainting, resolveActions} from "./painting.js";
import {createRenderer} from "./optics.js";
import {screen} from "./screen.js";
import {createRaster} from "./raster.js";

const now = () => performance.now();
const vsync = () => new Promise(resolve => requestAnimationFrame(resolve));
const sheets = new WeakMap();

// Only immutable, unpainted sheet data is shared across independent trials.
async function readPaper(surface, cells) {
    if (!sheets.has(surface)) {
        const response = await fetch(surface.url);
        if (!response.ok) throw new Error("Cannot load the paper surface");
        const bytes = await response.arrayBuffer();
        const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
        if (bytes.byteLength !== 8*cells ||
            Array.from(hash, b => b.toString(16).padStart(2, "0")).join("") !== surface.sha256) {
            throw new Error("Paper input differs from the requested grid or specimen");
        }
        sheets.set(surface, new Float32Array(bytes));
    }
    return sheets.get(surface);
}

// Every request advances exactly one scheduled pose and draws the entire
// sheet. Keep the preview and the timed path on the same submission code.
export async function createPlayer(device, canvas, input, variant) {
    const {spec, optics, ticks} = input;
    const backend = await import(`./candidates/${variant.solver}/index.js`);
    const cells = spec.nx*spec.ny;
    const sheet = spec.surface ? {...spec, surface: await readPaper(spec.surface, cells)} : spec;
    const solver = await backend.create(device, sheet, variant);
    const renderer = await createRenderer(device, optics, cells, spec.coats, variant.sparse, solver.surface);
    const present = await screen(device, spec, renderer.image, canvas, solver.status.buffer);
    const raster = variant.raster ? await createRaster(device, spec) : null;
    const painting = createPainting(solver, {...input, times: ticks}, resolveActions(input.actions, spec), raster);
    let fields;
    return {
        bytes: solver.allocatedBufferBytes + renderer.allocatedBufferBytes + (raster?.bytes ?? 0),
        async draw(i) {
            const start = now();
            const time = await painting.advanceThrough(ticks[i]);
            if (time !== ticks[i]) throw new Error("Missed physical stop");
            const advanced = now();
            fields = await solver.pack();
            renderer.render(fields);
            present(fields);
            return {fields, image: renderer.image, start, advanced, submitted: now()};
        },
        redraw() {
            const start = now();
            present(fields);
            return {start, advanced: start, submitted: now()};
        },
        check: solver.status.check,
        reservoirs: painting.reservoirs,
        dispose() { raster?.dispose(); renderer.dispose(); solver.dispose(); },
    };
}

// In paced mode bound the queue to two outstanding frames. In serial mode
// fence every frame to reveal service time without the refresh-rate ceiling.
export async function play(device, player, hz, count, paced, observe) {
    const rows = [], pending = [];
    let origin, first;
    for (let i = 0; i < count; i++) {
        if (pending.length === (paced ? 2 : 1)) await pending.shift();
        if (paced) {
            let stamp = await vsync();
            origin ??= stamp;
            while (stamp < origin+i*1000/hz-0.5) stamp = await vsync();
            if (document.hidden) throw new Error("Playback hidden");
        }
        const frame = await player.draw(i);
        first ??= frame.start;
        const record = {tick: i+1, start_ms: frame.start-first,
            advance_js_ms: frame.advanced-frame.start, submit_ms: frame.submitted-frame.start};
        rows.push(record);
        pending.push(device.queue.onSubmittedWorkDone().then(() => {
            record.done_ms = now()-first;
        }));
        if (observe) await observe(i+1, frame);
    }
    await Promise.all(pending);
    return rows;
}
