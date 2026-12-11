// SPDX-License-Identifier: MPL-2.0
// One invocation owns a sealed row or column. No neighbouring invocation writes
// its face solve. Alternate the axes only on steps which start with water.
struct Cell {
    water: vec2f,
    pigment: vec2f,
    bound: f32,
    poreBound: f32,
    evaporated: f32,
    sealed: f32,
}

struct Work {
    ratio: f32,
    forward: f32,
    flux: f32,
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
    capture: f32,
    releaseRate: f32,
    passage: f32,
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

fn sealRewetted(original: f32, previousCoat: f32) -> f32 {
    if original - previousCoat <= 1e-10 {
        return previousCoat;
    }
    if previousCoat != 0.0 {
        // A second resolvable coat at this cell needs more storage than the pilot.
        return -1.0;
    }
    return original;
}

@compute @workgroup_size(8, 8)
fn addDose(@builtin(global_invocation_id) gid: vec3u) {
    if gid.x >= params.nx || gid.y >= params.ny { return; }
    let i = gid.y * params.nx + gid.x;
    let water = dose[i];
    if water > 0.0 && all(sheet[i].water == vec2f(0.0)) {
        sheet[i].sealed = sealRewetted(sheet[i].bound, sheet[i].sealed);
    }
    sheet[i].water.x += water;
    sheet[i].pigment.x += dose[i + params.nx * params.ny];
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
        work[i].forward = forward;
    }
    var flux = 0.0;
    work[first + hi * stride].flux = 0.0;
    for (var j = hi; j > lo; j--) {
        let i = first + (j - 1u) * stride;
        flux = work[i].forward + work[i].ratio * flux;
        work[i].flux = flux;
    }

    // Implicit upstream mixing. Across a face only one direction can carry
    // pigment. The two triangular substitutions therefore have unit pivots.
    var leftFlux = 0.0;
    var fromLeft = 0.0;
    for (var j = lo; j <= hi; j++) {
        let i = first + j * stride;
        let rightFlux = work[i].flux;
        let available = sheet[i].water[layer] + max(leftFlux, 0.0) + max(-rightFlux, 0.0);
        let outgoingLeft = max(-leftFlux, 0.0);
        let outgoingRight = max(rightFlux, 0.0);
        let remaining = max(0.0, available - outgoingLeft - outgoingRight);
        sheet[i].water[layer] = remaining;
        let mixed = sheet[i].pigment[layer] + fromLeft;
        work[i].forward = mixed;
        work[i].ratio = 0.0;
        work[i].retained = 1.0;
        fromLeft = 0.0;
        if available > 0.0 {
            work[i].ratio = outgoingLeft / available;
            work[i].retained = remaining / available;
            fromLeft = mixed * (outgoingRight / available);
        }
        // This face's water flux has been consumed. Reuse its scratch slot for
        // the exact pigment transfer the cell to the right receives.
        work[i].flux = fromLeft;
        leftFlux = rightFlux;
    }
    var fromRight = 0.0;
    for (var remainingCells = hi - lo + 1u; remainingCells > 0u; remainingCells--) {
        let i = first + (lo + remainingCells - 1u) * stride;
        let mixed = work[i].forward + fromRight;
        fromRight = mixed * work[i].ratio;
        let sent = fromRight + work[i].flux;
        sheet[i].pigment[layer] = select(mixed * work[i].retained, mixed - sent,
                                         work[i].retained > 0.5);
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

// WGSL has no expm1. The small-x expansion retains trace fluxes at the edge.
fn oneMinusExp(x: f32) -> f32 {
    if x <= 0.125 {
        return x * (1.0 - x * (0.5 - x * (1.0/6.0 - x * (1.0/24.0 - x/120.0))));
    }
    return 1.0 - exp(-x);
}

fn integratedDecay(rate: f32) -> f32 {
    if rate > 0.0 { return oneMinusExp(params.dt * rate) / rate; }
    return params.dt;
}

@compute @workgroup_size(8, 8)
fn exchangeAndDry(@builtin(global_invocation_id) gid: vec3u) {
    if gid.x >= params.nx || gid.y >= params.ny { return; }
    let i = gid.y * params.nx + gid.x;
    var cell = sheet[i];
    let wet = any(cell.water > vec2f(0.0));
    if wet && work[i].initiallyDry != 0u && work[i].previouslyExposed == 0u {
        cell.sealed = sealRewetted(cell.bound, cell.sealed);
    }
    work[i].previouslyExposed = select(0u, 1u, wet);
    if !wet { return; }

    // Exact local infiltration with a finite vacant pore inventory.
    if cell.water.x > 0.0 {
        let vacant = max(0.0, params.capacity - cell.water.y);
        let small = min(cell.water.x, vacant);
        let large = max(cell.water.x, vacant);
        let k = params.infiltration / params.capacity;
        let factor = k * integratedDecay(k * (large - small));
        let absorbed = min(small, small * (large * factor / (1.0 + small * factor)));
        let transferred = cell.pigment.x * (absorbed / cell.water.x);
        cell.water += vec2f(-absorbed, absorbed);
        cell.pigment += vec2f(-transferred, params.passage * transferred);
        cell.bound += (1.0 - params.passage) * transferred;
    }

    let water = cell.water.x + cell.water.y;
    let mobile = cell.pigment.x + cell.pigment.y;
    let release = params.releaseRate * min(water / params.capacity, 1.0);
    let capture = params.capture;
    let rate = capture + release;
    let survival = exp(-params.dt * capture);
    let boundSurvival = exp(-params.dt * release);
    let releaseLoss = oneMinusExp(params.dt * release);
    let switching = oneMinusExp(params.dt * rate);
    let denominator = select(1.0, rate, rate > 0.0);
    let fromBound = (release / denominator) * switching;
    let fromMobile = max(0.0, fromBound - survival * releaseLoss);
    let captured = (capture / denominator) * switching;
    let staysBound = exp(-params.dt * rate) + captured;
    let shares = cell.water / water;
    let firstCapture = capture * exp(-params.dt * min(capture, release))
                     * integratedDecay(abs(capture - release));
    let boundRebound = select(releaseLoss - fromBound, staysBound - boundSurvival, fromBound > 0.5);
    let rebound = max(0.0, boundRebound) * cell.bound
                + max(0.0, captured - firstCapture) * mobile;
    let retainedPore = select(boundSurvival * cell.poreBound, cell.poreBound - releaseLoss * cell.poreBound,
                              params.dt * release <= 0.5);
    cell.poreBound = retainedPore + firstCapture * cell.pigment.y + shares.y * rebound;
    // Debit and credit the same net transfer. Only a reservoir which loses
    // most of its own contents needs the positive survival form for faint tails.
    let leavingBound = fromBound * cell.bound;
    let toBound = captured * cell.pigment - shares * leavingBound;
    let toPore = fromMobile * (shares.y * cell.pigment.x - shares.x * cell.pigment.y);
    let released = leavingBound + fromMobile * mobile;
    cell.bound = select(cell.bound + (toBound.x + toBound.y), staysBound * cell.bound + captured * mobile,
                        fromBound > 0.5);
    cell.pigment = select(cell.pigment - (toBound + vec2f(toPore, -toPore)),
                          survival * cell.pigment + shares * released,
                          captured + fromMobile * shares.yx > vec2f(0.5));
    cell.poreBound = min(cell.poreBound, cell.bound);
    if cell.sealed > 0.0 {
        let survivingCoat = select(cell.sealed * boundSurvival, cell.sealed - releaseLoss * cell.sealed,
                                   params.dt * release <= 0.5);
        cell.sealed = min(cell.bound, survivingCoat);
    }

    // Consume the air-side demand from the surface first. The remaining pore
    // loss integrates square-root activity and reaches zero in finite time.
    let demand = params.evaporation * params.dt;
    let filmLoss = min(cell.water.x, demand);
    let root = sqrt(cell.water.y);
    let rootLoss = min(root, (demand - filmLoss) / (2.0 * sqrt(params.capacity)));
    let poreLoss = select(min(cell.water.y, rootLoss * (2.0 * root - rootLoss)),
                          cell.water.y, rootLoss == root);
    cell.water -= vec2f(filmLoss, poreLoss);
    cell.evaporated += filmLoss + poreLoss;
    if cell.water.x == 0.0 {
        cell.bound += cell.pigment.x;
        cell.pigment.x = 0.0;
    }
    if cell.water.y == 0.0 {
        cell.bound += cell.pigment.y;
        cell.poreBound += cell.pigment.y;
        cell.pigment.y = 0.0;
    }
    sheet[i] = cell;
}

@compute @workgroup_size(1)
fn finishStep() {
    if atomicExchange(&order.wasWet, 0u) != 0u {
        order.reverseAxes = 1u - order.reverseAxes;
    }
}
