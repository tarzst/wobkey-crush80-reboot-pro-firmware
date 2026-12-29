// Generate real C8 v3 packets for the emulated USB endpoint.
import * as plugin from "../signalrgb/fullboard/Crush80.js";

const reports = [];
let reply = [];
globalThis.device = {
    color(x, y) { return [x * 6, y * 23, 255 - x - y]; },
    write(p, n) {
        if (n !== 64 || p.length !== n || p[0] !== 13 ||
            p.slice(60).join() !== "67,56,3,90" || reply.length) throw Error("bad OUT");
        reports.push(p);
        if (p[1] === 254 || (p[1] & 15) === 5) reply = p.slice(0, 8);
        return n;
    },
    read() { return reply.splice(0); },
    getLastReadSize() { return 8; },
    clearReadBuffer() { reply = []; },
    setFrameRateTarget() {},
    log() {}
};
const positions = plugin.LedPositions();
const [w, h] = plugin.Size();
if (positions.length !== 109 || new Set(positions.map(p => p.join())).size !== 109 ||
    new Set(plugin.LedNames()).size !== 109 ||
    positions.some(([x, y]) => x < 0 || x >= w || y < 0 || y >= h)) throw Error("layout");
plugin.Initialize();
plugin.Render();
const first = reports.slice();
let time = 0;
Date.now = () => time;
function diagnostic(mode, active) {
    globalThis.LedCheck = mode;
    plugin.Render();
    const planes = reports.slice(-6).flatMap(p => p.slice(4, 60));
    for (let i = 0; i < 109; i++) {
        const color = [planes[i], planes[i+112], planes[i+224]];
        const expected = [0, 0, 0];
        if (i >= 92 && (active === -1 || i === active)) expected[i < 98 ? 0 : i < 104 ? 1 : 2] = 255;
        if (color.join() !== expected.join()) throw Error("diagnostic " + mode + " at " + i);
    }
}
diagnostic("Zones", -1);
for (let i = 0; i <= 17; i++) {
    time = 500 * i;
    diagnostic("Chase", 92 + i % 17);
}
globalThis.LedCheck = "Off";
plugin.Render();
if (reports.slice(-6).some((p,i) => p.slice(4,60).join() !== first[1+i].slice(4,60).join()))
    throw Error("canvas did not resume");
plugin.Shutdown();
first.push(reports[reports.length - 1]);
if (first.length !== 8) throw Error("expected probe, six fragments and release");
console.log(JSON.stringify({reports: first, positions}));
