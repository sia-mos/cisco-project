#!/usr/bin/env python3
"""Single source of truth for the bank network.

Writes  BankNetwork.ptbuilder.js   (builds the lab inside Cisco Packet Tracer)
        configs/<device>.txt       (same configs, for pasting by hand)
and checks addressing, cabling and ACL behaviour (exits non-zero on failure).
"""
import ipaddress as ip, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = ip.ip_network
BLOCK = N("172.31.48.0/20")
mask = lambda n: str(n.netmask)
wild = lambda n: str(n.hostmask)
nw = lambda n: f"{n.network_address} {wild(n)}"
host = lambda n, i: str(n.network_address + i)

HO = {10: ("OPERATIONS", N("172.31.56.0/24")), 20: ("FINANCE", N("172.31.57.0/25")),
      30: ("IT_ADMIN", N("172.31.57.128/26")), 40: ("EXECUTIVE", N("172.31.57.192/27")),
      99: ("DEVICE_MGMT", N("172.31.57.224/27")), 50: ("STAFF_WIFI", N("172.31.62.0/25")),
      60: ("GUEST_WIFI", N("172.31.62.128/25"))}
BR = {1: ("172.31.61.0/26", "172.31.61.64/26", 110), 2: ("172.31.48.0/22", "172.31.52.0/22", 1035),
      3: ("172.31.60.0/25", "172.31.60.128/25", 128), 4: ("172.31.58.0/25", "172.31.58.128/25", 230),
      5: ("172.31.59.0/25", "172.31.59.128/25", 205)}
BRV = {}
for b, (t, l, _) in BR.items():
    BRV[b] = {10: ("TELLERS", N(t)), 20: ("LOANS", N(l)),
              30: ("ATM", N(f"172.31.61.{192+8*(b-1)}/29")),
              40: ("STAFF_WIFI", N(f"172.31.63.{32*(b-1)}/27")),
              99: ("DEVICE_MGMT", N(f"172.31.63.{160+4*(b-1)}/30"))}
DC = {100: ("DC_APP", N("172.31.61.128/28")), 110: ("DC_DATABASE", N("172.31.61.144/29")),
      130: ("DC_MGMT", N("172.31.61.152/29")), 199: ("DC_SWITCH_MGMT", N("172.31.63.184/29"))}
WAN = lambda k: N(f"172.31.63.{192+4*k}/30")   # 0-4 HO-BR, 5-9 DC-BR, 10 HO-DC, 11 DC-FW
ATMS, GUEST, IT = N("172.31.61.192/26"), HO[60][1], HO[30][1]
CORE, SWITCH = host(DC[100][1], 2), host(DC[100][1], 3)     # core banking, ATM switch
DNS, SYSLOG = host(DC[100][1], 4), host(DC[130][1], 3)
HO57, HOTOP = N("172.31.57.0/24"), N("172.31.57.128/25")

dev, links, cfg, hosts = {}, [], {}, {}
def add(name, model, x, y): assert name not in dev, name; dev[name] = (model, x, y)
def link(a, pa, b, pb, t="straight"): links.append((a, pa, b, pb, t))

def common(name):
    return ["no ip domain-lookup", f"hostname {name}", "ip domain-name bank.local", "service password-encryption",
            "enable secret Bank@348", "username admin privilege 15 secret Bank@348",
            "crypto key generate rsa general-keys modulus 1024", "ip ssh version 2",
            "banner motd #Authorized bank staff only#", "logging host " + SYSLOG,
            "access-list 10 permit " + nw(IT), "access-list 10 permit " + nw(DC[130][1]),
            "line vty 0 4", "access-class 10 in", "login local", "transport input ssh", "exit"]
def vlans(d): return [x for v, (n, _) in sorted(d.items()) for x in (f"vlan {v}", f"name {n}", "exit")]
def access(p, v, sec=False):
    r = [f"interface {p}", "switchport mode access", f"switchport access vlan {v}"]
    if sec: r += ["switchport port-security", "switchport port-security maximum 1",
                  "switchport port-security mac-address sticky", "switchport port-security violation restrict"]
    return r + ["spanning-tree portfast", "spanning-tree bpduguard enable", "exit"]
def trunk(p, vs, l3=False):
    return [f"interface {p}"] + (["switchport trunk encapsulation dot1q"] if l3 else []) + \
           ["switchport mode trunk", "switchport trunk allowed vlan " + ",".join(map(str, sorted(vs))), "exit"]
def pool(n, net):
    return [f"ip dhcp excluded-address {host(net,1)} {host(net,5)}", f"ip dhcp pool {n}", f"network {net.network_address} {mask(net)}",
            f"default-router {host(net,1)}", f"dns-server {DNS}", "exit"]
def ospf(rid, active, l3=False):
    return ["router ospf 1", f"router-id {rid}", "passive-interface default"] + [f"no passive-interface {i}" for i in active] + \
           [f"network {nw(BLOCK)} area 0", "exit"]
acls = {}      # (device, name) -> lines ; bind[(device, vlan/port, dir)] -> name
bind = {}
def acl(d, name, lines): acls[d, name] = lines; return [f"ip access-list extended {name}"] + lines + ["exit"]
def user_acl(net, denies):
    return ["permit udp any any eq 67", f"permit icmp {nw(net)} any echo-reply", f"permit tcp {nw(net)} any established"] + \
           [f"deny ip any {nw(d)}" for d in denies] + [f"permit ip {nw(net)} any"]

# ---------------------------------------------------------------- head office
add("HO-CORE", "3560-24PS", 520, 260); add("DC-EDGE", "3560-24PS", 980, 260)
add("HO-SW1", "2960-24TT", 330, 170); add("HO-SW2", "2960-24TT", 330, 330)
c = common("HO-CORE") + ["ip routing"] + vlans(HO)
h = {v: n for v, (_, n) in HO.items()}
rules = {10: user_acl(h[10], [HO57, GUEST]), 20: user_acl(h[20], [h[10], HOTOP, GUEST]),
         40: user_acl(h[40], [h[30], h[99], GUEST]), 50: user_acl(h[50], [HO57, GUEST]),
         60: ["permit udp any any eq 67", "deny ip any 172.16.0.0 0.15.255.255", "permit ip any any"]}
for v, r in rules.items(): c += acl("HO-CORE", f"VLAN{v}-IN", r)
for v in (10, 20, 30, 40, 50, 60): c += pool(HO[v][0], h[v])
c += ["spanning-tree vlan " + ",".join(map(str, sorted(HO))) + " root primary"]
for v, (n, net) in sorted(HO.items()):
    c += [f"interface Vlan{v}", f"description {n}", f"ip address {host(net,1)} {mask(net)}"]
    if v in rules: c += [f"ip access-group VLAN{v}-IN in"]; bind["HO-CORE", v, "in"] = f"VLAN{v}-IN"
    c += ["no shutdown", "exit"]
c += trunk("GigabitEthernet0/2", HO, True) + trunk("FastEthernet0/24", HO, True)
def routed(p, net, i, d, cost=None):
    return [f"interface {p}", "no switchport", f"description {d}", f"ip address {host(net,i)} {mask(net)}"] + \
           ([f"ip ospf cost {cost}"] if cost else []) + ["no shutdown", "exit"]
for b in BR: c += routed(f"FastEthernet0/{b}", WAN(b-1), 1, f"PRIMARY-WAN-BR{b}")
c += routed("GigabitEthernet0/1", WAN(10), 1, "TO-DC-EDGE")
cfg["HO-CORE"] = c + ospf("1.1.1.1", [f"FastEthernet0/{b}" for b in BR] + ["GigabitEthernet0/1"])
link("HO-CORE", "GigabitEthernet0/2", "HO-SW1", "GigabitEthernet0/1", "cross")
link("HO-CORE", "FastEthernet0/24", "HO-SW2", "GigabitEthernet0/1", "cross")
link("HO-SW1", "GigabitEthernet0/2", "HO-SW2", "GigabitEthernet0/2", "cross")

def pc(name, model, x, y, sw, port, net, i, vlan):
    add(name, model, x, y); link(name, "FastEthernet0", sw, port)
    hosts[name] = dict(ip=host(net, i), net=net, vlan=vlan, sw=sw)
hosw = {"HO-SW1": [], "HO-SW2": []}
for name, sw, p, v, i, x, y in [("HO-OPS1", "HO-SW1", 1, 10, 4, 60, 40), ("HO-OPS2", "HO-SW2", 1, 10, 5, 60, 400),
        ("HO-FIN1", "HO-SW1", 6, 20, 4, 160, 40), ("HO-IT1", "HO-SW1", 11, 30, 4, 260, 40), ("HO-EXEC1", "HO-SW2", 11, 40, 4, 160, 400)]:
    pc(name, "PC-PT", x, y, sw, f"FastEthernet0/{p}", h[v], i, v)
for k, sw in enumerate(hosw):
    s = common(sw) + vlans(HO)
    for lo, v in ((1, 10), (6, 20), (11, 30 if k == 0 else 40)):
        for p in range(lo, lo+5): s += access(f"FastEthernet0/{p}", v)
    if k: s += access("FastEthernet0/20", 50) + access("FastEthernet0/21", 60)
    s += trunk("GigabitEthernet0/1", HO) + trunk("GigabitEthernet0/2", HO)
    cfg[sw] = s + ["interface Vlan99", f"ip address {host(h[99],2+k)} {mask(h[99])}", "no shutdown", "exit", f"ip default-gateway {host(h[99],1)}"]
aps = {}
def ap(name, x, y, sw, port, ssid): add(name, "AccessPoint-PT", x, y); link(name, "Port 0", sw, port); aps[name] = ssid
ap("AP-HO-STAFF", 270, 470, "HO-SW2", "FastEthernet0/20", "BANK-STAFF")
ap("AP-HO-GUEST", 430, 470, "HO-SW2", "FastEthernet0/21", "BANK-GUEST")
wifi = []
def lap(name, x, y): add(name, "Laptop-PT", x, y); wifi.append(name)
lap("LAP-HO-STAFF", 230, 560); lap("LAP-HO-GUEST", 430, 560)

# ---------------------------------------------------------------- branches
for b, V in BRV.items():
    r, s, x = f"BR{b}-R", f"BR{b}-SW", 150 + 300*(b-1)
    n = {v: t[1] for v, t in V.items()}
    add(r, "2911", x, 700); add(s, "2960-24TT", x, 800)
    c = common(r)
    R = {10: user_acl(n[10], [n[20], ATMS, HO57, GUEST]),
         20: user_acl(n[20], [n[10], ATMS, h[10], HOTOP, GUEST]),
         30: [f"permit tcp {nw(n[30])} host {SWITCH} eq 443", f"permit icmp {nw(n[30])} {nw(IT)} echo-reply", "deny ip any any"],
         40: user_acl(n[40], [n[10], n[20], ATMS, HO57, GUEST])}
    for v, rr in R.items(): c += acl(r, f"VLAN{v}-IN", rr)
    for v in (10, 20, 40): c += pool(V[v][0], n[v])
    c += ["interface GigabitEthernet0/2", "description LAN-TRUNK", "no shutdown", "exit"]
    for v, (nm, net) in V.items():
        c += [f"interface GigabitEthernet0/2.{v}", f"encapsulation dot1Q {v}", f"description {nm}", f"ip address {host(net,1)} {mask(net)}"]
        if v in R: c += [f"ip access-group VLAN{v}-IN in"]; bind[r, v, "in"] = f"VLAN{v}-IN"
        c += ["exit"]
    for p, k, i, d, cost in (("0/0", b-1, 2, "PRIMARY-TO-HO", 0), ("0/1", b+4, 2, "BACKUP-TO-DC", 50)):
        c += [f"interface GigabitEthernet{p}", f"description {d}", f"ip address {host(WAN(k),i)} {mask(WAN(k))}"] + \
             ([f"ip ospf cost {cost}"] if cost else []) + ["no shutdown", "exit"]
    cfg[r] = c + ospf(f"10.0.0.{b}", ["GigabitEthernet0/0", "GigabitEthernet0/1"])
    link("HO-CORE", f"FastEthernet0/{b}", r, "GigabitEthernet0/0")
    link("DC-EDGE", f"FastEthernet0/{b}", r, "GigabitEthernet0/1")
    link(r, "GigabitEthernet0/2", s, "GigabitEthernet0/1")
    pc(f"BR{b}-TELLER", "PC-PT", x-110, 910, s, "FastEthernet0/1", n[10], 4, 10)
    pc(f"BR{b}-LOAN", "PC-PT", x-35, 910, s, "FastEthernet0/11", n[20], 4, 20)
    pc(f"ATM-BR{b}", "PC-PT", x+40, 910, s, "FastEthernet0/24", n[30], 2, 30)
    ap(f"AP-BR{b}", x+120, 910, s, "FastEthernet0/20", f"BANK-BR{b}")
    q = common(s) + vlans(V)
    for p in range(1, 11): q += access(f"FastEthernet0/{p}", 10)
    for p in range(11, 20): q += access(f"FastEthernet0/{p}", 20)
    q += access("FastEthernet0/20", 40) + access("FastEthernet0/24", 30, True) + trunk("GigabitEthernet0/1", V)
    cfg[s] = q + ["interface Vlan99", f"ip address {host(n[99],2)} {mask(n[99])}", "no shutdown", "exit", f"ip default-gateway {host(n[99],1)}"]
lap("LAP-BR1", 270, 1000)

# ---------------------------------------------------------------- data centre
c = common("DC-EDGE") + ["ip routing"]
for b in BR: c += routed(f"FastEthernet0/{b}", WAN(b+4), 1, f"BACKUP-WAN-BR{b}", 50)
c += routed("GigabitEthernet0/1", WAN(10), 2, "TO-HO-CORE") + routed("FastEthernet0/24", WAN(11), 1, "TO-FIREWALL")
cfg["DC-EDGE"] = c + ospf("2.2.2.2", [f"FastEthernet0/{b}" for b in BR] + ["GigabitEthernet0/1", "FastEthernet0/24"])
link("HO-CORE", "GigabitEthernet0/1", "DC-EDGE", "GigabitEthernet0/1", "cross")
add("DC-FW", "2811", 1180, 260); add("DC-SW1", "2960-24TT", 1380, 200); add("DC-SW2", "2960-24TT", 1380, 380)
link("DC-EDGE", "FastEthernet0/24", "DC-FW", "FastEthernet0/0")
link("DC-FW", "FastEthernet0/1", "DC-SW1", "FastEthernet0/24")
link("DC-SW1", "GigabitEthernet0/1", "DC-SW2", "GigabitEthernet0/1", "cross")
d = {v: t[1] for v, t in DC.items()}
c = common("DC-FW")
c += acl("DC-FW", "OUTSIDE-IN", ["permit ospf any any", f"permit tcp {nw(ATMS)} host {SWITCH} eq 443", f"deny ip {nw(ATMS)} any",
     f"permit ip {nw(IT)} any", f"deny ip {nw(GUEST)} any", f"permit udp {nw(BLOCK)} host {DNS} eq 53",
     f"permit tcp {nw(BLOCK)} host {CORE} eq 80", f"permit tcp {nw(BLOCK)} host {CORE} eq 443",
     f"permit icmp {nw(BLOCK)} {nw(d[100])} echo", f"permit udp {nw(BLOCK)} host {SYSLOG} eq 514", "deny ip any any"])
c += acl("DC-FW", "TO-DATABASE", [f"permit ip {nw(s)} any" for s in (d[100], IT, d[130])] + ["deny ip any any"])
c += acl("DC-FW", "TO-MGMT", [f"permit ip {nw(IT)} any", f"permit udp any host {SYSLOG} eq 514", "permit tcp any any established",
     "permit icmp any any echo-reply", "deny ip any any"])
bind.update({("DC-FW", "out", "in"): "OUTSIDE-IN", ("DC-FW", 110, "out"): "TO-DATABASE", ("DC-FW", 130, "out"): "TO-MGMT"})
c += [f"ip inspect name DC-STATEFUL {p}" for p in ("tcp", "udp", "icmp")]
c += ["interface FastEthernet0/0", "description OUTSIDE", f"ip address {host(WAN(11),2)} {mask(WAN(11))}", "ip access-group OUTSIDE-IN in",
      "ip inspect DC-STATEFUL out", "no shutdown", "exit", "interface FastEthernet0/1", "description INSIDE-TRUNK", "no shutdown", "exit"]
for v, (nm, net) in DC.items():
    c += [f"interface FastEthernet0/1.{v}", f"encapsulation dot1Q {v}", f"description {nm}", f"ip address {host(net,1)} {mask(net)}"]
    c += {110: ["ip access-group TO-DATABASE out"], 130: ["ip access-group TO-MGMT out"]}.get(v, []) + ["exit"]
cfg["DC-FW"] = c + ospf("3.3.3.3", ["FastEthernet0/0"])
APP = ["CORE-BANKING", "ATM-SWITCH", "DNS", "MAIL", "INTERNET-BANKING", "CARD-PAYMENT", "LOAN-APP", "HR-ERP", "FILE", "REPORTING"]
for i, a in enumerate(APP): pc("SRV-"+a, "Server-PT", 1560 + 110*(i % 5), 60 + 110*(i//5), "DC-SW1", f"FastEthernet0/{i+1}", d[100], i+2, 100)
for i, a in enumerate(["DB-PRIMARY", "DB-STANDBY", "DB-CARDS", "DB-ARCHIVE"]):
    pc("SRV-"+a, "Server-PT", 1560 + 110*i, 330, "DC-SW2", f"FastEthernet0/{i+1}", d[110], i+2, 110)
for i, a in enumerate(["AAA", "SYSLOG", "BACKUP"]):
    pc("SRV-"+a, "Server-PT", 1560 + 110*i, 460, "DC-SW2", f"FastEthernet0/{i+11}", d[130], i+2, 130)
add("SDN-CONTROLLER", "NetworkController", 1900, 460); link("SDN-CONTROLLER", "GigabitEthernet0", "DC-SW2", "FastEthernet0/14")
hosts["SDN-CONTROLLER"] = dict(ip=host(d[130], 5), net=d[130], vlan=130, sw="DC-SW2")
for k in (1, 2):
    s = common(f"DC-SW{k}") + vlans(DC)
    for p in range(1, 15): 
        if k == 1 and p <= 10: s += access(f"FastEthernet0/{p}", 100, True)
        if k == 2 and p <= 4: s += access(f"FastEthernet0/{p}", 110, True)
        if k == 2 and p >= 11: s += access(f"FastEthernet0/{p}", 130, p < 14)
    s += trunk("GigabitEthernet0/1", DC) + (trunk("FastEthernet0/24", DC) if k == 1 else [])
    cfg[f"DC-SW{k}"] = s + ["interface Vlan199", f"ip address {host(d[199],1+k)} {mask(d[199])}", "no shutdown", "exit", f"ip default-gateway {host(d[199],1)}"]

# ================================================================= checks
def check():
    nets = [n for D in (HO, DC, *BRV.values()) for _, n in D.values()] + [WAN(k) for k in range(12)]
    for i, a in enumerate(nets):
        assert a.subnet_of(BLOCK), a
        for b in nets[i+1:]: assert not a.overlaps(b), (a, b)
    need = lambda ns: sum(n.num_addresses-3 for n in ns)
    for b, (_, _, q) in BR.items(): assert need([BRV[b][10][1], BRV[b][20][1]]) >= q
    assert need([h[10], h[20], h[30], h[40]]) >= 408
    used = [p for a, pa, b, pb, _ in links for p in ((a, pa), (b, pb))]
    assert len(used) == len(set(used)), "port used twice"
    assert all(x in dev for a, _, b, _, _ in links for x in (a, b))
    assert len([x for x in dev if x.startswith("SRV-")]) == 17
    for D in (HO, *BRV.values()):          # static hosts must sit in the DHCP-excluded .1-.5
        for v in (10, 20, 40): assert all(int(ip.ip_address(z["ip"])) - int(z["net"].network_address) <= 5
                                          for z in hosts.values() if z["net"] == D[v][1])
    ips = [z["ip"] for z in hosts.values()]; assert len(ips) == len(set(ips))
    pos = [v[1:] for v in dev.values()]; assert len(pos) == len(set(pos))

def match(lines, p):
    """First-match evaluation of the ACL lines exactly as they are configured."""
    A = lambda s: int(ip.ip_address(s))
    for ln in lines:
        t = ln.split(); act, proto = t[:2]; t = t[2:]
        def addr(a):
            if t[0] == "any": t.pop(0); return True
            if t[0] == "host": t.pop(0); return t.pop(0) == a
            n, w = A(t.pop(0)), A(t.pop(0)); return (A(a) | w) == (n | w)
        ok = addr(p["s"]); ok = addr(p["d"]) and ok
        if proto != "ip" and proto != p["proto"]: continue
        if ok and t:
            if t[0] == "eq": ok = p.get("dport") == int(t[1])
            elif t[0] == "established": ok = p.get("est", False)
            else: ok = p.get("icmp") == t[0]
        if ok: return act == "permit"
    return False

def site(n):
    s = hosts[n]["sw"]
    return "HO-CORE" if s.startswith("HO") else "DC-FW" if s.startswith("DC") else s.replace("SW", "R")
def walk(a, b, p, stateful=False):
    ga, gb, va, vb = site(a), site(b), hosts[a]["vlan"], hosts[b]["vlan"]
    if (ga, va) == (gb, vb): return None
    hops = [(ga, va, "in")]
    if gb == "DC-FW" and ga != "DC-FW" and not stateful: hops.append(("DC-FW", "out", "in"))
    hops.append((gb, vb, "out"))
    for hop in hops:
        if hop in bind and not match(acls[hop[0], bind[hop]], p): return f"{bind[hop]} on {hop[0]}"
def test(a, b, kind):
    s, d_ = hosts[a]["ip"], hosts[b]["ip"]
    f = dict(s=s, d=d_, proto="icmp", icmp="echo") if kind == "ping" else dict(s=s, d=d_, proto="tcp", dport={"http": 80, "https": 443}[kind])
    r = dict(s=d_, d=s, proto="icmp", icmp="echo-reply") if kind == "ping" else dict(s=d_, d=s, proto="tcp", dport=1025, est=True)
    st = site(a) == "DC-FW" and site(b) != "DC-FW"
    return walk(a, b, f) or walk(b, a, r, st)
TESTS = [ # source, destination, traffic, should it work?
 ("ATM-BR1", "SRV-ATM-SWITCH", "https", 1), ("ATM-BR1", "SRV-CORE-BANKING", "https", 0), ("ATM-BR1", "SRV-DB-PRIMARY", "ping", 0), ("ATM-BR1", "BR1-TELLER", "ping", 0),
 ("BR1-TELLER", "SRV-CORE-BANKING", "http", 1), ("BR1-TELLER", "SRV-CORE-BANKING", "ping", 1), ("BR1-TELLER", "SRV-ATM-SWITCH", "https", 0),
 ("BR1-TELLER", "SRV-DB-PRIMARY", "ping", 0), ("BR1-TELLER", "ATM-BR1", "ping", 0), ("HO-IT1", "SRV-DB-PRIMARY", "ping", 1),
 ("HO-IT1", "SRV-AAA", "ping", 1), ("SRV-CORE-BANKING", "SRV-DB-PRIMARY", "ping", 1), ("SRV-CORE-BANKING", "SRV-AAA", "ping", 0),
 ("HO-OPS1", "HO-OPS2", "ping", 1), ("HO-OPS1", "HO-FIN1", "ping", 0), ("HO-OPS1", "HO-IT1", "ping", 0), ("HO-FIN1", "HO-EXEC1", "ping", 0),
 ("HO-IT1", "HO-OPS1", "ping", 1), ("HO-IT1", "HO-FIN1", "ping", 1), ("HO-EXEC1", "HO-FIN1", "ping", 1), ("HO-EXEC1", "HO-IT1", "ping", 0),
 ("BR1-TELLER", "BR1-LOAN", "ping", 0), ("BR1-TELLER", "BR2-TELLER", "ping", 1), ("BR3-LOAN", "HO-FIN1", "ping", 1), ("HO-IT1", "ATM-BR3", "ping", 1),
 ("SDN-CONTROLLER", "HO-IT1", "ping", 1)]

JS = r'''/* CSE348 bank network. Run once in an EMPTY Packet Tracer file (Extensions > Builder Code Editor > Run). */
/* Generated by tools/generate.py. Block comments only: the editor strips line breaks. */
(function () {
var D = @D@;
var L = @L@;
var C = @C@;
var H = @H@;
var W = @W@;
var A = @A@;
var T = {"2911":0,"2811":0,"2960-24TT":1,"3560-24PS":16,"PC-PT":8,"Server-PT":9,"Laptop-PT":18,"AccessPoint-PT":7,"NetworkController":50};
var K = {"straight":8100,"cross":8101};
var log = [];
var net = ipc.network();
var lw = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
function dev(n) { return net.getDevice(n); }
function attempt(what, f) { try { if (f() === false) { log.push(what); } } catch (e) { log.push(what + " : " + e); } }
if (dev("HO-CORE")) { throw new Error("The bank network is already in this file. Use File > New first."); }
D.forEach(function (d) { attempt("add device " + d[0], function () {
  var auto = lw.addDevice(T[d[1]], d[1], d[2], d[3]);
  if (!auto) { return false; }
  var o = dev(auto); o.setName(d[0]);
  if (T[d[1]] === 0 || T[d[1]] === 1 || T[d[1]] === 16) { o.skipBoot(); }
}); });
W.forEach(function (n) { attempt("wireless card " + n, function () {
  var o = dev(n); o.setPower(false); o.removeModule("0");
  var ok = o.addModule("0", 9, "PT-LAPTOP-NM-1W"); o.setPower(true); return ok === true;
}); });
L.forEach(function (l) { attempt("cable " + l[0] + " " + l[1] + " to " + l[2] + " " + l[3], function () {
  return lw.createLink(l[0], l[1], l[2], l[3], K[l[4]]) === true;
}); });
C.forEach(function (c) { attempt("configure " + c[0], function () {
  var o = dev(c[0]); o.skipBoot(); o.enterCommand("!", "global");
  c[1].split("\n").forEach(function (line) {
    var r = o.enterCommand(line, "");
    var s = (r && typeof r === "object") ? (r.first !== undefined ? r.first : r[0]) : r;
    if (typeof s === "number" && s !== 0) { log.push(c[0] + " rejected: " + line); }
  });
  o.enterCommand("write memory", "enable");
}); });
H.forEach(function (h) { attempt("address " + h[0], function () {
  var o = dev(h[0]); var p = o.getPort(h[5]);
  if (typeof o.setDhcpFlag === "function") { o.setDhcpFlag(false); }
  p.setIpSubnetMask(h[1], h[2]);
  if (typeof o.setDefaultGateway === "function") { o.setDefaultGateway(h[3]); } else { p.setDefaultGateway(h[3]); }
  p.setDnsServerIp(h[4]);
}); });
W.forEach(function (n) { attempt("dhcp " + n, function () { dev(n).setDhcpFlag(true); }); });
A.forEach(function (a) { attempt("SSID " + a[0], function () { dev(a[0]).getProcess("WirelessServerProcess").setSsid(a[1]); }); });
attempt("DNS records", function () {
  var s = dev("SRV-DNS").getProcess("DnsServer"); s.setEnable(true);
  s.addARecordToNameServerDb("corebank.bank.local", "@CORE@"); s.addARecordToNameServerDb("atm.bank.local", "@SWITCH@");
});
if (log.length) { throw new Error("Build finished, but " + log.length + " step(s) need attention: " + log.slice(0, 25).join(" | ")); }
})();
'''
def main():
    check()
    bad = 0
    for a, b, k, want in TESTS:
        why = test(a, b, k); ok = (why is None) == bool(want); bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {a:17} -> {b:17} {k:5} {'PASS' if why is None else 'BLOCKED by '+why}")
    if bad: sys.exit("policy check failed")
    j = lambda x: json.dumps(x, separators=(",", ":")).replace("],[", "],\n[")
    H_ = [[n, z["ip"], mask(z["net"]), host(z["net"], 1), DNS, "GigabitEthernet0" if n == "SDN-CONTROLLER" else "FastEthernet0"] for n, z in hosts.items()]
    js = JS
    for k, v in dict(D=[[n, *v] for n, v in dev.items()], L=links, C=[[n, "\n".join(x)] for n, x in cfg.items()], H=H_, W=wifi, A=list(map(list, aps.items()))).items():
        js = js.replace(f"@{k}@", j(v))
    js = js.replace("@CORE@", CORE).replace("@SWITCH@", SWITCH)
    assert "//" not in js
    open(f"{ROOT}/BankNetwork.ptbuilder.js", "w").write(js)
    os.makedirs(f"{ROOT}/configs", exist_ok=True)
    for n, x in cfg.items(): open(f"{ROOT}/configs/{n}.txt", "w").write("enable\nconfigure terminal\n" + "\n".join(x) + "\nend\nwrite memory\n")
    print(len(dev), "devices,", len(links), "cables,", len(cfg), "configs, all checks passed")
if __name__ == "__main__": main()
