// SPDX-License-Identifier: MPL-2.0
import {readFile} from "node:fs/promises";
import {test} from "node:test";
import assert from "node:assert/strict";
import {createSession, describe, requestDevice} from "../../webgpu/session.js";

const example = JSON.parse(await readFile(new URL("../../examples/webgpu/crossing.json", import.meta.url)));
const parallel = {solver: "sweeps", parallel: true, raster: true, sparse: true};
globalThis.GPUShaderStage = {COMPUTE: 1};
globalThis.GPUBufferUsage = {STORAGE: 1, UNIFORM: 2, COPY_SRC: 4, COPY_DST: 8};
globalThis.fetch = url => ({ok: true, text: () => readFile(url, "utf8")});

// Only exercise resource ownership and asynchronous setup. The Chromium smoke
// test executes the shaders and checks actual fields on a separate GPUDevice.
function mockDevice(failAt) {
    const buffers = [];
    let lose;
    const lost = new Promise(resolve => { lose = resolve; });
    return {
        buffers, lost, lose,
        limits: {maxBufferSize: 1e8, maxStorageBufferBindingSize: 1e8, maxComputeWorkgroupsPerDimension: 65535},
        queue: {writeBuffer() {}},
        createShaderModule() {}, createBindGroupLayout() {}, createPipelineLayout() {}, createBindGroup() {},
        async createComputePipelineAsync() { return {getBindGroupLayout() {}}; },
        createBuffer({size}) {
            if (buffers.length === failAt) throw new Error("Injected allocation failure");
            const entry = {size, destroyed: 0, destroy() { this.destroyed++; }};
            buffers.push(entry);
            return entry;
        },
    };
}

test("capabilities describe a specific variant before requesting a device", async () => {
    const {capabilities, requirements} = await describe(parallel);
    assert.equal(capabilities.maxAxis, 1024);
    assert.equal(capabilities.maxActivePigments, 2);
    assert.equal((await describe({solver: "sweeps"})).capabilities.maxActivePigments, 10);
    const adapter = {requestDevice: options => options};
    assert.deepEqual(await requestDevice(adapter, parallel), requirements);
    await assert.rejects(requestDevice(adapter, {solver: "unsplit", parallel: true}), /require sweeps/);
    await assert.rejects(requestDevice(adapter, {solver: "unsplit", raster: true}), /raster unsupported/);
    const device = mockDevice();
    const changed = changes => ({...example, spec: {...example.spec, ...changes}});
    await assert.rejects(createSession(device, changed({nx: 1025}), parallel), /solver's limits/);
    await assert.rejects(createSession(device, changed({coats: 9}), parallel), /sealed coats/);
    await assert.rejects(createSession(device, changed({surface: [0, 1]}), parallel), /paper data/);
    device.limits.maxBufferSize = 64;
    await assert.rejects(createSession(device, example, parallel), /buffer limit/);
    assert.equal(device.buffers.length, 0);
});

test("every allocation is released once on failure in solver, renderer or raster", async () => {
    const complete = mockDevice();
    const painting = await createSession(complete, example, parallel);
    assert.equal(painting.bytes, complete.buffers.reduce((sum, b) => sum+b.size, 0));
    painting.dispose();
    painting.dispose();
    assert.ok(complete.buffers.length > 8 && complete.buffers.every(b => b.destroyed === 1));
    for (let i = 0; i < complete.buffers.length; i++) {
        const device = mockDevice(i);
        await assert.rejects(createSession(device, example, parallel), /Injected allocation failure/);
        assert.equal(device.buffers.length, i);
        assert.ok(device.buffers.every(b => b.destroyed === 1));
    }
    const device = mockDevice();
    const optics = {...example.optics, visibility: .25};
    await assert.rejects(createSession(device, {...example, optics}, {solver: "unsplit"}), /pore visibility/);
    assert.ok(device.buffers.length > 0 && device.buffers.every(b => b.destroyed === 1));
});

test("a shared device and borrowed renderer outlive sessions, loss ends operations", async () => {
    const device = mockDevice();
    const renderer = {allocatedBufferBytes: 8, dispose() { assert.fail("borrowed renderer destroyed"); }};
    const open = () => createSession(device, example, parallel, {renderer});
    const [one, two] = await Promise.all([open(), open()]);
    const pending = one.advanceThrough(0);
    await assert.rejects(one.render(), /already in progress/);
    await Promise.all([pending, two.advanceThrough(0)]);
    one.dispose();
    await assert.rejects(one.check(), /disposed/);
    await two.advanceThrough(0);
    device.lose({message: "simulated loss"});
    await device.lost;
    await assert.rejects(two.render(), /simulated loss/);
    await assert.rejects(open(), /simulated loss/);
    two.dispose();
    assert.ok(device.buffers.every(b => b.destroyed === 1));
});


test("cached sheets are validated before reuse and caller arrays remain checked", async t => {
    const {createHash} = await import("node:crypto");
    const {nx, ny} = example.spec;
    const cells = nx*ny;
    const data = new Float32Array(2*cells);
    const descriptor = () => ({
        url: "sheet.bin", sha256: createHash("sha256").update(data).digest("hex"),
    });
    let reads = 0;
    const fetchShader = globalThis.fetch;
    t.mock.method(globalThis, "fetch", url => {
        if (!url.pathname.endsWith("sheet.bin")) return fetchShader(url);
        reads++;
        return {ok: true, arrayBuffer: () => data.buffer.slice(0)};
    });
    const open = (surface, width = nx) =>
        createSession(mockDevice(), {...example, spec: {...example.spec, nx: width, surface}}, parallel);
    const valid = descriptor();
    (await open(valid)).dispose();
    (await open(valid)).dispose();
    await assert.rejects(open(valid, nx-1), /paper data/);
    assert.equal(reads, 1);
    data[1] = -1;
    const invalid = descriptor();
    await assert.rejects(open(invalid), /paper data/);
    await assert.rejects(open(invalid), /paper data/);
    assert.equal(reads, 3);
    await assert.rejects(open({...valid}), /specimen/);
    data[1] = 1;
    (await open(data)).dispose();
    data[0] = Infinity;
    await assert.rejects(open(data), /paper data/);
});
