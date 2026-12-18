// SPDX-License-Identifier: MPL-2.0
// Height in µm, then dimensionless pore mobility. At water density a
// 1 µm column has an areal mass of 1 µg/mm².
@group(0) @binding(6) var<storage, read> paperSurface: array<vec2f>;

fn poreFactor(a: u32, b: u32) -> f32 {
    let left = paperSurface[a].y;
    let right = paperSurface[b].y;
    if left+right == 0.0 { return 0.0; }
    return 2.0*left*right/(left+right);
}

fn spillFlags(depth: vec2f, rise: vec2f) -> vec2f {
    return vec2f(select(0.0, 1.0, depth.x > 0.0 || rise.x == 0.0),
                 select(0.0, 1.0, depth.y > 0.0 || rise.y == 0.0));
}

// Discard every face transfer in a failed line before any pigment advection.
fn rejectLine(lane: u32, reason: u32) {
    if lane == 0u { atomicOr(&faults, reason); }
    for (var j = lane; j < 1024u; j += 256u) { rows[j] = vec4f(0.0); }
    workgroupBarrier();
}

// A few ulps at a spill threshold can exceed a thin donor's entire film.
// Scale both exits together before advecting pigment. A correction can
// propagate downstream at most the length of a sealed line.
fn limitOutflow(lane: u32, first: u32, stride: u32, length: u32) {
    for (var iteration = 0u; iteration < 1024u; iteration++) {
        var changed = false;
        var factors: array<f32, 4>;
        for (var r = 0u; r < 4u; r++) {
            let j = lane+256u*r;
            if j >= length { continue; }
            var left = 0.0;
            if j > 0u { left = rows[j-1u].z; }
            let right = rows[j].z;
            let exits = max(-left, 0.0) + max(right, 0.0);
            let available = sheet[first+j*stride].water.x + max(left, 0.0) + max(-right, 0.0);
            factors[r] = 1.0;
            if exits > available {
                changed = true;
                factors[r] = (available/exits)*(1.0-4.0*1.1920929e-7);
            }
        }
        workgroupBarrier();
        if !anyLane(lane, changed) { return; }
        for (var r = 0u; r < 4u; r++) { rows[lane+256u*r].y = factors[r]; }
        workgroupBarrier();
        var limited: array<f32, 4>;
        for (var r = 0u; r < 4u; r++) {
            let j = lane+256u*r;
            if j+1u >= length { continue; }
            let flux = rows[j].z;
            limited[r] = flux*select(rows[j+1u].y, factors[r], flux > 0.0);
        }
        workgroupBarrier();
        for (var r = 0u; r < 4u; r++) { rows[lane+256u*r].z = limited[r]; }
        workgroupBarrier();
    }
    rejectLine(lane, LIMIT_FAILURE);
}

fn filmFlux(lane: u32, first: u32, stride: u32, length: u32, diffusivity: f32) {
    let scale = params.dt * diffusivity / (params.spacing * params.spacing);
    var above: array<vec2f, 4>;
    var rise: array<vec2f, 4>;
    var open: array<vec2f, 4>;
    var conductance: array<f32, 4>;
    for (var r = 0u; r < 4u; r++) {
        let j = lane + 256u*r;
        if j+1u >= length { continue; }
        let i = first + j*stride;
        let dz = paperSurface[i+stride].x - paperSurface[i].x;
        rise[r] = max(vec2f(dz, -dz), vec2f(0.0));
        above[r] = vec2f(sheet[i].water.x, sheet[i+stride].water.x) - rise[r];
        open[r] = spillFlags(above[r], rise[r]);
        let depth = max(above[r], vec2f(0.0));
        let total = depth.x + depth.y;
        conductance[r] = scale*total/(2.0*params.capacity + total);
    }
    storageBarrier();

    // Freeze mobility at the start of a sweep. Each side only shares water
    // above the higher bed at its face. Solve for the open sides at the END
    // of the interval, repeating the whole line if a side changes state.
    for (var attempt = 0u; attempt < 12u; attempt++) {
        for (var r = 0u; r < 4u; r++) {
            let c = conductance[r];
            let weights = open[r]*(c/(1.0+c*(open[r].x+open[r].y)));
            let rhs = weights.x*above[r].x - weights.y*above[r].y;
            rows[lane+256u*r] = vec4f(weights, rhs, 0.0);
        }
        solve(lane);
        var changed = false;
        for (var r = 0u; r < 4u; r++) {
            if conductance[r] == 0.0 { continue; }
            let j = lane+256u*r;
            var before = 0.0;
            if j > 0u { before = rows[j-1u].z; }
            let flux = rows[j].z;
            let depth = above[r] + vec2f(before-flux, flux-rows[j+1u].z);
            let next = spillFlags(depth, rise[r]);
            let tolerance = 8.0*1.1920929e-7*max(vec2f(1.0), abs(above[r]));
            if any(abs(next-open[r])*abs(depth) > tolerance) {
                changed = true;
                open[r] = next;
            }
        }
        workgroupBarrier();
        if !anyLane(lane, changed) {
            limitOutflow(lane, first, stride, length);
            return;
        }
    }
    rejectLine(lane, SPILL_FAILURE);
}
