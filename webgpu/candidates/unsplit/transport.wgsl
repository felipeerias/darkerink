// SPDX-License-Identifier: MPL-2.0
// The public cell keeps a normal f32 value. For water integration we also
// carry its fine part relative to an exactly representable coarse anchor.
struct Water {
    value: vec3f, // film, pore, cumulative evaporation
    fine: vec3f,
}
struct History {
    fine: vec3f,
    exposed: u32,
}

fn anchor(value: vec3f) -> vec3f {
    return bitcast<vec3f>(bitcast<vec3u>(value) & vec3u(0xfffff000u));
}

fn add_water(w: Water, delta: vec3f) -> Water {
    let base = anchor(w.value);
    let fine = w.fine + delta;
    let value = base + fine;
    let next_base = anchor(value);
    // Keep low-order increments while old and new anchors are close enough
    // for their difference to be exact. At a large change of scale restart
    // from the rounded value to avoid cancellation against the old anchor.
    let nearby = (value >= base * 0.5) & (value <= base * 2.0);
    let next_fine = select(value - next_base, (base - next_base) + fine, nearby);
    return Water(value, next_fine);
}

struct Params {
    width: u32,
    height: u32,
    dt: f32,
    inv_dx_squared: f32,
    capacity: f32,
    surface_diffusivity: f32,
    pore_diffusivity: f32,
    crossgrain: f32,
    infiltration: f32,
    evaporation: f32,
    uniform_sheet: u32,
    wet_pores: u32,
}

@group(0) @binding(0) var<uniform> p: Params;
@group(0) @binding(1) var<storage, read> before: array<Cell>;
@group(0) @binding(2) var<storage, read_write> after: array<Cell>;
@group(0) @binding(3) var<storage, read> history: array<History>;
@group(0) @binding(4) var<storage, read_write> next_history: array<History>;
@group(0) @binding(5) var<storage, read> dose_water: array<f32>;
@group(0) @binding(6) var<storage, read> dose_pigment: array<f32>;

@compute @workgroup_size(8, 8)
fn apply(@builtin(global_invocation_id) at: vec3u) {
    if at.x >= p.width || at.y >= p.height { return; }
    let i = at.x + at.y * p.width;
    var cell = before[i];
    let water = dose_water[i];
    addSurface(&cell, water);
    let old = Water(vec3f(cell.water, cell.evaporated), history[i].fine);
    let vacant = max(0.0, p.capacity-cell.water.y);
    let absorbed = select(0.0, min(water, vacant), p.wet_pores != 0u);
    if p.wet_pores == 1u && absorbed < water {
        atomicOr(&faults, PORE_OVERFLOW);
        after[i] = before[i];
        next_history[i] = history[i];
        return;
    }
    let supplied = add_water(old, vec3f(water-absorbed, absorbed, 0.0));
    cell.water = supplied.value.xy;
    for (var k = 0u; k < N; k++) {
        cell.pigment[k].mobile.x += dose_pigment[i + k * p.width * p.height];
    }
    after[i] = cell;
    next_history[i] = History(supplied.fine, history[i].exposed);
}

struct Flux {
    water: vec2f,
    pigment: array<vec2f, N>,
}

// Both cells evaluate the same face. Each species travels at the donor
// concentration on the same signed carrier transfer.
fn incoming(i: u32, j: u32, pore_axis: f32, flux: ptr<function, Flux>) {
    let here = before[i].water;
    let other = before[j].water;
    let sums = here + other;
    let mobility = vec2f(p.surface_diffusivity * sums.x / (2.0 * p.capacity + sums.x),
                         p.pore_diffusivity * pore_axis * sums.y / p.capacity);
    let water = (p.dt * p.inv_dx_squared) * mobility * (other - here);
    let donor = select(here, other, water > vec2f(0.0));
    let fraction = water / select(vec2f(1.0), donor, donor > vec2f(0.0));
    (*flux).water += water;
    for (var k = 0u; k < N; k++) {
        let pigment = select(before[i].pigment[k].mobile, before[j].pigment[k].mobile, water > vec2f(0.0));
        (*flux).pigment[k] += fraction * pigment;
    }
}

@compute @workgroup_size(8, 8)
fn advance(@builtin(global_invocation_id) at: vec3u) {
    if at.x >= p.width || at.y >= p.height { return; }
    let i = at.x + at.y * p.width;
    var cell = before[i];
    var flux: Flux;
    if p.uniform_sheet == 0u {
        if at.x > 0u { incoming(i, i-1u, 1.0, &flux); }
        if at.x+1u < p.width { incoming(i, i+1u, 1.0, &flux); }
        if at.y > 0u { incoming(i, i-p.width, p.crossgrain, &flux); }
        if at.y+1u < p.height { incoming(i, i+p.width, p.crossgrain, &flux); }
    }
    let old = Water(vec3f(cell.water, cell.evaporated), history[i].fine);
    let advected = add_water(old, vec3f(flux.water, 0.0));
    for (var k = 0u; k < N; k++) {
        cell.pigment[k].mobile += flux.pigment[k];
    }
    if all(advected.value.xy == vec2f(0.0)) {
        // The explicit donor bound leaves every wet cell with a positive
        // fraction of its water. Dry cells outside the front have no exchange.
        after[i] = cell;
        next_history[i] = History(vec3f(0.0, 0.0, history[i].fine.z), 0u);
        return;
    }
    if history[i].exposed == 0u && all(cell.water == vec2f(0.0)) { seal(&cell); }
    let absorbed = absorbedWater(advected.value.xy, p.capacity, p.infiltration, p.dt);
    let fraction = absorbed / select(1.0, advected.value.x, advected.value.x > 0.0);
    let infiltrated = add_water(advected, vec3f(-absorbed, absorbed, 0.0));
    let lost = losses(infiltrated.value.xy, p.capacity, p.evaporation * p.dt);
    var dried = add_water(infiltrated, vec3f(-lost, lost.x + lost.y));
    // At depletion, include the sub-ULP fraction in the evaporated inventory.
    let emptied = lost == infiltrated.value.xy;
    let base = anchor(infiltrated.value);
    let tail = infiltrated.fine.xy - (infiltrated.value.xy - base.xy);
    let lost_tail = select(vec2f(0.0), tail, emptied);
    dried = add_water(dried, vec3f(0.0, 0.0, lost_tail.x + lost_tail.y));
    cell.water = select(dried.value.xy, vec2f(0.0), emptied);
    cell.evaporated = dried.value.z;
    exchange(&cell, fraction, infiltrated.value.xy, p.capacity, p.dt);
    after[i] = cell;
    let fine = select(dried.fine.xy, vec2f(0.0), emptied);
    next_history[i] = History(vec3f(fine, dried.fine.z), 1u);
}
