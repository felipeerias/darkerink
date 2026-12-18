// SPDX-License-Identifier: MPL-2.0
// Buffer ownership starts at allocation, including nested shader/blot helpers.
// Nothing here owns the host device, canvas or a borrowed paper buffer.
export async function withBuffers(device, build) {
    const owned = [];
    const allocate = descriptor => {
        const buffer = device.createBuffer(descriptor);
        owned.push(buffer);
        return buffer;
    };
    const dispose = () => {
        while (owned.length) owned.pop().destroy();
    };
    try {
        const component = await build(allocate);
        const allocatedBufferBytes = owned.reduce((sum, b) => sum+b.size, 0);
        return {...component, allocatedBufferBytes, dispose};
    } catch (error) {
        dispose();
        throw error;
    }
}

// A long-lived device should retain only one callback across repeated replays.
const devices = new WeakMap();
export function deviceState(device) {
    if (!devices.has(device)) {
        const state = {lost: null};
        devices.set(device, state);
        device.lost.then(info => { state.lost = new Error("WebGPU device lost. " + info.message); });
    }
    return devices.get(device);
}
