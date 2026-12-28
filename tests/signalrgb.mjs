// Run the actual plugin under QuickJS or Node, without access to HID.
import * as plugin from "../signalrgb/Crush80.js";

function check(ok, what) {
    if (!ok) throw new Error(what);
}

const endpoint = {interface: 1, usage_page: 0xff60, usage: 0x61};
check(plugin.Validate(endpoint), "VIA interface");
for (const field of Object.keys(endpoint)) {
    check(!plugin.Validate({...endpoint, [field]: 0}), "unexpected " + field);
}
check(plugin.VendorId() === 0x320f && plugin.ProductId() === 0x5055, "USB IDs");
check(plugin.Type() === "hid" && plugin.DeviceType() === "keyboard", "keyboard category and HID transport");
check(plugin.ImageUrl().startsWith("https://raw.githubusercontent.com/") &&
    plugin.ImageUrl().endsWith("/v1.4.0-preview.2/signalrgb/Crush80.png"), "versioned keyboard art");
check(plugin.DeviceMessage().length === 2, "device message and tooltip");
const [control, performance] = plugin.ControllableParameters();
check(control.property === "LightingMode" && control.default === "SignalRGB", "lighting control");
check(control.values.join() === "SignalRGB,Keyboard / Windows", "control labels");
check(performance.property === "PerformanceMode" && performance.label === "Performance Mode"
    && performance.default === "Turbo" && performance.values.join() === "Normal,Turbo", "performance control");
const names = plugin.LedNames();
const positions = plugin.LedPositions();
const [width, height] = plugin.Size();
check(names.length === 92 && new Set(names).size === 92 && names[53] === "A", "key names");
check(positions.length === 92 && new Set(positions.map(String)).size === 92, "coordinates");
for (const [x, y] of positions) {
    check(x >= 0 && x < width && y >= 0 && y < height, "canvas bounds");
}

const writes = [];
const targets = [];
let answer = [];
let mode = "old";
let phase = 0;
globalThis.device = {
    setFrameRateTarget(fps) { targets.push(fps); },
    color(x, y) { return [x * 7, y * 23, (phase * 127) & 255]; },
    clearReadBuffer() { answer = []; },
    log() {},
    write(data, n) {
        check(n === 33 && data.length === n && data[0] === 0, "report ID and size");
        check(data.every(i => Number.isInteger(i) && i >= 0 && i <= 255), "byte values");
        writes.push(data.slice(1));
        if (mode === "fail") return -1;
        if (data[3] === 0xfe || (data[3] & 15) === 11) {
            answer = data.slice();
            answer[1] = 0xf4;
            if (mode === "old") answer[1] = 1;
            if (mode === "raw") answer.shift();
            if (mode === "stale") answer[3] ^= 16;
            if (mode === "timeout") answer = [];
        }
        return n;
    },
    read(ids, size, timeout) {
        check(ids[0] === 0 && size === 33 && timeout <= 25, "bounded read");
        return answer;
    },
    getLastReadSize() { return answer.length; }
};

globalThis.LightingMode = "Keyboard";
plugin.Initialize();
plugin.Render();
check(writes.length === 0, "legacy Keyboard setting: no HID traffic");
globalThis.LightingMode = "Keyboard / Windows";
plugin.Initialize();
plugin.Render();
check(writes.length === 0, "Windows mode on startup: no HID traffic");
mode = "prefixed";
globalThis.LightingMode = "SignalRGB";
plugin.Render();
check(writes.length === 13 && writes[0][2] === 0xfe, "probe and stream on entry");
globalThis.LightingMode = "Keyboard / Windows";
plugin.Render();
plugin.Render();
plugin.Shutdown();
check(writes.length === 14 && writes[13][2] === 0xff, "one release, then silent");
check(targets.join() === "60,33", "unset control defaults to Turbo while streaming");
targets.length = 0;
globalThis.PerformanceMode = "Turbo";
plugin.Initialize();
plugin.Render();
check(targets.length === 0 && writes.length === 14, "no Turbo in Keyboard mode");
globalThis.LightingMode = "SignalRGB";
writePerformanceFrames();

function writePerformanceFrames() {
    writes.length = 0;
    const modes = ["Turbo", "Turbo", "Normal", "Normal", "Extreme", "Turbo"];
    for (const [i, value] of modes.entries()) {
        globalThis.PerformanceMode = value;
        plugin.Render();
        check(writes[1 + 12 * i][2] === 16 * i, "sequence continuity");
    }
    check(targets.join() === "60,33,60", "obsolete settings fall back to Turbo");
    check(writes.length === 1 + 12 * modes.length && writes[0][2] === 0xfe, "no extra HID commands");
    globalThis.LightingMode = "Keyboard / Windows";
    plugin.Render();
    check(targets.join() === "60,33,60,33" && writes[writes.length - 1][2] === 0xff, "restore timing on release");
    targets.length = 0;
    plugin.Render();
    check(targets.length === 0, "no frame rate change in Keyboard mode");
    globalThis.LightingMode = "SignalRGB";
    plugin.Initialize();
    plugin.Shutdown();
    check(targets.join() === "60,33", "saved Turbo at startup and shutdown");
    targets.length = 0;
}

for (mode of ["old", "timeout", "stale", "fail"]) {
    writes.length = 0;
    plugin.Initialize();
    plugin.Render();
    plugin.Shutdown();
    check(writes.length === 1 && writes[0][2] === 0xfe, "probe only on " + mode);
    check(targets.length === 0, "failed probe never changes timing");
}
writes.length = 0;
mode = "raw";
plugin.Initialize();
mode = "stale";
for (let i = 0; i < 5; i++) plugin.Render();
check(writes.length === 38 && writes[37][2] === 0xff, "three missed frames stop streaming");
check(targets.join() === "60,33", "restore timing on lost acknowledgments");

writes.length = 0;
mode = "prefixed";
const setTarget = device.setFrameRateTarget;
let attempts = 0;
device.setFrameRateTarget = () => { attempts++; throw new RangeError("unsupported target"); };
plugin.Initialize();
plugin.Render();
plugin.Render();
check(attempts === 1 && writes.length === 25, "rejected target keeps streaming without retries");
device.setFrameRateTarget = setTarget;
globalThis.PerformanceMode = "Normal";
plugin.Render();
check(targets.join() === "60,33,33", "return to Normal after rejection");
plugin.Shutdown();

targets.length = 0;
writes.length = 0;
mode = "prefixed";
plugin.Initialize();
for (phase = 0; phase < 17; phase++) {
    mode = phase % 2 ? "raw" : "prefixed";
    plugin.Render();
    const parts = writes.slice(-12);
    for (let part = 0; part < 12; part++) {
        check(parts[part][2] === (phase % 16) * 16 + part, "sequence and fragment");
    }
    const frame = parts.flatMap(p => p.slice(3, 26));
    check(frame.join() === positions.flatMap(([x, y]) => device.color(x, y)).join(), "pixel order");
}
plugin.Shutdown();
plugin.Render();
check(writes.length === 206 && writes[205][2] === 0xff, "shutdown");
check(targets.length === 0, "saved Normal keeps the default host interval");
// The Python integration test replays two frames through the OEM USB loop.
console.log(JSON.stringify({reports: writes.slice(0, 25).concat([writes[205]]), positions}));
