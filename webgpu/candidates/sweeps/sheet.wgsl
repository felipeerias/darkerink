// SPDX-License-Identifier: MPL-2.0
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

fn poreDose(gid: vec3u, spill: bool) {
    if gid.x >= params.nx || gid.y >= params.ny { return; }
    let i = gid.y * params.nx + gid.x;
    let water = dose[i];
    if water == 0.0 { return; }
    var cell = sheet[i];
    addSurface(&cell, water);
    let absorbed = min(water, max(0.0, params.capacity - cell.water.y));
    if !spill && absorbed < water { atomicOr(&faults, PORE_OVERFLOW); return; }
    cell.water += vec2f(water-absorbed, absorbed);
    sheet[i] = cell;
}

@compute @workgroup_size(8, 8)
fn wetPores(@builtin(global_invocation_id) gid: vec3u) {
    poreDose(gid, false);
}

@compute @workgroup_size(8, 8)
fn prewetPores(@builtin(global_invocation_id) gid: vec3u) {
    poreDose(gid, true);
}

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
