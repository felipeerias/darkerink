// SPDX-License-Identifier: MPL-2.0
struct Work { previouslyExposed: u32, initiallyDry: u32 }

// One workgroup per line, padded with disconnected zero equations. A row
// (l, r, a, b) represents v[i] = (a,b) + l*v[i-1] + r*v[i+1]. The same
// elimination handles the face water solve and the two pigment RHSs.
var<workgroup> rows: array<vec4f, 1024>;

fn solve(lane: u32) {
    workgroupBarrier();
    // Remove the even equations at each level. Each surviving equation
    // reads only neighbours which remain untouched until back-substitution.
    for (var d = 1u; d < 1024u; d *= 2u) {
        for (var j = (lane+1u)*2u*d-1u; j < 1024u; j += 512u*d) {
            let v = rows[j];
            let a = rows[j-d];
            var b = vec4f(0.0);
            if j+d < 1024u { b = rows[j+d]; }
            let pivot = 1.0 - v.x*a.y - v.y*b.x;
            rows[j] = vec4f(v.x*a.x, v.y*b.y, v.zw + v.x*a.zw + v.y*b.zw)/pivot;
        }
        workgroupBarrier();
    }
    for (var d = 512u; d > 0u; d /= 2u) {
        for (var j = (2u*lane+1u)*d-1u; j < 1024u; j += 512u*d) {
            let v = rows[j];
            var result = v.zw + v.y*rows[j+d].zw;
            if j >= d { result += v.x*rows[j-d].zw; }
            rows[j] = vec4f(v.xy, result);
        }
        workgroupBarrier();
    }
}

// Reuse the x components for a reduction while preserving solved fluxes in z.
fn anyLane(lane: u32, anyWet: bool) -> bool {
    rows[lane].x = select(0.0, 1.0, anyWet);
    workgroupBarrier();
    if lane < 16u {
        var flag = rows[lane].x;
        for (var j = 16u; j < 256u; j += 16u) { flag = max(flag, rows[lane+j].x); }
        rows[lane].x = flag;
    }
    workgroupBarrier();
    if lane == 0u {
        var flag = rows[0].x;
        for (var j = 1u; j < 16u; j++) { flag = max(flag, rows[j].x); }
        rows[0].x = flag;
    }
    return workgroupUniformLoad(&rows[0]).x > 0.0;
}

fn flatFlux(lane: u32, first: u32, stride: u32, length: u32, layer: u32, diffusivity: f32) {
    // Include all faces. Dry-dry and sealed boundary faces transfer zero.
    let scale = params.dt * diffusivity / (params.spacing * params.spacing);
    for (var j = lane; j < 1024u; j += 256u) {
        var equation = vec4f(0.0);
        if j+1u < length {
            let i = first + j*stride;
            let a = sheet[i].water[layer];
            let b = sheet[i+stride].water[layer];
            let total = a+b;
            var c = scale*total/(2.0*params.capacity+total);
            if layer == 1u { c = scale*poreFactor(i, i+stride)*total/params.capacity; }
            let weight = c/(1.0+2.0*c);
            equation = vec4f(weight, weight, weight*(a-b), 0.0);
        }
        rows[j] = equation;
    }
    storageBarrier();
    solve(lane);
}

fn transport(lane: u32, first: u32, stride: u32, length: u32, layer: u32, diffusivity: f32) {
    if layer == 0u {
        filmFlux(lane, first, stride, length, diffusivity);
    } else {
        flatFlux(lane, first, stride, length, layer, diffusivity);
    }
    // There is exactly one signed transfer per face. Form outgoing
    // fractions of available water before overwriting the fluxes.
    var mix: array<vec4f, 4>;
    var retained: array<f32, 4>;
    for (var r = 0u; r < 4u; r++) {
        let j = lane+256u*r;
        if j >= length { continue; }
        let i = first + j*stride;
        var left = 0.0;
        if j > 0u { left = rows[j-1u].z; }
        let right = rows[j].z;
        let available = sheet[i].water[layer] + max(left, 0.0) + max(-right, 0.0);
        let out = max(vec2f(-left, right), vec2f(0.0));
        let remaining = max(0.0, available-out.x-out.y);
        sheet[i].water[layer] = remaining;
        let divisor = select(1.0, available, available > 0.0);
        mix[r] = vec4f(out/divisor, sheet[i].pigment[0].mobile[layer], 0.0);
        if N == 2u { mix[r].w = sheet[i].pigment[N-1u].mobile[layer]; }
        retained[r] = select(1.0, remaining/divisor, available > 0.0);
    }
    workgroupBarrier();
    // The implicit mixing equation takes the outgoing fraction of each
    // neighbour. No face can transport pigment in both directions.
    for (var r = 0u; r < 4u; r++) { rows[lane+256u*r] = mix[r]; }
    workgroupBarrier();
    var equations: array<vec4f, 4>;
    for (var r = 0u; r < 4u; r++) {
        let j = lane+256u*r;
        var l = 0.0;
        var h = 0.0;
        if j > 0u { l = rows[j-1u].y; }
        if j+1u < length { h = rows[j+1u].x; }
        equations[r] = vec4f(l, h, mix[r].zw);
    }
    workgroupBarrier();
    for (var r = 0u; r < 4u; r++) { rows[lane+256u*r] = equations[r]; }
    solve(lane);
    for (var r = 0u; r < 4u; r++) {
        let j = lane+256u*r;
        if j >= length { continue; }
        for (var k = 0u; k < N; k++) {
            let mixed = rows[j][k+2u];
            let sent = mixed*mix[r].x + mixed*mix[r].y;
            sheet[first+j*stride].pigment[k].mobile[layer] =
                select(mixed*retained[r], mixed-sent, retained[r] > 0.5);
        }
    }
    workgroupBarrier();
}

fn sweep(line: u32, lane: u32, second: bool) {
    let vertical = (order.reverseAxes != 0u) != second;
    let count = select(params.ny, params.nx, vertical);
    let length = select(0u, select(params.nx, params.ny, vertical), line < count);
    let first = select(line*params.nx, line, vertical);
    let stride = select(1u, params.nx, vertical);
    // Dry lines have no conductive faces. Reduce the wet flags before
    // allocating any work to either solve. Reuse the equation storage.
    var anyWet = false;
    for (var j = lane; j < length; j += 256u) {
        let i = first + j*stride;
        let wet = any(sheet[i].water > vec2f(0.0));
        if !second { work[i].initiallyDry = select(1u, 0u, wet); }
        anyWet = anyWet || wet;
    }
    if !anyLane(lane, anyWet) { return; }
    if !second && lane == 0u { atomicStore(&order.wasWet, 1u); }
    transport(lane, first, stride, length, 0u, params.surfaceDiff);
    transport(lane, first, stride, length, 1u, params.poreDiff * select(1.0, params.crossgrain, vertical));
}

@compute @workgroup_size(256)
fn firstSweep(@builtin(workgroup_id) id: vec3u, @builtin(local_invocation_index) lane: u32) {
    sweep(id.x, lane, false);
}

@compute @workgroup_size(256)
fn secondSweep(@builtin(workgroup_id) id: vec3u, @builtin(local_invocation_index) lane: u32) {
    sweep(id.x, lane, true);
}
