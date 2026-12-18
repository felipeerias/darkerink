// SPDX-License-Identifier: MPL-2.0
// The carrier is shared by all pigments. Each dry coat is a subset of the
// bound mass. The active layer contains the rest plus the mobile pigment.
// Sticky per-painting status. Only read back at explicit checks.
const COAT_OVERFLOW = 1u;
const PORE_OVERFLOW = 2u;
const SPILL_FAILURE = 4u;
const LIMIT_FAILURE = 8u;

struct Paint {
    capture: f32,
    releaseRate: f32,
    passage: f32,
}

struct Pigment {
    mobile: vec2f,
    bound: f32,
    poreBound: f32,
}

struct Cell {
    water: vec2f,
    pigment: array<Pigment, N>,
    evaporated: f32,
    sealed: array<array<f32, N>, COATS>,
}

// A rounded-up difference could make two f32 coats sum to more than their
// parent when read at higher precision. If the remainder is the larger
// part, subtracting it from the parent is exact (Sterbenz's lemma).
fn unclaimed(total: f32, used: f32) -> f32 {
    let rest = max(0.0, total - used);
    if rest > used && total - rest < used {
        return bitcast<f32>(bitcast<u32>(rest) - 1u);
    }
    return rest;
}

fn seal(cell: ptr<function, Cell>) {
    var next = 0u;
    var unsealed: array<f32, N>;
    var mass = 0.0;
    for (var k = 0u; k < N; k++) {
        var amount = (*cell).pigment[k].bound;
        for (var j = 0u; j < COATS; j++) {
            let previous = (*cell).sealed[j][k];
            if previous > 0.0 { next = max(next, j + 1u); }
            amount = unclaimed(amount, previous);
        }
        unsealed[k] = max(0.0, amount);
        mass += unsealed[k];
    }
    if mass <= 1e-10 { return; }
    if next >= COATS {
        // Propagate unsupported histories to the evaluator.
        atomicOr(&faults, COAT_OVERFLOW);
        return;
    }
    (*cell).sealed[next] = unsealed;
}

fn addSurface(cell: ptr<function, Cell>, water: f32) {
    if water > 0.0 && all((*cell).water == vec2f(0.0)) { seal(cell); }
}

// WGSL has no expm1. Preserve small transfers near the wet front.
fn oneMinusExp(x: f32) -> f32 {
    if x <= 0.125 {
        return x * (1.0 - x * (0.5 - x * (1.0/6.0 - x * (1.0/24.0 - x/120.0))));
    }
    return 1.0 - exp(-x);
}

fn integratedDecay(rate: f32, dt: f32) -> f32 {
    if rate > 0.0 { return oneMinusExp(dt * rate) / rate; }
    return dt;
}

fn absorbedWater(water: vec2f, capacity: f32, infiltration: f32, dt: f32) -> f32 {
    let vacant = max(0.0, capacity - water.y);
    let small = min(water.x, vacant);
    let large = max(water.x, vacant);
    let k = infiltration / capacity;
    let factor = k * integratedDecay(k * (large - small), dt);
    return min(small, small * (large * factor / (1.0 + small * factor)));
}

fn losses(water: vec2f, capacity: f32, demand: f32) -> vec2f {
    let filmLoss = min(water.x, demand);
    let root = sqrt(water.y);
    let rootLoss = min(root, (demand - filmLoss) / (2.0 * sqrt(capacity)));
    let poreLoss = select(min(water.y, rootLoss * (2.0 * root - rootLoss)), water.y, rootLoss == root);
    return vec2f(filmLoss, poreLoss);
}

fn exchange(cell: ptr<function, Cell>, fraction: f32, wetWater: vec2f, capacity: f32, dt: f32) {
    let water = wetWater.x + wetWater.y;
    let shares = wetWater / select(1.0, water, water > 0.0);
    for (var k = 0u; k < N; k++) {
        var pigment = (*cell).pigment[k];
        let paint = paints[k];
        let transferred = pigment.mobile.x * fraction;
        pigment.mobile += vec2f(-transferred, paint.passage * transferred);
        pigment.bound += (1.0 - paint.passage) * transferred;

        let mobile = pigment.mobile.x + pigment.mobile.y;
        let release = paint.releaseRate * min(water / capacity, 1.0);
        let capture = paint.capture;
        let rate = capture + release;
        let survival = exp(-dt * capture);
        let boundSurvival = exp(-dt * release);
        let releaseLoss = oneMinusExp(dt * release);
        let switching = oneMinusExp(dt * rate);
        let denominator = select(1.0, rate, rate > 0.0);
        let fromBound = (release / denominator) * switching;
        let fromMobile = max(0.0, fromBound - survival * releaseLoss);
        let captured = (capture / denominator) * switching;
        let staysBound = exp(-dt * rate) + captured;
        let firstCapture = capture * exp(-dt * min(capture, release))
                         * integratedDecay(abs(capture - release), dt);
        let boundRebound = select(releaseLoss - fromBound, staysBound - boundSurvival, fromBound > 0.5);
        let rebound = max(0.0, boundRebound) * pigment.bound + max(0.0, captured - firstCapture) * mobile;
        let retainedPore = select(boundSurvival * pigment.poreBound,
                                  pigment.poreBound - releaseLoss * pigment.poreBound, dt * release <= 0.5);
        pigment.poreBound = retainedPore + firstCapture * pigment.mobile.y + shares.y * rebound;

        // Reuse the net transfer for both reservoirs. A nearly empty reservoir
        // instead needs the positive survival form to retain its faint tail.
        let leavingBound = fromBound * pigment.bound;
        let toBound = captured * pigment.mobile - shares * leavingBound;
        let toPore = fromMobile * (shares.y * pigment.mobile.x - shares.x * pigment.mobile.y);
        let released = leavingBound + fromMobile * mobile;
        pigment.bound = select(pigment.bound + (toBound.x + toBound.y),
                               staysBound * pigment.bound + captured * mobile, fromBound > 0.5);
        pigment.mobile = select(pigment.mobile - (toBound + vec2f(toPore, -toPore)),
                                survival * pigment.mobile + shares * released,
                                captured + fromMobile * shares.yx > vec2f(0.5));
        pigment.poreBound = min(pigment.poreBound, pigment.bound);
        var available = pigment.bound;
        for (var j = 0u; j < COATS; j++) {
            let coat = (*cell).sealed[j][k];
            if coat > 0.0 {
                let surviving = select(coat * boundSurvival, coat - releaseLoss * coat, dt * release <= 0.5);
                let kept = min(available, surviving);
                (*cell).sealed[j][k] = kept;
                available = unclaimed(available, kept);
            }
        }
        // Water has already advanced through evaporation.
        if (*cell).water.x == 0.0 {
            pigment.bound += pigment.mobile.x;
            pigment.mobile.x = 0.0;
        }
        if (*cell).water.y == 0.0 {
            pigment.bound += pigment.mobile.y;
            pigment.poreBound += pigment.mobile.y;
            pigment.mobile.y = 0.0;
        }
        (*cell).pigment[k] = pigment;
    }
}
