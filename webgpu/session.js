// SPDX-License-Identifier: MPL-2.0
import {createPainting, resolveActions} from "./painting.js";
import {createRenderer} from "./optics.js";
import {screen} from "./screen.js";
import {createRaster} from "./raster.js";
import {deviceState} from "./resources.js";

const sheets = new WeakMap();

function validateSurface(surface, cells) {
    if (surface.length !== 2*cells) throw new RangeError("Invalid paper data");
    for (let i = 0; i < surface.length; i += 2) {
        if (!Number.isFinite(surface[i]) || !Number.isFinite(surface[i+1]) || surface[i+1] < 0)
            throw new RangeError("Invalid paper data");
    }
}

// Only immutable, unpainted sheet data is shared across independent trials.
async function readPaper(surface, cells) {
    if (!sheets.has(surface)) {
        const response = await fetch(new URL(surface.url, import.meta.url));
        if (!response.ok) throw new Error("Cannot load the paper surface");
        const bytes = await response.arrayBuffer();
        const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
        if (bytes.byteLength !== 8*cells ||
            Array.from(hash, b => b.toString(16).padStart(2, "0")).join("") !== surface.sha256) {
            throw new Error("Paper input differs from the requested grid or specimen");
        }
        const data = new Float32Array(bytes);
        validateSurface(data, cells);
        sheets.set(surface, data);
    }
    return sheets.get(surface);
}

// Select the implementation before requesting a device. A host may also pass
// its own compatible device. The engine never destroys a borrowed device.
export async function describe(variant) {
    if (typeof variant.solver !== "string" || !/^[a-z][a-z0-9-]*$/.test(variant.solver)) throw new Error("Invalid solver name");
    for (const key of ["parallel", "sparse", "raster"]) {
        if (key in variant && typeof variant[key] !== "boolean")
            throw new TypeError("Invalid variant flag " + key);
    }
    const backend = await import(`./candidates/${variant.solver}/index.js`);
    const capabilities = backend.capabilitiesFor?.(variant) ?? backend.capabilities;
    if (capabilities?.contract !== "flat-transport-v1") throw new Error("Unsupported candidate contract");
    if (variant.raster && !capabilities.raster) throw new Error("Strip raster unsupported");
    return {backend, capabilities, requirements: backend.requirements ?? {}};
}

export async function requestDevice(adapter, variant) {
    const {requirements} = await describe(variant);
    return adapter.requestDevice(requirements);
}

async function resolveSheet(spec) {
    if (!spec.surface) return spec;
    const cells = spec.nx*spec.ny;
    if (spec.surface.url) {
        const surface = await readPaper(spec.surface, cells);
        if (surface.length !== 2*cells) throw new RangeError("Invalid paper data");
        return {...spec, surface};
    }
    const surface = spec.surface instanceof Float32Array ? spec.surface : new Float32Array(spec.surface);
    validateSurface(surface, cells);
    return {...spec, surface};
}

// The archive borrows a precompiled renderer across replays. The performance
// player requests lighting from the solver's unpainted sheet. The studio may
// supply its own live input clock. None of these options changes the solver.
export async function createSession(device, input, variant, options = {}) {
    const {backend, capabilities, requirements} = await describe(variant);
    for (const feature of requirements.requiredFeatures ?? []) {
        if (!device.features.has(feature)) throw new Error("Device lacks " + feature);
    }
    for (const [key, value] of Object.entries(requirements.requiredLimits ?? {})) {
        if (!(device.limits[key] >= value)) throw new Error("Insufficient device limit " + key);
    }
    const {optics, times} = input;
    if (!options.clock && (!times?.length || times.some((t,i) =>
        !Number.isFinite(t) || t < 0 || (i && t <= times[i-1])))) throw new RangeError("Invalid observation times");
    if (variant.raster && Math.max(input.spec.nx, input.spec.ny) > 4095)
        throw new RangeError("Strip coordinates exceed fixed point range");
    const spec = await resolveSheet(input.spec);
    if ((spec.colourants?.length ?? 1) !== (optics.spectra?.length ?? 1))
        throw new Error("Pigment and spectrum counts differ");
    if (options.renderer && options.lightPaper) throw new Error("Paper light requires a session renderer");
    const state = deviceState(device);
    let solver, renderer, raster, painting, busy = false, disposed = false, failure;
    let reached = 0;
    function ready() {
        if (disposed) throw new Error("Painting disposed");
        if (state.lost) throw state.lost;
        if (failure) throw failure;
        if (busy) throw new Error("Painting operation already in progress");
    }
    function dispose() {
        if (disposed) return;
        if (busy) throw new Error("Painting operation already in progress");
        disposed = true;
        raster?.dispose();
        if (!options.renderer) renderer?.dispose();
        solver?.dispose();
    }
    async function advanceThrough(time) {
        ready();
        if (!Number.isFinite(time) || time < reached || (!options.clock && time > times.at(-1)))
            throw new RangeError("Invalid painting time");
        busy = true;
        try {
            reached = await painting.advanceThrough(time);
            return reached;
        } catch (e) {
            failure = e;
            throw e;
        } finally { busy = false; }
    }
    async function render() {
        ready();
        busy = true;
        try {
            const fields = await solver.pack();
            renderer.render(fields);
            return fields;
        } catch (e) {
            failure = e;
            throw e;
        } finally { busy = false; }
    }
    async function check() {
        ready();
        busy = true;
        try {
            await solver.status.check();
            if (state.lost) throw state.lost;
        } catch (e) {
            failure = e;
            throw e;
        } finally { busy = false; }
    }
    try {
        ready();
        solver = await backend.create(device, spec, variant);
        const impulses = options.impulses ?? resolveActions(input.actions ?? [], spec);
        renderer = options.renderer ?? await createRenderer(device, optics, spec.nx*spec.ny, spec.coats,
            variant.sparse, options.lightPaper ? solver.surface : null);
        if (variant.raster) raster = await createRaster(device, spec);
        painting = options.clock ? options.clock(solver, spec) : createPainting(solver, {...input, spec}, impulses, raster);
        ready();
        const solverBytes = solver.allocatedBufferBytes + (raster?.allocatedBufferBytes ?? 0);
        return {
            advanceThrough, render, check, dispose, solverBytes, capabilities,
            bytes: solverBytes + renderer.allocatedBufferBytes,
            image: renderer.image, lifted: solver.lifted,
            reservoirs() { ready(); return painting.reservoirs(); },
            async presenter(canvas) {
                ready();
                const present = await screen(device, spec, renderer.image, canvas, solver.status.buffer);
                ready();
                return () => { ready(); present(); };
            },
        };
    } catch (error) {
        dispose();
        throw error;
    }
}
