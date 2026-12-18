// SPDX-License-Identifier: MPL-2.0
// Run with node --test benchmarks/tests/webgpu-brush.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {splitDuration} from "../../webgpu/transport.js";
import {Brush, strips} from "../../webgpu/brush.js";
import {createPainting, resolveActions} from "../../webgpu/painting.js";

const spec = {nx: 40, ny: 30, spacing: 0.4};
const points = [[0, -1, 3, 0], [0.5, 4, 3, 1.3], [1, 8, 3, 1.5], [1.3, 8, 3, 2.2],
                [1.5, 8, 6, 1.1], [2, 8, 8, 0], [2.4, 13, 8, 0], [3, 14, 10, 1.2]];
const stroke = {points, stops: points.map(p => p[0]), turning: true, transfer: 7,
                water: 120, pigment: [15], dwell: 1};
const integral = a => a.reduce((sum, x) => sum+x, 0)*spec.spacing**2;

test("a clear prewet covers fractional cells in its prescribed layer before the first stroke", async () => {
    const grid = {nx: 4, ny: 3, spacing: 1, colourants: [{}, {}]};
    for (const layer of ["surface", "pore"]) {
        const actions = resolveActions([{time: 0, rect: [.5, .25, 2.25, 2], loading: 8, layer}], grid);
        const history = [];
        const solver = {
            apply: (water, pigment) => history.push({water, pigment, pore:false}),
            prewetPores: (water, pigment) => history.push({water, pigment, pore:true}),
            advance: dt => history.push(dt),
        };
        const mark = {...stroke, points: [[0, 1, 1, 1], [.1, 2, 1, 1]], stops: [0, .1], pigment: [1, 0]};
        const painting = createPainting(solver, {spec: grid, times: [.1], strokes: [mark], brushStep: .1}, actions);
        await painting.advanceThrough(.1);
        assert.deepEqual([...history[0].water], [3, 6, 1.5, 0, 4, 8, 2, 0, 0, 0, 0, 0]);
        assert.deepEqual(history[0].pigment, new Float32Array(24));
        assert.equal(history[0].pore, layer === "pore");
        assert.ok(history[1].pigment.some(v => v > 0));
        assert.equal(history[2], .1);
    }
});

test("streamed and scripted segments preserve the same turn, lift, dose and remaining load", () => {
    const whole = new Brush(spec, stroke);
    const live = new Brush(spec, {...stroke, points: points.slice(0, 1)});
    let water = 0, pigment = 0;
    for (const point of points.slice(1)) {
        const expected = whole.advanceTo(point[0]);
        const dose = live.moveTo(point);
        assert.deepEqual(dose, expected);
        assert.deepEqual(live.remaining(), whole.remaining());
        if (point[0] === 2.4) {
            assert.equal(dose, null);
        } else {
            water += integral(dose.water);
            pigment += integral(dose.pigment);
        }
        assert.ok(Math.abs(water+live.remaining()[0]-stroke.water) < 1e-5);
        assert.ok(Math.abs(pigment+live.remaining()[1]-stroke.pigment[0]) < 1e-6);
    }
    assert.ok(water > 0 && water < stroke.water);
    assert.throws(() => live.moveTo(points.at(-1)), RangeError);
    assert.throws(() => whole.advanceTo(0), RangeError);
});

test("a stationary brush depletes in proportion to contact width and on-page coverage", () => {
    function stamp(y, depth) {
        const brush = new Brush(spec, {...stroke, points: [[0, 8, y, depth], [1, 8, y, depth]]});
        const dose = brush.advanceTo(1);
        return [brush.remaining()[0]/stroke.water, dose?.water.filter(x => x > 0).length ?? 0];
    }
    const [full, cells] = stamp(6, 2);
    const [half] = stamp(0, 2);
    const [narrow, fewer] = stamp(6, 1);
    assert.ok(Math.abs(full-Math.exp(-(1.1645319534289584*2-0.16524925217401618)/42)) < 1e-12);
    assert.ok(Math.abs(half**2-full) < 1e-12);
    assert.ok(full < narrow && fewer < cells);
    assert.deepEqual(stamp(-5, 2), [1, 0]);
    assert.deepEqual(stamp(6, 0), [1, 0]);
});

test("impulses follow transport, contact precedes it, and arbitrary frame polling changes neither", async () => {
    async function run(hz) {
        const trace = [];
        const solver = {
            advance: dt => trace.push(["step", dt]),
            apply: (water, pigment) => trace.push(["supply", integral(water), integral(pigment)]),
            lift: water => trace.push(["lift", integral(water)]),
        };
        const dose = {water: Float32Array.of(1), pigment: Float32Array.of(0)};
        const painting = createPainting(solver, {spec, times: [0, 0.25, 1.85, 4], strokes: [stroke], brushStep: 0.125},
            [{...dose, time: 0}, {...dose, time: 0.25, lift: true}]);
        for (let i = 0; i < hz*4; i++) await painting.advanceThrough(i/hz);
        assert.equal(await painting.advanceThrough(4), 4);
        await assert.rejects(painting.advanceThrough(2), RangeError);
        return [trace, painting.reservoirs()];
    }
    const expected = await run(0);
    const trace = expected[0];
    assert.equal(trace[0][0], "supply");
    const lift = trace.findIndex(e => e[0] === "lift");
    assert.deepEqual(trace.slice(lift-2, lift+1).map(e => e[0]), ["supply", "step", "lift"]);
    assert.equal(trace.filter(e => e[0] === "step").reduce((sum, e) => sum+e[1], 0), 4);
    for (const hz of [7, 30, 60, 144]) assert.deepEqual(await run(hz), expected);
});

test("strip nodes match the area formula through cache collisions and oversized contacts", () => {
    const h = .125;
    for (const count of [8, 8, 40, 8, 1024, 1025]) {
        const drag = count*h/4;
        const contact = {rx: 0, ry: 0, tx: 1, ty: 0, width: 1.5, drag, taut: .7};
        let index = 0;
        strips(contact, h, x => {
            const u = 1 - (1 - (index+.5)/count)**(2/3);
            assert.equal(x, drag*u);
            index++;
        });
        assert.equal(index, count);
    }
});

test("strip coordinates and residuals retain Math.round ties in both directions", async () => {
    const {batch} = await import("../../webgpu/raster.js");
    const unit = 2**19, fine = 2**16;
    const data = new Int32Array(40);
    for (const tx of [-1, 1]) {
        for (const delta of [-1, 0, 1]) {
            // First of four rows, with four samples per row. Set the transverse
            // step at a half-integer code and either side of that boundary.
            const u = 1-(1-.5/4)**(2/3);
            const width = (16384.5 + delta*1e-8)*4/unit/Math.sqrt(1-u);
            const contact = {rx: 4, ry: 4, tx, ty: 0, width, drag: 1, taut: 1};
            const brush = {spec: {...spec, spacing: 1}, load: [1, 1], release: () => .5,
                           intervals: () => [{contact, dt: 1}]};
            batch(brush, 1, data, new Float64Array(4));
            const step = tx*width*Math.sqrt(1-u)/4*unit;
            const rounded = Math.round(step);
            assert.equal(data[3], rounded);
            assert.equal(data[7], Math.round((step-rounded)*fine));
        }
    }
});

test("fixed-point strip scattering preserves water and both pigments through a turn", async () => {
    const {batch} = await import("../../webgpu/raster.js");
    const path = {...stroke, points: points.slice(1, 6), pigment: [5, 10]};
    const grid = {...spec, colourants: [{}, {}]};
    const direct = new Brush(grid, path);
    const strips = new Brush(grid, path);
    const data = new Int32Array(65535*10);
    const weights = new Float64Array(65535);
    for (const t of [0.6, 1, 1.5, 1.9, 2]) {
        const expected = direct.advanceTo(t);
        const {rows, scales} = batch(strips, t, data, weights);
        const totals = new Float64Array(grid.nx*grid.ny);
        for (let r = 0; r < rows; r++) {
            const i = r*10;
            for (let j = 0; j < data[i+8]; j++) {
                const xy = [i, i+1].map(k =>
                    (data[k]+j*data[k+2]+((data[k+4]+j*data[k+6]) >> 16)) >> 19);
                totals[xy[1]*grid.nx+xy[0]] += data[i+9] >>> 0;
            }
        }
        for (let i = 0; i < totals.length; i++) {
            assert.ok(totals[i] <= 0xffffffff);
            for (let p = 0; p < 3; p++) {
                const target = p ? expected.pigment[(p-1)*totals.length+i] : expected.water[i];
                assert.ok(Math.abs(totals[i]*scales[p]-target) < 2e-6*(1+target));
            }
        }
        assert.ok(Math.abs(strips.remaining()[0]-direct.remaining()[0]) < 1e-10);
    }
    assert.throws(() => batch(new Brush(spec, stroke), 1, data, weights), /on-sheet/);
    assert.throws(() => batch(new Brush(grid, path), 1, data, new Float64Array(1)), /too large/);
});

test("overlapping advances are rejected per painting without changing a valid writer", async () => {
    const steps = [];
    const schedule = {spec, times: [.25, .75, 1]};
    const first = createPainting({advance: dt => steps.push(dt)}, schedule, []);
    const second = createPainting({advance() {}}, schedule, []);
    await assert.rejects(first.advanceThrough(2), RangeError);
    const pending = first.advanceThrough(.25);
    const collision = first.advanceThrough(.75);
    assert.equal(await second.advanceThrough(1), 1);
    await assert.rejects(collision, /in progress/);
    assert.equal(await pending, .25);
    assert.equal(await first.advanceThrough(1), 1);
    assert.deepEqual(steps, [.25, .5, .25]);
});

for (const operation of ["apply", "lift", "advance"]) {
    test("failure during " + operation + " invalidates only this painting", async () => {
        let attempts = 0;
        const solver = {advance() {}, async [operation]() { attempts++; throw new Error("injected"); }};
        const impulse = {time: .5, lift: operation === "lift"};
        const p = createPainting(solver, {spec, times: [.5, 1]}, [impulse]);
        await assert.rejects(p.advanceThrough(.5), /injected/);
        await assert.rejects(p.advanceThrough(1), /Recreate/);
        assert.equal(attempts, 1);
    });
}

test("exact multiples do not create extra wet sweeps and real short steps survive", async () => {
    assert.deepEqual(splitDuration(.4-.3, .1), [1, 0]);
    assert.deepEqual(splitDuration(1e-18, .1), [0, 1e-18]);
    assert.ok(splitDuration(.1+1e-10, .1)[1] > 0);
    const trace = [];
    const sim = createPainting({advance: dt => trace.push(dt)},
        {spec, times: [.8, .8000000001], idleStep: .1}, []);
    await sim.advanceThrough(.8);
    assert.equal(trace.length, 8);
    await sim.advanceThrough(.8000000001);
    assert.equal(trace.length, 9);
    assert.ok(trace[8] > 0 && trace[8] < 2e-10);
});
