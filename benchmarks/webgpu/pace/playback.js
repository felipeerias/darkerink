// SPDX-License-Identifier: MPL-2.0
import {createSession} from "./session.js";

const now = () => performance.now();
const vsync = () => new Promise(resolve => requestAnimationFrame(resolve));

// The host owns the frame schedule and performance markers.
export async function createPlayer(device, canvas, input, variant) {
    const {ticks} = input;
    const session = await createSession(device, {...input, times: ticks}, variant, {lightPaper: true});
    try {
        const present = await session.presenter(canvas);
        return {
            bytes: session.bytes,
            async draw(i) {
                const start = now();
                const time = await session.advanceThrough(ticks[i]);
                if (time !== ticks[i]) throw new Error("Missed physical stop");
                const advanced = now();
                const fields = await session.render();
                present();
                return {fields, image: session.image, start, advanced, submitted: now()};
            },
            redraw() {
                const start = now();
                present();
                return {start, advanced: start, submitted: now()};
            },
            reservoirs: session.reservoirs,
            check: session.check,
            dispose: session.dispose,
        };
    } catch (error) {
        session.dispose();
        throw error;
    }
}

// In paced mode bound the queue to two outstanding frames. In serial mode
// fence every frame to reveal service time without the refresh-rate ceiling.
export async function play(device, player, hz, count, paced, observe) {
    const rows = [], pending = [];
    let origin, first;
    for (let i = 0; i < count; i++) {
        if (pending.length === (paced ? 2 : 1)) await pending.shift();
        if (paced) {
            let stamp = await vsync();
            origin ??= stamp;
            while (stamp < origin+i*1000/hz-0.5) stamp = await vsync();
            if (document.hidden) throw new Error("Playback hidden");
        }
        const frame = await player.draw(i);
        first ??= frame.start;
        const record = {tick: i+1, start_ms: frame.start-first,
            advance_js_ms: frame.advanced-frame.start, submit_ms: frame.submitted-frame.start};
        rows.push(record);
        pending.push(device.queue.onSubmittedWorkDone().then(() => {
            record.done_ms = now()-first;
        }));
        if (observe) await observe(i+1, frame);
    }
    await Promise.all(pending);
    return rows;
}
