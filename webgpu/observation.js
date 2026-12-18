// SPDX-License-Identifier: MPL-2.0
export async function post(path, body) {
    const response = await fetch(path, {method: "POST", body});
    if (!response.ok) throw new Error(await response.text());
}

export async function snapshot(device, fields, image, cells, fieldBytes, lifted, reservoirs, endpoint) {
    const offset = fieldBytes + cells * 4;
    const size = offset + (lifted?.size ?? 0);
    const buffer = device.createBuffer({size, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ});
    try {
        const encoder = device.createCommandEncoder();
        encoder.copyBufferToBuffer(fields, 0, buffer, 0, fieldBytes);
        encoder.copyBufferToBuffer(image, 0, buffer, fieldBytes, cells * 4);
        if (lifted) encoder.copyBufferToBuffer(lifted, 0, buffer, offset, lifted.size);
        device.queue.submit([encoder.finish()]);
        await buffer.mapAsync(GPUMapMode.READ);
        const bytes = buffer.getMappedRange().slice(0);
        await post(endpoint, reservoirs.length ? new Blob([bytes, reservoirs]) : bytes);
    } finally {
        buffer.destroy();
    }
}
