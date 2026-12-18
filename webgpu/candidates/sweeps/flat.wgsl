// SPDX-License-Identifier: MPL-2.0
fn poreFactor(a: u32, b: u32) -> f32 {
    return 1.0;
}

fn filmFlux(lane: u32, first: u32, stride: u32, length: u32, diffusivity: f32) {
    flatFlux(lane, first, stride, length, 0u, diffusivity);
}
