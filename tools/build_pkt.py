#!/usr/bin/env python3
"""Writes the network straight to .pkt using lab-pkt (GPL-3.0, not bundled here).

Usage: LAB_PKT=/path/to/lab-pkt python3 tools/build_pkt.py
  (clone https://github.com/samu-jpg/lab-pkt with --recurse-submodules)
Files: BankNetwork.pkt                  finished network
       BankNetwork_wireless_faults.pkt  same network with the Question 4 faults
Every file is decoded again and checked after writing.
"""
import copy, os, re, subprocess, sys, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.join(os.environ["LAB_PKT"], "src"))
import generate as G
from generate import ROOT, BLOCK, N, ip, host, mask
from ptlab.vendorlib import SEED, lab_api, templates

SECRET = subprocess.check_output(["openssl", "passwd", "-1", "-salt", "mERr", "Bank@348"], text=True).strip()
OPEN = ("interface ", "router ", "ip access-list ", "ip dhcp pool ", "line ", "vlan ")
IOS = {"2911", "2811", "2960-24TT", "3560-24PS"}
PORTS = {"2911": [f"GigabitEthernet0/{i}" for i in range(3)], "2811": ["FastEthernet0/0", "FastEthernet0/1"],
         **{m: [f"FastEthernet0/{i}" for i in range(1, 25)] + ["GigabitEthernet0/1", "GigabitEthernet0/2"] for m in ("2960-24TT", "3560-24PS")},
         "PC-PT": ["FastEthernet0"], "Server-PT": ["FastEthernet0"], "Laptop-PT": ["Wireless0"],
         "AccessPoint-PT": ["Port 0", "Port 1"], "NetworkController": ["GigabitEthernet0", "GigabitEthernet1"]}
WIFI = {"LAP-HO-STAFF": "BANK-STAFF", "LAP-HO-GUEST": "BANK-GUEST", "LAP-BR1": "BANK-BR1"}

hw = lambda dev: list(dev.find("ENGINE/MODULE").iter("PORT"))   # real ports only, not DHCP client records

def put(node, tag, val):
    e = node.find(tag)
    if e is None: e = ET.SubElement(node, tag)
    e.text = val

def running(lines):
    """Typed commands -> show running-config layout; returns (config lines, {vlan: name})."""
    top, blocks, cur, vl = [], [], None, {}
    for ln in lines:
        if ln == "exit": cur = None
        elif cur is not None: cur.append(" " + ln)
        elif ln.startswith(OPEN): cur = [ln]; blocks.append(cur)
        elif ln.startswith(("crypto key", "ip ssh", "banner")): pass   # not storable: keys are made on the device
        else: top.append(ln)
    for b in blocks:
        if b[0].startswith("vlan "): vl[int(b[0][5:])] = b[1].split()[1]
    fix = {"enable secret Bank@348": f"enable secret 5 {SECRET}", "username admin privilege 15 secret Bank@348": f"username admin privilege 15 secret 5 {SECRET}"}
    top = [re.sub(r"^(spanning-tree vlan \S+) root primary$", r"\1 priority 24576", fix.get(x, x)) for x in top]
    late = [x for x in top if x.startswith(("access-list", "logging", "ip default-gateway"))]
    out = ["!"] + [x for x in top if x not in late] + ["spanning-tree mode pvst", "!"]
    for kind in ("ip dhcp pool ", "interface ", "router ", "ip access-list "):
        for b in blocks:
            if b[0].startswith(kind): out += b + ["!"]
    out += late + ["!"]
    for b in blocks:
        if b[0].startswith("line "): out += b + ["!"]
    return out + ["end"], vl

def build(path, faults=False):
    models, modules = templates()
    lab = lab_api().Lab(str(SEED), models, modules); lab.prune_seed_devices()
    ids, mac = {}, [0]
    def newmac(): mac[0] += 1; return "0060.%04X.%04X" % (0x2F00 + (mac[0] >> 16), mac[0] & 0xFFFF)
    for k, (name, (model, x, y)) in enumerate(G.dev.items()):
        conf = vl = None
        if model in IOS:
            lines = list(G.cfg[name])
            if faults and name == "BR1-SW":
                i = lines.index("interface FastEthernet0/20"); assert lines[i+2] == "switchport access vlan 40"
                lines[i+2] = "switchport access vlan 1"
            conf, vl = running(lines)
        sid = ids[name] = lab.add_device(model, name, x, y, ios_config=conf)
        el = lab._els[sid]; eng = el.find("ENGINE")
        put(eng, "SYS_NAME", name)
        if model == "Laptop-PT":
            old = eng.find("MODULE/SLOT"); new = ET.fromstring(modules["PT-LAPTOP-NM-1W"])
            for c in list(old): old.remove(c)
            for c in list(new): old.append(c)
        for p in hw(el):                       # clean identity on every port
            m = newmac(); put(p, "MACADDRESS", m); put(p, "BIA", m); put(p, "POWER", "true")
            h = m.replace(".", ""); ll = "FE80::%X:%XFF:FE%s:%X" % (int(h[:4], 16) ^ 0x200, int(h[4:6], 16), h[6:8], int(h[8:], 16))
            for t in ("IPV6_LINK_LOCAL", "IPV6_DEFAULT_LINK_LOCAL"):
                if p.find(t) is not None: p.find(t).text = ll
            if p.find("IP") is not None: put(p, "IP", ""); put(p, "SUBNET", "")
        if eng.find("BUILD_IN_ADDR") is not None: put(eng, "BUILD_IN_ADDR", newmac())
        s = eng.findtext("SERIALNUMBER")
        if s: put(eng, "SERIALNUMBER", s.strip()[:-3] + "%03d" % k)
        if vl:
            v = eng.find("VLANS"); tmpl = v.find("VLAN")
            for i, (num, nm) in enumerate(sorted(vl.items())):
                e = copy.deepcopy(tmpl); e.set("number", str(num)); e.set("name", nm); v.insert(1+i, e)
        if model in IOS:                                # physical ports that carry an address
            for i, b in enumerate(conf):
                m = re.match(r"interface (\S+)$", b)
                if m and m[1] in PORTS[model]:
                    a = next((l.split() for l in conf[i+1:conf.index("!", i)] if l.startswith(" ip address")), None)
                    p = hw(el)[PORTS[model].index(m[1])]
                    if a: put(p, "IP", a[2]); put(p, "SUBNET", a[3])
        if name in G.hosts:
            z = G.hosts[name]; gw = host(z["net"], 1); p = hw(el)[0]
            for t, v in (("IP", z["ip"]), ("SUBNET", mask(z["net"])), ("PORT_GATEWAY", gw), ("PORT_DNS", G.DNS), ("PORT_DHCP_ENABLE", "false")): put(p, t, v)
            put(eng, "GATEWAY", gw); put(eng.find("DNS_CLIENT"), "SERVER_IP", G.DNS)
        if model == "Laptop-PT":
            p = hw(el)[0]; put(p, "PORT_DHCP_ENABLE", "true"); put(eng, "GATEWAY", "")
            for t in ("IPV6_ENABLED", "IPV6_ADDRESS_AUTOCONFIG", "IPV6_PORT_DHCP_ENABLED"): put(p, t, "false")
            wc = eng.find("WIRELESS_CLIENT"); ssid = "Default" if faults else WIFI[name]
            for n in [wc.find("WIRELESS_COMMON"), *wc.iter("WIRELESS_PROFILE")]: put(n, "SSID", ssid); put(n, "ENCRYPT_TYPE", "0"); put(n, "AUTHEN_TYPE", "0")
            for e in eng.iter("PORT_DATA_MAP"):
                for c in list(e): e.remove(c)
        if name in G.aps: put(eng.find("WIRELESS_SERVER/WIRELESS_COMMON"), "SSID", G.aps[name])
        if model == "Server-PT":                        # the template carries a second, active DHCP server
            a = eng.find("DHCP_SERVERS/ASSOCIATED_PORTS")
            for extra in list(a)[1:]: a.remove(extra)
        if name == "SRV-DNS":
            db = eng.find("DNS_SERVER/NAMESERVER-DATABASE")
            for n, a in (("corebank.bank.local", G.CORE), ("atm.bank.local", G.SWITCH)):
                r = ET.SubElement(db, "RESOURCE-RECORD")
                for t, v in (("TYPE", "A-REC"), ("NAME", n), ("TTL", "86400"), ("IPADDRESS", a)): put(r, t, v)
    for a, pa, b, pb, t in G.links:
        lab.link(ids[a], pa, ids[b], pb)
        if t == "cross": lab.net.find("LINKS").findall("LINK")[-1].find("CABLE/TYPE").text = "eCrossOver"
    lab.save(path); verify(path, faults)

def verify(path, faults):
    """Independent look at the finished file."""
    from pkt_core import decode, encode_bytes
    raw = open(path, "rb").read(); c = decode(path)
    assert encode_bytes(c.xml, c.format_name) == raw, "round trip"
    root = ET.fromstring(c.xml); devs = {d.findtext("ENGINE/NAME"): d for d in root.iter("DEVICE") if d.find("ENGINE") is not None}
    assert set(devs) == set(G.dev), set(devs) ^ set(G.dev)
    uniq = lambda xs: len(xs) == len(set(xs))
    sid = {d.findtext("ENGINE/SAVE_REF_ID"): n for n, d in devs.items()}; assert len(sid) == len(devs)
    assert uniq([p.findtext("BIA") for d in devs.values() for p in hw(d)] + [d.findtext("ENGINE/BUILD_IN_ADDR") for d in devs.values() if d.findtext("ENGINE/BUILD_IN_ADDR")])
    leaves = [n.findtext("UUID_STR") for n in root.find("PHYSICALWORKSPACE").iter("NODE")]
    assert uniq(leaves) and all(d.findtext("WORKSPACE/PHYSICAL").split(",")[-1] in leaves for d in devs.values())
    got = set()
    for l in root.iter("LINK"):
        q = l.find("CABLE"); ps = [e.text for e in q.findall("PORT")]; a, b = sid[q.findtext("FROM")], sid[q.findtext("TO")]
        for n, p in ((a, ps[0]), (b, ps[1])): assert p in PORTS[G.dev[n][0]], (n, p)
        got.add((a, ps[0], b, ps[1]))
    assert got == {tuple(x[:4]) for x in G.links}
    for n, d in devs.items():
        m = G.dev[n][0]; assert len(hw(d)) == len(PORTS[m]) , (n, m, len(hw(d)))
        for a in [p.findtext("IP") for p in hw(d)] + [d.findtext("ENGINE/GATEWAY")]:
            assert not (a or "").strip() or ip.ip_address(a) in BLOCK, (n, a)
        if m in IOS:
            L = [e.text for e in d.find("ENGINE/RUNNINGCONFIG")]
            for a in re.findall(r"\b\d+\.\d+\.\d+\.\d+\b", "\n".join(x for x in L if x.startswith((" ip address", "access-list", " permit", " deny", " network", " default-router")))):
                assert a.startswith(("172.31.", "172.16.0.0", "255.", "0.")), (n, a)
            want = {int(x[5:]) for x in G.cfg[n] if x.startswith("vlan ")}
            have = {int(v.get("number")) for v in d.find("ENGINE/VLANS")}; assert want <= have
            used = {int(x.split()[-1]) for x in L if x.startswith(" switchport access vlan")}; assert used <= have
            for (dn, an), rules in G.acls.items():      # ACLs stored exactly as tested
                if dn == n: i = L.index(f"ip access-list extended {an}"); assert [x.strip() for x in L[i+1:L.index("!", i)]] == rules
    for a, b, k, w in G.TESTS: assert (G.test(a, b, k) is None) == bool(w)
    print(f"{os.path.basename(path)}: {len(devs)} devices, {len(got)} cables, {len(raw)//1024} KB, version {root.findtext('VERSION')}, verified")

if __name__ == "__main__":
    G.check()
    build(f"{ROOT}/BankNetwork.pkt"); build(f"{ROOT}/BankNetwork_wireless_faults.pkt", True)
