// Exercise the candidate plugin without opening a USB device.
import * as plugin from "../signalrgb/c8usb/Crush80.js";

function check(ok, name) {
    if (!ok) throw new Error(name);
}

for (const [index, page, usage, allowed] of [
    [1, 0xff60, 0x61, false], [3, 0x59, 1, false], [3, 0xff1c, 0x92, false],
    [2, 0xff38, 0x80, false], [3, 0xff38, 0x80, true]
]) {
    check(plugin.Validate({interface: index, usage_page: page, usage}) === allowed, "HID filter");
}

const reports = [];
let phase = 0;
let stale = false;
let reply = [];
globalThis.device = {
    color(x, y) { return [x * 7, y * 23, (phase * 127) & 255]; },
    write(p, n) {
        check(p[0] === 13 && p.length === n && n === 64, "output report");
        check(p.slice(60).join() === "67,56,2,90", "C8 version");
        check(p.every(v => Number.isInteger(v) && v >= 0 && v <= 255), "byte");
        check(!reply.length, "unread response");
        reports.push(p);
        if (p[1] === 254 || (p[1] & 15) === 5) reply = p.slice(0, 8);
        return n;
    },
    read(ids, n, timeout) {
        check(ids[0] === 13 && n === 8 && timeout <= 25 && reply.length === n, "input report");
        if (stale) reply[4] ^= 1;
        return reply.splice(0);
    },
    getLastReadSize() { return 8; },
    clearReadBuffer() { reply = []; },
    setFrameRateTarget() {},
    log() {}
};
globalThis.LightingMode = "Keyboard / Windows";
plugin.Initialize();
plugin.Render();
check(reports.length === 0, "no traffic");
globalThis.LightingMode = "SignalRGB";
const positions = plugin.LedPositions();
for (phase = 0; phase < 17; phase++) {
    plugin.Render();
    const group = reports.slice(-6);
    check(group.every((p, i) => p[1] === (phase % 16) * 16 + i), "sequence");
    check(group.flatMap(p => p.slice(8, 54)).join() ===
        positions.flatMap(pos => device.color(...pos)).join(), "RGB payload");
}
plugin.Shutdown();
check(reports.length === 104 && reports[0][1] === 254 && reports[103][1] === 255, "session");
const capture = reports.slice(0, 13).concat([reports[103]]);
reports.length = 0;
plugin.Initialize();
stale = true;
for (let i = 0; i < 6; i++) plugin.Render();
check(reports.length === 20 && reports[19][1] === 255, "three stale replies stop streaming");
reports.length = 0;
plugin.Initialize();
plugin.Render();
check(reports.length === 1 && reports[0][1] === 254, "failed probe");
console.log(JSON.stringify({reports: capture, positions}));
