// SPDX-License-Identifier: MPL-2.0
import {Brush} from "./brush.js";

export function resolveActions(actions, spec) {
    const {spacing: h, nx, ny} = spec;
    const cells = nx*ny, count = spec.colourants?.length ?? 1;
    return actions.map(action => {
        const water = new Float32Array(cells);
        const pigment = new Float32Array(cells * count);
        if ("uniformWater" in action) {
            water.fill(action.uniformWater);
        } else if (action.rect) {
            const [x0, y0, x1, y1] = action.rect;
            for (let y = 0; y < ny; y++) {
                const dy = Math.min((y+1)*h, y1)-Math.max(y*h, y0);
                if (dy <= 0) continue;
                for (let x = 0; x < nx; x++) {
                    const dx = Math.min((x+1)*h, x1)-Math.max(x*h, x0);
                    if (dx > 0) water[y*nx+x] = action.loading*dx*dy/(h*h);
                }
            }
        } else {
            action.indices.forEach((cell, i) => {
                water[cell] = action.water[i];
                for (let k = 0; k < count; k++) {
                    pigment[k * cells + cell] = action.pigment[k * action.indices.length + i];
                }
            });
        }
        return {time: action.time, lift: action.lift, pore: action.layer === "pore", water, pigment};
    }).sort((a, b) => a.time-b.time);
}

// A display request consumes only whole physical intervals. Observation
// times are part of the experiment and redraws never introduce new stops.
export function createPainting(solver, {spec, times, strokes = [], brushStep, idleStep = Infinity}, impulses, raster) {
    if ((strokes.length && !(brushStep > 0)) || !(idleStep > 0)) throw new RangeError("Invalid painting step");
    const brushes = strokes.map(stroke => new Brush(spec, stroke));
    const stops = new Set([...times, ...impulses.map(dose => dose.time)]);
    for (const stroke of strokes) for (const time of stroke.stops) stops.add(time);
    for (const stop of stops) {
        if (!Number.isFinite(stop) || stop < 0) throw new RangeError("Invalid physical stop");
    }
    const boundaries = [...stops].sort((a, b) => a-b);
    let time = 0, index = 0, event = 0;
    let advancing = false, failed = false;
    async function advanceThrough(target) {
        if (failed) throw new Error("Painting failed. Recreate it before replaying.");
        if (advancing) throw new Error("Painting advancement already in progress");
        if (!Number.isFinite(target) || target < time || target > times.at(-1)) {
            throw new RangeError("Invalid painting time");
        }
        advancing = true;
        try {
            return await advance(target);
        } catch (error) {
            // Submitted GPU commands and partial brush transfers cannot be rolled back.
            failed = true;
            throw error;
        } finally {
            advancing = false;
        }
    }
    async function advance(target) {
        while (index < boundaries.length) {
            const end = boundaries[index];
            const active = brushes.filter(b => b.start <= time && time < b.end);
            const dt = Math.min(end-time, active.length ? brushStep : idleStep);
            const next = time+dt;
            const stop = dt === end-time || end-next <= 4*Number.EPSILON*end ? end : next;
            if (stop === time && end !== time) throw new RangeError("Physical step below clock precision");
            if (stop > target) break;
            if (stop > time) {
                for (const brush of active) {
                    if (raster) {
                        raster.deposit(brush, stop, solver);
                        continue;
                    }
                    const dose = brush.advanceTo(stop);
                    if (dose) await solver.apply(dose.water, dose.pigment);
                }
                await solver.advance(stop-time);
                time = stop;
            }
            if (stop === end) index++;
            while (event < impulses.length && impulses[event].time === stop) {
                const dose = impulses[event++];
                if (dose.lift) await solver.lift(dose.water);
                else if (dose.pore) await solver.prewetPores(dose.water, dose.pigment);
                else await solver.apply(dose.water, dose.pigment);
            }
        }
        return time;
    }
    return {advanceThrough, reservoirs: () => new Float64Array(brushes.flatMap(b => b.remaining()))};
}
