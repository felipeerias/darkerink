// SPDX-License-Identifier: MPL-2.0
// Flat-paper brush from reference/brush/contact.py. The input is a timed
// handle path in mm, after any authored gestures have been resolved.
function checkPose(pose) {
    if (pose.length !== 4 || !pose.every(Number.isFinite) || pose[0] < 0 || pose[3] < 0 || pose[3] > 15) {
        throw new RangeError("Expected a finite time, x, y and contact depth of 0 to 15 mm");
    }
}

function* contacts({points, transfer, dwell, turning}, h, state) {
    let {anchor, tx, ty} = state;
    for (let j = 1; j < points.length; j++) {
        const [start, x, y, d] = points[j-1];
        const [end, x1, y1, d1] = points[j];
        const dt = end-start, dx = x1-x, dy = y1-y;
        const length = Math.hypot(dx, dy);
        if (d === 0) {
            anchor = null;
            if (d1 === 0) continue;
        }
        const steps = Math.max(1, Math.ceil(length/(0.4*h)), Math.ceil(Math.abs(d1-d)/0.25),
                               Math.ceil((length + dwell*dt)/(0.025*transfer)));
        for (let i = 0; i < steps; i++) {
            const p = (i+0.5)/steps;
            const hx = x+p*dx, hy = y+p*dy, depth = d+p*(d1-d);
            const width = 1.1645319534289584*depth - 0.16524925217401618;
            if (width <= 0) {
                anchor = null;
                continue;
            }
            const offset = Math.max(0, (-0.023980101036731753*depth + 0.5861647975332814)*depth - 0.09424608162762554);
            let drag = 1.286284194528875*depth + 0.6663590968302217;
            const reach = turning ? offset + 0.4*drag : offset;
            let lag = turning ? 0 : reach;
            if (anchor) {
                const ax = anchor[0]-hx, ay = anchor[1]-hy;
                const distance = Math.hypot(ax, ay);
                if (distance > 1e-12) {
                    tx = ax/distance;
                    ty = ay/distance;
                }
                lag = Math.min(reach, distance);
            } else if (length) {
                tx = -dx/length;
                ty = -dy/length;
            }
            anchor = [hx+lag*tx, hy+lag*ty];
            let [rx, ry] = anchor;
            const taut = turning ? lag/reach : 1;
            if (turning) {
                // A seated tuft pivots about its centroid before trailing again.
                const slack = 1-taut;
                drag = slack*width + taut*drag;
                const centroid = (slack*Math.PI/8 + taut*4/15)/(slack*Math.PI/4 + taut*2/3);
                rx -= centroid*drag*tx;
                ry -= centroid*drag*ty;
            }
            yield {start: start+dt*i/steps, end: i === steps-1 ? end : start+dt*(i+1)/steps,
                   rx, ry, tx, ty, width, drag, taut, rate: (length/dt + dwell)*(width/6)/transfer};
        }
    }
    Object.assign(state, {anchor, tx, ty});
}

// The inverse area CDF depends only on the strip count. Neighbouring
// contacts reuse the same nodes. Keep at most 32 × 1024 doubles per realm.
const profiles = new Array(32);
const position = (i, nu) => 1 - (1 - (i+0.5)/nu)**(2/3);
function positions(nu) {
    if (nu > 1024) return null;
    const key = nu % profiles.length;
    if (profiles[key]?.length !== nu) {
        const nodes = new Float64Array(nu);
        for (let i = 0; i < nu; i++) nodes[i] = position(i, nu);
        profiles[key] = nodes;
    }
    return profiles[key];
}

// Sample equal areas of the trailing parabola. Weight each strip by its
// changed area for a turning brush. Clip *after* normalising the full print.
export function strips({rx, ry, tx, ty, width, drag, taut}, h, visit) {
    const nu = Math.max(4, Math.ceil(4*drag/h));
    const nv = Math.max(4, 2*Math.ceil(2*width/h));
    const slack = 1-taut;
    const peak = 4*slack/(Math.sqrt(taut*taut + 32*slack*slack) + taut);
    const widest = Math.sqrt(1-peak*peak)*(taut + slack*2*peak);
    const nodes = positions(nu);
    let total = 0;
    for (let i = 0; i < nu; i++) {
        const u = nodes ? nodes[i] : position(i, nu);
        const scale = taut + slack*2*Math.sqrt(u);
        const span = width*Math.sqrt(1-u)*(scale/widest);
        const x = rx + tx*(drag*u), y = ry + ty*(drag*u);
        total += scale*nv;
        visit(x, y, span, scale, nv);
    }
    return total;
}

function footprint(c, {spacing: h, nx, ny}) {
    const weights = new Map();
    const {tx, ty} = c;
    const total = strips(c, h, (x, y, span, scale, nv) => {
        for (let j = 0; j < nv; j++) {
            const across = span*((j+0.5)/nv - 0.5);
            const col = Math.floor((x-ty*across)/h);
            const row = Math.floor((y+tx*across)/h);
            if (col < 0 || row < 0 || col >= nx || row >= ny) continue;
            const index = row*nx+col;
            weights.set(index, (weights.get(index) ?? 0) + scale);
        }
    });
    let inside = 0;
    for (const weight of weights.values()) inside += weight;
    return {weights, inside, coverage: inside/total};
}

export class Brush {
    constructor(spec, stroke) {
        if (!stroke.points.length || !Number.isFinite(spec.spacing) || spec.spacing <= 0 ||
            !Number.isFinite(stroke.transfer) || stroke.transfer <= 0 ||
            !Number.isFinite(stroke.dwell) || stroke.dwell < 0 ||
            stroke.pigment.length !== (spec.colourants?.length ?? 1) ||
            ![stroke.water, ...stroke.pigment].every(x => Number.isFinite(x) && x >= 0) ||
            (!stroke.water && stroke.pigment.some(x => x > 0))) throw new RangeError("Invalid brush load or path");
        stroke.points.forEach((point, i) => {
            checkPose(point);
            if (i && point[0] <= stroke.points[i-1][0]) throw new RangeError("Expected increasing pose times");
        });
        this.spec = spec;
        this.stroke = stroke;
        this.load = [stroke.water, ...stroke.pigment];
        this.fraction = 1;
        this.state = {tx: -1, ty: 0};
        this.last = stroke.points.at(-1);
        this.start = stroke.points[0][0];
        this.end = this.last[0];
        this.contacts = contacts(stroke, spec.spacing, this.state);
        this.current = this.contacts.next().value;
        this.time = 0;
    }

    remaining() {
        return this.load.map(mass => mass*this.fraction);
    }

    // Streaming input has a single initial pose. Integrate each completed
    // segment without resetting the tuft direction, pivot or reservoir.
    moveTo(point) {
        checkPose(point);
        if (this.current || point[0] <= this.end || point[0] <= this.time) {
            throw new RangeError("Expected a later handle pose after completing the current segment");
        }
        this.contacts = contacts({...this.stroke, points: [this.last, point]}, this.spec.spacing, this.state);
        this.current = this.contacts.next().value;
        this.last = point;
        this.end = point[0];
        return this.advanceTo(this.end);
    }

    *intervals(time) {
        if (!Number.isFinite(time) || time < this.time) throw new RangeError("Invalid brush time");
        while (this.current && this.current.start < time) {
            const c = this.current;
            const dt = Math.min(time, c.end) - Math.max(this.time, c.start);
            if (dt > 0) yield {contact: c, dt};
            if (time < c.end) break;
            this.current = this.contacts.next().value;
        }
        this.time = time;
    }

    release(c, dt, coverage) {
        const loss = this.fraction * -Math.expm1(-c.rate * dt * coverage);
        this.fraction -= loss;
        return loss;
    }

    advanceTo(time) {
        const fractions = new Map();
        for (const {contact: c, dt} of this.intervals(time)) {
            const {weights, inside, coverage} = c.print ??= footprint(c, this.spec);
            if (!inside) continue;
            const loss = this.release(c, dt, coverage);
            for (const [i, weight] of weights) {
                fractions.set(i, (fractions.get(i) ?? 0) + loss/inside*weight);
            }
        }
        if (!fractions.size) return null;
        const cells = this.spec.nx*this.spec.ny;
        const water = new Float32Array(cells);
        const pigment = new Float32Array((this.load.length-1)*cells);
        for (const [i, fraction] of fractions) {
            const density = fraction/(this.spec.spacing**2);
            water[i] = this.load[0]*density;
            for (let k = 1; k < this.load.length; k++) pigment[(k-1)*cells+i] = this.load[k]*density;
        }
        return {water, pigment};
    }
}
