// SPDX-License-Identifier: MPL-2.0
import {requestDevice} from "./session.js";
import {createPlayer, play} from "./playback.js";
import {post, snapshot} from "./observation.js";
import {layout} from "./transport.js";

async function run() {
    const input = await (await fetch("bundle")).json();
    const {spec, ticks, checks, hz, variant, software, repeat, auditIndex, paced} = input;
    const canvas = document.createElement("canvas");
    document.body.style.margin = "0";
    document.body.append(canvas);
    const adapter = await navigator.gpu?.requestAdapter({powerPreference: "high-performance"});
    if (!adapter) throw new Error("No WebGPU adapter");
    const {vendor, architecture, device: model, description, isFallbackAdapter} = adapter.info;
    if (Boolean(isFallbackAdapter || architecture === "swiftshader") !== software) {
        throw new Error("Unexpected software/hardware adapter");
    }
    const device = await requestDevice(adapter, variant);
    const failure = new Promise((_, reject) => {
        device.addEventListener("uncapturederror", e => reject(e.error));
        device.lost.then(reason => reject(new Error(reason.message)));
    });
    const cells = spec.nx*spec.ny;
    const bytes = cells*4*layout(spec.colourants?.length ?? 1, spec.coats).stride;
    const timing = {adapter: {vendor, architecture, model, description, isFallbackAdapter}, warm_samples: []};

    async function trial(mode, last) {
        const t = performance.now();
        const player = await createPlayer(device, canvas, input, variant);
        try {
            await device.queue.onSubmittedWorkDone();
            const setup_ms = performance.now()-t;
            if (mode === "timed") {
                const viewport = [innerWidth, innerHeight, devicePixelRatio];
                timing.viewport ??= viewport;
                if (viewport.some((v, i) => timing.viewport[i] !== v)) throw new Error("Viewport changed between runs");
                if (paced && (document.hidden || innerWidth < spec.nx || innerHeight < spec.ny)) {
                    throw new Error("Paced playback requires a visible viewport large enough for the sheet");
                }
            }
            timing.explicit_gpu_bytes = player.bytes;
            let final;
            const frames = await play(device, player, hz, checks[last], paced && mode === "timed", async (tick, frame) => {
                final = frame;
                if (mode === "diagnostic" && checks.includes(tick)) {
                    await player.check();
                    await snapshot(device, frame.fields, frame.image, cells, bytes, null, player.reservoirs(),
                                   "frame/"+checks.indexOf(tick));
                }
            });
            if (mode !== "diagnostic") {
                await player.check();
                await snapshot(device, final.fields, final.image, cells, bytes, null, player.reservoirs(), "audit/"+last);
            }
            // Separate control after the audit. Re-submit the same final image
            // for one second without brush, transport or spectral rendering.
            if (paced && mode === "timed" && timing.warm_samples.length === repeat-1) {
                timing.redraw = await play(device, {draw: player.redraw}, hz, hz, true);
            }
            return {setup_ms, frames, completed_ms: frames.at(-1).done_ms};
        } finally { player.dispose(); }
    }
    async function measure() {
        const last = checks.length-1;
        if (checks[last] !== ticks.length) throw new Error("Missing final check");
        timing.cold_setup_ms = (await trial("diagnostic", last)).setup_ms;
        await trial("warmup", last);
        for (let r = 0; r < repeat; r++) timing.warm_samples.push(await trial("timed", last));
        await trial("prefix", auditIndex);
    }
    try {
        device.pushErrorScope("validation");
        await Promise.race([measure(), failure]);
        const error = await device.popErrorScope();
        if (error) throw new Error(error.message);
        await post("result", JSON.stringify(timing));
    }
    finally { device.destroy(); }
}
run().catch(error => post("error", String(error.stack || error.message || error)));
