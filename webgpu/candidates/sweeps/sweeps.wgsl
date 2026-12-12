// SPDX-License-Identifier: MPL-2.0
// One invocation owns a sealed row or column. No neighbouring invocation writes
// its face solve. Alternate the axes only on steps which start with water.
struct Work {
    ratio: f32,
    forward: array<f32, N>,
    flux: array<f32, N>,
    retained: f32,
    previouslyExposed: u32,
    initiallyDry: u32,
}

struct Params {
    nx: u32,
    ny: u32,
    spacing: f32,
    capacity: f32,
    surfaceDiff: f32,
    poreDiff: f32,
    crossgrain: f32,
    infiltration: f32,
    evaporation: f32,
    dt: f32,
}

struct SweepOrder {
    reverseAxes: u32,
    wasWet: atomic<u32>,
}

@group(0) @binding(0) var<storage, read_write> sheet: array<Cell>;
@group(0) @binding(1) var<storage, read_write> work: array<Work>;
@group(0) @binding(2) var<uniform> params: Params;
@group(0) @binding(3) var<storage, read> dose: array<f32>;
@group(0) @binding(4) var<storage, read_write> order: SweepOrder;

@compute @workgroup_size(8, 8)
fn addDose(@builtin(global_invocation_id) gid: vec3u) {
    if gid.x >= params.nx || gid.y >= params.ny { return; }
    let i = gid.y * params.nx + gid.x;
    let water = dose[i];
    var cell = sheet[i];
    addSurface(&cell, water);
    cell.water.x += water;
    for (var k = 0u; k < N; k++) {
        cell.pigment[k].mobile.x += dose[i + (k+1u) * params.nx * params.ny];
    }
    sheet[i] = cell;
}

fn transport(first: u32, stride: u32, length: u32, layer: u32, diffusivity: f32) {
    if diffusivity == 0.0 { return; }
    // A face between two empty cells has zero conductance. Include one dry
    // neighbour on either end of the wet span. A uniformly wet line has zero flux.
    var lo = length;
    var hi = 0u;
    var uniformWater = true;
    let initialWater = sheet[first].water[layer];
    for (var j = 0u; j < length; j++) {
        let w = sheet[first + j * stride].water[layer];
        if w > 0.0 { lo = min(lo, j); hi = j; }
        uniformWater = uniformWater && (w == initialWater);
    }
    if uniformWater { return; }
    if lo > 0u { lo--; }
    hi = min(hi + 1u, length - 1u);

    // Eliminate the tridiagonal system for face transfers f. For face j:
    // (1+2c) f[j] - c*(f[j-1]+f[j+1]) = c*(w[j]-w[j+1]).
    let scale = params.dt * diffusivity / (params.spacing * params.spacing);
    var ratio = 0.0;
    var forward = 0.0;
    for (var j = lo; j < hi; j++) {
        let i = first + j * stride;
        let a = sheet[i].water[layer];
        let b = sheet[i + stride].water[layer];
        let total = a + b;
        var c = scale * total / params.capacity;
        if layer == 0u { c = scale * total / (2.0 * params.capacity + total); }
        ratio = c / (1.0 + c * (2.0 - ratio));
        forward = ratio * (a - b + forward);
        work[i].ratio = ratio;
        work[i].forward[0] = forward;
    }
    var flux = 0.0;
    work[first + hi * stride].flux[0] = 0.0;
    for (var j = hi; j > lo; j--) {
        let i = first + (j - 1u) * stride;
        flux = work[i].forward[0] + work[i].ratio * flux;
        work[i].flux[0] = flux;
    }

    // Implicit upstream mixing. Across a face only one direction can carry
    // pigment. The two triangular substitutions therefore have unit pivots.
    var leftFlux = 0.0;
    var fromLeft: array<f32, N>;
    for (var j = lo; j <= hi; j++) {
        let i = first + j * stride;
        let rightFlux = work[i].flux[0];
        let available = sheet[i].water[layer] + max(leftFlux, 0.0) + max(-rightFlux, 0.0);
        let outgoingLeft = max(-leftFlux, 0.0);
        let outgoingRight = max(rightFlux, 0.0);
        let remaining = max(0.0, available - outgoingLeft - outgoingRight);
        sheet[i].water[layer] = remaining;
        work[i].ratio = 0.0;
        work[i].retained = 1.0;
        var rightShare = 0.0;
        if available > 0.0 {
            work[i].ratio = outgoingLeft / available;
            work[i].retained = remaining / available;
            rightShare = outgoingRight / available;
        }
        // Once consumed, reuse the water scratch slots for per-pigment mass.
        for (var k = 0u; k < N; k++) {
            let mixed = sheet[i].pigment[k].mobile[layer] + fromLeft[k];
            work[i].forward[k] = mixed;
            fromLeft[k] = mixed * rightShare;
            work[i].flux[k] = fromLeft[k];
        }
        leftFlux = rightFlux;
    }
    var fromRight: array<f32, N>;
    for (var remainingCells = hi - lo + 1u; remainingCells > 0u; remainingCells--) {
        let i = first + (lo + remainingCells - 1u) * stride;
        for (var k = 0u; k < N; k++) {
            let mixed = work[i].forward[k] + fromRight[k];
            fromRight[k] = mixed * work[i].ratio;
            let sent = fromRight[k] + work[i].flux[k];
            sheet[i].pigment[k].mobile[layer] = select(mixed * work[i].retained, mixed - sent,
                                                       work[i].retained > 0.5);
        }
    }
}

fn sweep(line: u32, second: bool) {
    let vertical = (order.reverseAxes != 0u) != second;
    let count = select(params.ny, params.nx, vertical);
    if line >= count { return; }
    let length = select(params.nx, params.ny, vertical);
    let first = select(line * params.nx, line, vertical);
    let stride = select(1u, params.nx, vertical);
    if !second {
        var anyWet = false;
        for (var j = 0u; j < length; j++) {
            let i = first + j * stride;
            let wet = any(sheet[i].water > vec2f(0.0));
            work[i].initiallyDry = select(1u, 0u, wet);
            anyWet = anyWet || wet;
        }
        if anyWet { atomicStore(&order.wasWet, 1u); }
    }
    transport(first, stride, length, 0u, params.surfaceDiff);
    transport(first, stride, length, 1u, params.poreDiff * select(1.0, params.crossgrain, vertical));
}

@compute @workgroup_size(32)
fn firstSweep(@builtin(global_invocation_id) gid: vec3u) { sweep(gid.x, false); }

@compute @workgroup_size(32)
fn secondSweep(@builtin(global_invocation_id) gid: vec3u) { sweep(gid.x, true); }

@compute @workgroup_size(8, 8)
fn exchangeAndDry(@builtin(global_invocation_id) gid: vec3u) {
    if gid.x >= params.nx || gid.y >= params.ny { return; }
    let i = gid.y * params.nx + gid.x;
    var cell = sheet[i];
    let wet = any(cell.water > vec2f(0.0));
    if wet && work[i].initiallyDry != 0u && work[i].previouslyExposed == 0u {
        seal(&cell);
    }
    work[i].previouslyExposed = select(0u, 1u, wet);
    if !wet { return; }

    let absorbed = absorbedWater(cell.water, params.capacity, params.infiltration, params.dt);
    let fraction = absorbed / select(1.0, cell.water.x, cell.water.x > 0.0);
    let infiltrated = cell.water + vec2f(-absorbed, absorbed);
    let lost = losses(infiltrated, params.capacity, params.evaporation * params.dt);
    cell.water = infiltrated - lost;
    cell.evaporated += lost.x + lost.y;
    exchange(&cell, fraction, infiltrated, params.capacity, params.dt);
    sheet[i] = cell;
}

@compute @workgroup_size(1)
fn finishStep() {
    if atomicExchange(&order.wasWet, 0u) != 0u {
        order.reverseAxes = 1u - order.reverseAxes;
    }
}
