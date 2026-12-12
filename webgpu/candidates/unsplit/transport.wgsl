// SPDX-License-Identifier: MPL-2.0
struct Cell {
    // Water and suspended pigment in the surface and pore reservoirs.
    mobile: vec4f,
    // Bound pigment, its pore-origin subset, lost water, and the sealed coat.
    solid: vec4f,
}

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
    capture: f32,
    release: f32,
    passage: f32,
    uniform_sheet: u32,
}

@group(0) @binding(0) var<uniform> p: Params;
@group(0) @binding(1) var<storage, read> before: array<Cell>;
@group(0) @binding(2) var<storage, read_write> after: array<Cell>;
@group(0) @binding(3) var<storage, read> history: array<History>;
@group(0) @binding(4) var<storage, read_write> next_history: array<History>;
@group(0) @binding(5) var<storage, read> dose_water: array<f32>;
@group(0) @binding(6) var<storage, read> dose_pigment: array<f32>;

fn seal(old: vec4f, newly_wet: bool) -> f32 {
    if newly_wet && old.x - old.w > 1e-10 {
        // A negative sentinel makes a second local sealed coat an explicit
        // capability failure when a client reads the finite-drop diagnostics.
        if old.w != 0.0 { return -1.0; }
        return old.x;
    }
    return old.w;
}

@compute @workgroup_size(8, 8)
fn apply(@builtin(global_invocation_id) at: vec3u) {
    if at.x >= p.width || at.y >= p.height { return; }
    let i = at.x + at.y * p.width;
    var cell = before[i];
    let water = dose_water[i];
    cell.solid.w = seal(cell.solid, cell.mobile.x + cell.mobile.y == 0.0 && water > 0.0);
    let old = Water(vec3f(cell.mobile.xy, cell.solid.z), history[i].fine);
    let supplied = add_water(old, vec3f(water, 0.0, 0.0));
    cell.mobile.x = supplied.value.x;
    cell.mobile.z += dose_pigment[i];
    after[i] = cell;
    next_history[i] = History(supplied.fine, history[i].exposed);
}

// Signed transfer into the central cell. Both cells evaluate the same face
// conductivity. The pigment travels at the donor cell's concentration.
fn incoming(here: vec4f, other: vec4f, pore_axis: f32) -> vec4f {
    let sums = here.xy + other.xy;
    let mobility = vec2f(p.surface_diffusivity * sums.x / (2.0 * p.capacity + sums.x),
                         p.pore_diffusivity * pore_axis * sums.y / p.capacity);
    let water = (p.dt * p.inv_dx_squared) * mobility * (other.xy - here.xy);
    let donor_water = select(here.xy, other.xy, water > vec2f(0.0));
    let donor_pigment = select(here.zw, other.zw, water > vec2f(0.0));
    let carrier = select(vec2f(1.0), donor_water, donor_water > vec2f(0.0));
    return vec4f(water, (water / carrier) * donor_pigment);
}

// (1-exp(-x))/x, including the removable singularity. The small-x
// polynomial avoids cancellation in both infiltration and exchange.
fn exp_average(x: f32) -> f32 {
    if x <= 0.125 {
        return 1.0 - x * (0.5 - x * (1.0/6.0 - x * (1.0/24.0 - x/120.0)));
    }
    return (1.0 - exp(-x)) / x;
}

fn react(i: u32, advected: Water, mobile_pigment: vec2f, stores: vec4f, sealed: f32) {
    var film = advected.value.x;
    var pore = advected.value.y;
    var top = mobile_pigment.x;
    var deep = mobile_pigment.y;
    var bound = stores.x;
    var from_pore = stores.y;
    let vacancy = max(0.0, p.capacity - pore);
    let low = min(film, vacancy);
    let high = max(film, vacancy);
    let k = p.dt * p.infiltration / p.capacity;
    let integral = k * exp_average(k * abs(vacancy - film));
    let absorbed = min(low, low * (high * integral / (1.0 + low * integral)));
    let carried = top * (absorbed / select(1.0, film, film > 0.0));
    let infiltrated = add_water(advected, vec3f(-absorbed, absorbed, 0.0));
    film = infiltrated.value.x;
    pore = infiltrated.value.y;
    top -= carried;
    deep += p.passage * carried;
    bound += (1.0 - p.passage) * carried;

    let total = film + pore;
    let release = p.release * min(1.0, total / p.capacity);
    let capture = select(0.0, p.capture, total > 0.0);
    let mobile = top + deep;
    let pore_share = pore / select(1.0, total, total > 0.0);
    let top_share = film / select(1.0, total, total > 0.0);
    let rate = capture + release;
    let switching = (rate * p.dt) * exp_average(rate * p.dt);
    let divisor = select(1.0, rate, rate > 0.0);
    let released_fraction = (release / divisor) * switching;
    let captured_fraction = (capture / divisor) * switching;
    let pure_release = release * p.dt * exp_average(release * p.dt);
    let survival = exp(-capture * p.dt);
    let bound_survival = exp(-release * p.dt);
    let stays_bound = exp(-rate * p.dt) + captured_fraction;
    let first_capture = capture * exp(-p.dt * min(capture, release))
                        * p.dt * exp_average(p.dt * abs(capture - release));
    let recapture = select(pure_release - released_fraction,
                           stays_bound - bound_survival, released_fraction > 0.5);
    let rebound = max(0.0, recapture) * bound
                  + max(0.0, captured_fraction - first_capture) * mobile;
    from_pore = select(from_pore - pure_release * from_pore, bound_survival * from_pore,
                       release * p.dt > 0.5) + first_capture * deep + pore_share * rebound;

    // Debit and credit each net transfer once. When most pigment leaves a
    // reservoir, compute its small surviving fraction without subtracting
    // nearly equal f32 values. A different reservoir may still lose very little.
    let returned = max(0.0, released_fraction - survival * pure_release);
    let shares = vec2f(top_share, pore_share);
    let suspended = vec2f(top, deep);
    let released = released_fraction * bound;
    let captured = captured_fraction * suspended - shares * released;
    let crossing = returned * (pore_share * top - top_share * deep);
    let result = select(suspended - (captured + vec2f(crossing, -crossing)),
                        survival * suspended + shares * (released + returned * mobile),
                        captured_fraction + shares.yx * returned > vec2f(0.5));
    top = result.x;
    deep = result.y;
    bound = select(bound + (captured.x + captured.y), stays_bound * bound + captured_fraction * mobile,
                   released_fraction > 0.5);
    from_pore = clamp(from_pore, 0.0, bound);
    let surviving = select(sealed - sealed * pure_release, sealed * bound_survival, release * p.dt > 0.5);
    let remaining_sealed = select(min(bound, surviving), sealed, sealed < 0.0);

    let demand = p.evaporation * p.dt;
    let lost_film = min(film, demand);

    let root = sqrt(pore);
    let root_loss = min(root, (demand - lost_film) / (2.0 * sqrt(p.capacity)));
    let lost_pore = select(min(pore, root_loss * (2.0 * root - root_loss)), pore, root_loss == root);
    var dried = add_water(infiltrated, vec3f(-lost_film, -lost_pore, lost_film + lost_pore));
    // At depletion, the whole remaining compartment evaporates, including
    // its sub-ULP fraction. Set that compartment exactly dry for deposition.
    let emptied = vec2<bool>(lost_film == film, lost_pore == pore);
    let base = anchor(infiltrated.value);
    let tail = infiltrated.fine.xy - (infiltrated.value.xy - base.xy);
    let lost_tail = select(vec2f(0.0), tail, emptied);
    dried = add_water(dried, vec3f(0.0, 0.0, lost_tail.x + lost_tail.y));
    film = select(dried.value.x, 0.0, emptied.x);
    pore = select(dried.value.y, 0.0, emptied.y);
    let remaining_fine = select(dried.fine.xy, vec2f(0.0), emptied);
    if film == 0.0 {
        bound += top;
        top = 0.0;
    }
    if pore == 0.0 {
        from_pore += deep;
        bound += deep;
        deep = 0.0;
    }
    after[i] = Cell(vec4f(film, pore, top, deep),
                    vec4f(bound, from_pore, dried.value.z, remaining_sealed));
    next_history[i] = History(vec3f(remaining_fine, dried.fine.z), 1u);
}

@compute @workgroup_size(8, 8)
fn advance(@builtin(global_invocation_id) at: vec3u) {
    if at.x >= p.width || at.y >= p.height { return; }
    let i = at.x + at.y * p.width;
    let cell = before[i];
    var transfer = vec4f(0.0);
    if p.uniform_sheet == 0u {
        if at.x > 0u { transfer += incoming(cell.mobile, before[i-1u].mobile, 1.0); }
        if at.x+1u < p.width { transfer += incoming(cell.mobile, before[i+1u].mobile, 1.0); }
        if at.y > 0u { transfer += incoming(cell.mobile, before[i-p.width].mobile, p.crossgrain); }
        if at.y+1u < p.height { transfer += incoming(cell.mobile, before[i+p.width].mobile, p.crossgrain); }
    }
    let old = Water(vec3f(cell.mobile.xy, cell.solid.z), history[i].fine);
    let advected = add_water(old, vec3f(transfer.xy, 0.0));
    let pigment = cell.mobile.zw + transfer.zw;
    let exposed = advected.value.x + advected.value.y > 0.0;
    let newly_wet = exposed && history[i].exposed == 0u && cell.mobile.x + cell.mobile.y == 0.0;
    let sealed = seal(cell.solid, newly_wet);
    // Most cells outside a finite source remain dry and have no local reaction.
    if exposed {
        react(i, advected, pigment, cell.solid, sealed);
    } else {
        // A depleted carrier leaves any last trace of suspended solids here.
        let dry = vec4f(cell.solid.x + pigment.x + pigment.y,
                        cell.solid.y + pigment.y, cell.solid.z, sealed);
        after[i] = Cell(vec4f(0.0), dry);
        next_history[i] = History(vec3f(0.0, 0.0, history[i].fine.z), 0u);
    }
}
