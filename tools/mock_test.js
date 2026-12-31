/* Runs BankNetwork.ptbuilder.js against a fake Packet Tracer: catches JS errors, wrong port
   names, double-cabled ports and config lines aimed at ports that do not exist.
   It does NOT emulate IOS. Usage: node tools/mock_test.js */
const fs = require("fs"), path = require("path");
const rng = (p, a, b) => Array.from({ length: b - a + 1 }, (_, i) => p + (a + i));
const PORTS = {
  "2911": rng("GigabitEthernet0/", 0, 2), "2811": rng("FastEthernet0/", 0, 1),
  "2960-24TT": [...rng("FastEthernet0/", 1, 24), ...rng("GigabitEthernet0/", 1, 2)],
  "3560-24PS": [...rng("FastEthernet0/", 1, 24), ...rng("GigabitEthernet0/", 1, 2)],
  "PC-PT": ["FastEthernet0"], "Server-PT": ["FastEthernet0"], "Laptop-PT": ["FastEthernet0"],
  "AccessPoint-PT": ["Port 0"], "NetworkController": ["GigabitEthernet0"] };
const devs = {}, used = new Set(), bad = []; let n = 0, lines = 0, links = 0;
function mk(model) {
  const d = { model, name: "auto" + n++, ports: PORTS[model].slice() };
  Object.assign(d, { setName(x) { delete devs[d.name]; d.name = x; devs[x] = d; }, skipBoot() {}, setPower() {},
    removeModule() { d.ports = []; return true; }, addModule(s, t, m) { d.ports = ["Wireless0"]; return true; },
    setDhcpFlag() {}, getProcess: () => ({ setSsid() {}, setEnable() {}, addARecordToNameServerDb: () => true }),
    getPort(p) { return d.ports.includes(p) ? { setIpSubnetMask() {}, setDefaultGateway() {}, setDnsServerIp() {} } : null; },
    enterCommand(c) { lines++; const m = /^interface ((?:Fast|Gigabit)Ethernet[\d/]+)/.exec(c);
      if (m && !d.ports.includes(m[1])) { bad.push(d.name + ": " + c); return { first: 2 }; } return { first: 0 }; } });
  return d;
}
const lw = { addDevice(t, m) { const d = mk(m); devs[d.name] = d; return d.name; },
  createLink(a, pa, b, pb, t) { for (const [x, p] of [[a, pa], [b, pb]]) { const k = x + "|" + p;
      if (!devs[x] || !devs[x].ports.includes(p) || used.has(k)) { bad.push("link " + k); return false; } used.add(k); }
    links++; return t === 8100 || t === 8101; } };
const ipc = { network: () => ({ getDevice: x => devs[x] || null }), appWindow: () => ({ getActiveWorkspace: () => ({ getLogicalWorkspace: () => lw }) }) };
/* Same treatment as the Builder editor: newlines removed, then new Function(). */
const src = fs.readFileSync(path.join(__dirname, "..", "BankNetwork.ptbuilder.js"), "utf8").replace(/\r?\n/g, "");
new Function("ipc", src)(ipc);
let again = ""; try { new Function("ipc", src)(ipc); } catch (e) { again = e.message; }
if (bad.length || !/already/.test(again)) { console.error("FAILED", bad, again); process.exit(1); }
console.log(`OK: ${Object.keys(devs).length} devices, ${links} cables, ${lines} IOS lines, second run refused`);
