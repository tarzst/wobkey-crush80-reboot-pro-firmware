// Wired Crush 80 Reboot Pro, NativeHeld v1.4.0-preview.1 and preview.2, C8 v1.
export function Name() { return "WOBKEY Crush 80 Reboot Pro RGB"; }
export function Publisher() { return "tarzst"; }
export function VendorId() { return 0x320f; }
export function ProductId() { return 0x5055; }
export function Type() { return "hid"; }
export function DeviceType() { return "keyboard"; }
export function ImageUrl() {
    return "https://raw.githubusercontent.com/tarzst/wobkey-crush80-reboot-pro-firmware/v1.4.0-preview.2/signalrgb/Crush80.png";
}
export function Size() { return [37, 11]; }
export function DeviceMessage() {
    return [
        "Choose Keyboard / Windows for Fn effects or Dynamic Lighting.",
        "For direct SignalRGB control, turn off Dynamic Lighting for Crush 80. Exit SignalRGB before using VIA."
    ];
}
export function ControllableParameters() {
    return [{
        property: "LightingMode", label: "Lighting Control", type: "combobox",
        description: "Keyboard / Windows stops streaming. Windows takes priority over Fn effects while Dynamic Lighting is active.",
        values: ["SignalRGB", "Keyboard / Windows"], default: "SignalRGB"
    }, {
        property: "PerformanceMode", label: "Performance Mode", type: "combobox",
        description: "Turbo requests 60 FPS. Choose Normal for a lower USB update rate.",
        values: ["Normal", "Turbo"], default: "Turbo"
    }];
}
export function Validate(endpoint) {
    return endpoint.interface === 1 && endpoint.usage_page === 0xff60 && endpoint.usage === 0x61;
}

// Rows in LED driver order, including the alternate switch footprints.
// Half-key spacing keeps the stagger and the navigation cluster separate.
const rows = [
    ["Esc F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12 F13 Print_Screen Scroll_Lock Pause_Break",
        [0, 3, 5, 7, 9, 12, 14, 16, 18, 21, 23, 25, 27, 29, 32, 34, 36]],
    ["` 1 2 3 4 5 6 7 8 9 0 - = Backspace Insert Home Page_Up",
        [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 27, 32, 34, 36]],
    ["Tab Q W E R T Y U I O P [ ] \\ Del End Page_Down",
        [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 28, 32, 34, 36]],
    ["Caps_Lock Caps_Aux A S D F G H J K L ; ' ISO_# Enter",
        [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28]],
    ["Left_Shift Z X C V B N M , . / Right_Shift Up_Arrow",
        [1, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 27, 34]],
    ["Left_Ctrl Left_Win Left_Alt Space_Left Space Space_Right Right_Alt Fn Menu Right_Ctrl Left_Arrow Down_Arrow Right_Arrow",
        [0, 3, 5, 10, 14, 18, 20, 23, 25, 28, 32, 34, 36]]
];
const names = [];
const positions = [];
for (let y = 0; y < rows.length; y++) {
    const labels = rows[y][0].split(" ");
    for (let i = 0; i < labels.length; i++) {
        names.push(labels[i] === "ISO_#" ? labels[i] : labels[i].replace(/_/g, " "));
        positions.push([rows[y][1][i], y * 2]);
    }
}
export function LedNames() { return names; }
export function LedPositions() { return positions; }

let enabled = false;
let software = false;
const normalTarget = 33; // ~30 ms default interval
let requestedTarget = normalTarget;
let sequence = 0;
let failures = 0;

function packet(command, data) {
    // Windows HID API prepends a zero report ID to the 32 bytes on the wire.
    return [0, 0xf3, 0x80, command].concat(data || Array(23).fill(0), [0, 0, 0x43, 0x38, 1, 0x5a]);
}

function send(report, reply) {
    if (device.write(report, 33) === -1) return false;
    if (!reply) return true;
    const response = device.read([0], 33, 25);
    const length = device.getLastReadSize();
    if (length !== 32 && length !== 33) return false;
    const offset = response[0] === 0 ? 1 : 0;
    if (response[offset] !== 0xf4) return false;
    for (let i = 1; i < 32; i++) {
        if (response[offset + i] !== report[i + 1]) return false;
    }
    return true;
}

function selectControl() {
    // SignalRGB exposes user controls as globals. Only negotiate on entry,
    // never on every Render after a failed probe or three missed replies.
    // Both the old "Keyboard" and the new "Keyboard / Windows" stay silent.
    const wanted = typeof LightingMode === "undefined" || LightingMode === "SignalRGB";
    if (wanted === software) return;
    software = wanted;
    if (!wanted) {
        release();
        return;
    }
    failures = 0;
    sequence = 0;
    device.clearReadBuffer();
    enabled = send(packet(0xfe), true);
    if (!enabled) device.log("Crush 80: no C8 reply. Disable Dynamic Lighting for this keyboard, close VIA and check the firmware. Switch to Keyboard / Windows and back to retry.");
}

function updatePerformance() {
    // Unset and obsolete test settings use the preview default.
    const normal = typeof PerformanceMode !== "undefined" && PerformanceMode === "Normal";
    const target = enabled && !normal ? 60 : normalTarget;
    if (target === requestedTarget) return;
    // A rejected target must not stop frames or retry on every Render.
    requestedTarget = target;
    try {
        device.setFrameRateTarget(target);
    } catch (error) {
        device.log("Crush 80: could not set " + target + " FPS: " + error);
    }
}

export function Initialize() {
    software = false;
    release();
    selectControl();
    updatePerformance();
}

function frame() {
    const rgb = [];
    for (const pos of positions) {
        const pixel = device.color(pos[0], pos[1]);
        rgb.push(pixel[0], pixel[1], pixel[2]);
    }
    const id = sequence << 4;
    sequence = (sequence + 1) & 15;
    for (let i = 0; i < 12; i++) {
        const part = rgb.slice(i * 23, (i + 1) * 23);
        if (!send(packet(id | i, part), i === 11)) return false;
    }
    return true;
}

export function Render() {
    selectControl();
    updatePerformance();
    if (!enabled) return;
    if (frame()) {
        failures = 0;
    } else if (++failures >= 3) {
        release();
        device.log("Crush 80: lost frame acknowledgments. Check Dynamic Lighting and switch to Keyboard / Windows and back.");
    } else {
        device.clearReadBuffer();
    }
}

function release() {
    if (enabled) {
        enabled = false;
        send(packet(0xff), false);
        updatePerformance();
    }
}

export function Shutdown() {
    release();
}
