// SPDX-License-Identifier: MPL-2.0
import {Brush} from "./brush.js";

export function resolveActions(actions, cells, count) {
    return actions.map(action => {
        const water = new Float32Array(cells);
        const pigment = new Float32Array(cells * count);
        if ("uniformWater" in action) {
            water.fill(action.uniformWater);
        } else {
            action.indices.forEach((cell, i) => {
                water[cell] = action.water[i];
                for (let k = 0; k < count; k++) {
                    pigment[k * cells + cell] = action.pigment[k * action.indices.length + i];
                }
            });
        }
        return {time: action.time, lift: action.lift, water, pigment};
    }).sort((a, b) => a.time-b.time);
}

// A display request consumes only whole physical intervals. Observation
// times are part of the experiment and redraws never introduce new stops.
export function createPainting(solver, {spec, times, strokes = [], brushStep, idleStep = Infinity}, impulses, raster) {
    if ((strokes.length && !(brushStep > 0)) || !(idleStep > 0)) throw new RangeError("Invalid painting step");
    const brushes = strokes.map(stroke => new Brush(spec, stroke));
    const stops = new Set([...times, ...impulses.map(dose => dose.time)]);
    for (const stroke of strokes) for (const time of stroke.stops) stops.add(time);
    const boundaries = [...stops].sort((a, b) => a-b);
    let time = 0, index = 0, event = 0;
    async function advanceThrough(target) {
        if (!Number.isFinite(target) || target < time || target > times.at(-1)) {
            throw new RangeError("Invalid painting time");
        }
        while (index < boundaries.length) {
            const end = boundaries[index];
            const active = brushes.filter(b => b.start <= time && time < b.end);
            const dt = Math.min(end-time, active.length ? brushStep : idleStep);
            const stop = dt === end-time ? end : time+dt;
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
                else await solver.apply(dose.water, dose.pigment);
            }
        }
        return time;
    }
    return {advanceThrough, reservoirs: () => new Float64Array(brushes.flatMap(b => b.remaining()))};
}
