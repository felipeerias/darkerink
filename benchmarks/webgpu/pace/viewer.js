// SPDX-License-Identifier: MPL-2.0
import {requestDevice} from "./session.js";
import {createPlayer, play} from "./playback.js";

const el = selector => document.querySelector(selector);
const output = el("output"), canvas = el("canvas"), size = el("#size");
const descriptions = {
    crossing: "Ultramarine, then permanent carmine. Watch the wet intersection spread after the brush lifts.",
    ink: "A loaded carbon arc followed by a lighter, more dilute stroke.",
    wash: "Prussian blue and yellow ochre meet while both brushes are moving. A final blue accent crosses the wash.",
    mizu: "水 · Four ink strokes. Descending hook, folded left arm, inward slash, then the long outward sweep.",
};
const fail = error => { output.textContent = error.message || String(error); };

async function start() {
    const {cases, bundles, variant, hz, surfaces, stock, wetting, prewet} = await (await fetch("inputs.json")).json();
    const adapter = await navigator.gpu?.requestAdapter({powerPreference: "high-performance"});
    if (!adapter) throw new Error("WebGPU unavailable. Open on localhost with a WebGPU browser and hardware acceleration.");
    const device = await requestDevice(adapter, variant);
    device.addEventListener("uncapturederror", event => fail(event.error));
    device.lost.then(() => fail("WebGPU device lost. Reload the page to reconnect."));
    let active = Object.hasOwn(cases, location.hash.slice(1)) ? location.hash.slice(1) : "crossing";
    const widths = Object.keys(bundles).map(Number);
    for (const w of widths) size.add(new Option(`${w} × ${w*2/3}`, w));
    size.value = Math.max(...widths);
    const paper = el("#paper");
    if (surfaces[size.value]) paper.add(new Option("Cold press", "coldpress"));
    else paper.parentElement.hidden = true;
    paper.value = stock;
    const wet = el("#wet");
    wet.value = prewet ?? "";
    async function replay() {
        const input = bundles[size.value][active];
        const surface = paper.value === "coldpress" ? surfaces[size.value] : null;
        const actions = wet.value ? [wetting[wet.value], ...input.actions] : input.actions;
        const ticks = input.times;
        el("#caption").textContent = descriptions[active] + (wet.value ?
            " A horizontal strip through the middle was prewetted with clear water." : "");
        canvas.setAttribute("aria-label", cases[active]);
        const controls = document.querySelectorAll("button,select");
        for (const button of controls) {
            button.disabled = true;
            if (button.dataset.id) button.setAttribute("aria-pressed", button.dataset.id === active);
        }
        output.textContent = "Preparing the sheet…";
        const progress = el("#progress");
        progress.style.transform = "scaleX(0)";
        let player;
        try {
            player = await createPlayer(device, canvas, {...input, ticks, actions, spec: {...input.spec, surface}}, variant);
            const info = adapter.info;
            const gpu = info.isFallbackAdapter ? "Software adapter" : [info.vendor, info.architecture].join(" ");
            const sheet = surface ? `cold press, ${surface.rms_um} µm RMS` : "flat paper";
            el("#device").textContent = `${gpu} · ${(player.bytes/2**20).toFixed(1)} MiB buffers · 48 × 32 mm ${sheet} · ${hz} Hz target`;
            output.textContent = "Painting…";
            const rows = await play(device, player, hz, ticks.length, true, tick => {
                progress.style.transform = `scaleX(${tick/ticks.length})`;
            });
            await player.check();
            const times = rows.map(r => r.done_ms-r.start_ms).sort((a,b) => a-b);
            const p95 = times[Math.ceil(times.length*.95)-1];
            const fps = (rows.length-1)*1000/rows.at(-1).start_ms;
            output.textContent = `${rows.length} frames · ${fps.toFixed(1)} fps · p95 completion ${p95.toFixed(1)} ms`;
        } catch (e) {
            fail(e);
        } finally {
            player?.dispose();
            for (const c of controls) c.disabled = false;
        }
    }
    for (const [id, title] of Object.entries(cases)) {
        const button = document.createElement("button");
        button.textContent = title;
        button.dataset.id = id;
        button.onclick = () => {
            active = id;
            history.replaceState(null, "", "#"+id);
            replay();
        };
        el("nav").append(button);
    }
    el("#replay").onclick = size.onchange = paper.onchange = wet.onchange = replay;
    await replay();
}
start().catch(fail);
