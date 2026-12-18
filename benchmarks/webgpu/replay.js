// SPDX-License-Identifier: MPL-2.0
import {createSession, describe} from "./session.js";
import {resolveActions} from "./painting.js";
import {layout} from "./transport.js";
import {createRenderer} from "./optics.js";
import {post, snapshot} from "./observation.js";

async function main() {
    const response = await fetch("bundle");
    if (!response.ok) throw new Error("Input bundle unavailable");
    const bundle = await response.json();
    const {spec, times, optics, actions, candidate, repeat, software, auditIndex} = bundle;
    const variant = bundle.variant ?? {solver: candidate, parallel: !!spec.surface};
    if (candidate !== variant.solver) throw new Error("Mismatched solver selection");
    const {requirements, capabilities} = await describe(variant);
    const {count, stride, coats} = layout(spec.colourants?.length ?? 1, spec.coats);
    if (count > capabilities.maxActivePigments || coats > capabilities.maxSealedCoats) {
        throw new Error("Candidate does not support this pigment or coat count");
    }
    if (spec.lifting && !capabilities.lift) throw new Error("Candidate cannot blot");
    const fieldBytes = spec.nx * spec.ny * stride * 4;
    if (!navigator.gpu) throw new Error("This browser did not expose WebGPU");
    const adapter = await navigator.gpu.requestAdapter({powerPreference: "high-performance"});
    if (!adapter) throw new Error("No WebGPU adapter. Try --windowed on a desktop or --software for a software benchmark.");
    const info = adapter.info;
    const identity = {vendor: info.vendor, architecture: info.architecture, device: info.device,
                      description: info.description, isFallbackAdapter: info.isFallbackAdapter};
    if (!software && info.isFallbackAdapter) throw new Error("Chromium selected a fallback adapter. Use --software for a labelled software run.");
    if (software && !info.isFallbackAdapter && info.architecture !== "swiftshader") throw new Error("The browser did not select the requested software adapter");
    const device = await adapter.requestDevice(requirements);
    let lost;
    const loss = new Promise((_, reject) => { lost = reject; });
    device.lost.then(reason => {
        if (reason.reason !== "destroyed") lost(new Error("GPU device lost: " + reason.message));
    });
    device.addEventListener("uncapturederror", event => lost(event.error));

    async function replay() {
        const cells = spec.nx * spec.ny;
        const doses = resolveActions(actions, spec);
        if (spec.surface) spec.surface = new Float32Array(spec.surface);
        const setup = performance.now();
        const renderer = await createRenderer(device, optics, cells, spec.coats, variant.sparse);
        const opticsSetupMs = performance.now() - setup;
        const liftBytes = spec.lifting ? 4*cells*(count+1) : 0;
        const samples = [];
        let solverBufferBytes;
        async function trial(mode, last) {
            const init = performance.now();
            const painting = await createSession(device, bundle, variant, {renderer, impulses: doses});
            try {
                solverBufferBytes = painting.solverBytes;
                if (!Number.isSafeInteger(solverBufferBytes) || solverBufferBytes < 1) throw new Error("Missing candidate buffer inventory");
                await device.queue.onSubmittedWorkDone();
                const start = performance.now();
                if ((painting.lifted?.size ?? 0) !== liftBytes) throw new Error("Missing or unexpected blot ledger");
                let advanceMs = 0, renderMs = 0, exportMs = 0, fields;
                let redraw = 0;
                for (let i = 0; i <= last; i++) {
                    const target = times[i];
                    const advancing = performance.now();
                    // Poll the brush clock as a 60 Hz host during the independent
                    // prefix audit. Same bytes required as checkpoint-only replay.
                    if (mode === "audit" && bundle.strokes) {
                        while (redraw/60 < target) await painting.advanceThrough(redraw++/60);
                    }
                    await painting.advanceThrough(target);
                    if (mode === "diagnostic") {
                        await device.queue.onSubmittedWorkDone();
                        advanceMs += performance.now() - advancing;
                    }
                    const rendering = performance.now();
                    fields = await painting.render();
                    if (mode === "diagnostic") {
                        await device.queue.onSubmittedWorkDone();
                        renderMs += performance.now() - rendering;
                        const exporting = performance.now();
                        await painting.check();
                        await snapshot(device, fields, renderer.image, cells, fieldBytes, painting.lifted, painting.reservoirs(), `frame/${i}`);
                        exportMs += performance.now() - exporting;
                    }
                }
                await device.queue.onSubmittedWorkDone();
                const completedMs = performance.now() - start;
                if (mode !== "diagnostic") {
                    await painting.check();
                    await snapshot(device, fields, renderer.image, cells, fieldBytes, painting.lifted, painting.reservoirs(), `audit/${last}`);
                }
                return {setup_ms: start-init, completed_ms: completedMs, advance_ms: advanceMs,
                        render_ms: renderMs, export_ms: exportMs};
            } finally { painting.dispose(); }
        }
        try {
            const diagnostic = await trial("diagnostic", times.length-1);
            await trial("warmup", times.length-1);
            for (let r = 0; r < repeat; r++) {
                const timing = await trial("timed", times.length-1);
                samples.push({setup_ms: timing.setup_ms, completed_ms: timing.completed_ms});
            }
            // Audit a warm uninterrupted prefix, including a wet physics step for finite-drop.
            await trial("audit", auditIndex);
            return {adapter: identity, browser: navigator.userAgent, features: [...device.features],
                    optics_setup_ms: opticsSetupMs, diagnostic, warm_samples: samples, prefix_audit_index: auditIndex,
                    variant, capabilities, requirements,
                    solver_buffer_bytes: solverBufferBytes, renderer_buffer_bytes: renderer.allocatedBufferBytes,
                    diagnostic_staging_bytes: fieldBytes + cells * 4 + liftBytes};
        } finally { renderer.dispose(); }
    }
    try {
        device.pushErrorScope("validation");
        const result = await Promise.race([replay(), loss]);
        const validation = await device.popErrorScope();
        if (validation) throw new Error(validation.message);
        await post("result", JSON.stringify(result));
    } finally { device.destroy(); }
}

main().catch(async error => { await post("error", String(error.stack || error.message || error)); });
