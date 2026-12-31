#!/usr/bin/env python3
"""PDF 2: implementation and configuration guide, generated from the real configuration."""
import re, html
from generate import *
from report import table, svg
esc = html.escape
VL = {}                                                   # network -> plain name
nice = lambda n: {"IT_ADMIN": "IT", "STAFF_WIFI": "staff Wi-Fi", "GUEST_WIFI": "guest Wi-Fi", "DEVICE_MGMT": "device management", "ATM": "ATM"}.get(n, n.title())
for v, (n, net) in HO.items(): VL[net] = f"HO {nice(n)}"
for b, V in BRV.items():
    for v, (n, net) in V.items(): VL[net] = f"Branch {b} {nice(n)}"
for v, (n, net) in DC.items(): VL[net] = {100: "DC application zone", 110: "DC database zone", 130: "DC management zone", 199: "DC switch management"}[v]
VL.update({ATMS: "all ATM booths", BLOCK: "the whole bank", N("172.16.0.0/12"): "all 172.16-31.x.x addresses (the whole bank)",
           HO57: "HO Finance, IT, Executive and device management", HOTOP: "HO IT, Executive and device management"})
HN = {CORE: "the core banking server", SWITCH: "the ATM switch server", DNS: "the DNS server", SYSLOG: "the syslog server"}
WN = {**{WAN(b-1): f"primary WAN, HO-CORE to BR{b}-R" for b in BR}, **{WAN(b+4): f"backup WAN, DC-EDGE to BR{b}-R" for b in BR}, WAN(10): "HO-CORE to DC-EDGE", WAN(11): "DC-EDGE to DC-FW"}
VL.update(WN)
def netof(a, w): return ip.ip_network((a, str(ip.ip_address(0xffffffff ^ int(ip.ip_address(w))))))
def rule(ln):
    t = ln.split(); act, pr = t[0], t[1]; t = t[2:]
    def ad():
        a = t.pop(0)
        return "anyone" if a == "any" else HN[t.pop(0)] if a == "host" else VL[netof(a, t.pop(0))]
    s, d = ad(), ad(); x = " ".join(t)
    if ln == "deny ip any any": return "Block and count everything not permitted above. The implicit deny does the same, but writing it shows a match counter."
    if ln == "permit ip any any": return "Allow the rest. For guests this means only addresses outside the bank, such as the internet."
    what = {"established": "TCP replies (packets with ACK or RST set)", "echo-reply": "ping replies", "echo": "ping requests", "eq 67": "DHCP requests (UDP 67)", "eq 53": "DNS queries (UDP 53)", "eq 80": "HTTP (TCP 80)", "eq 443": "HTTPS (TCP 443)", "eq 514": "syslog messages (UDP 514)", "": {"ip": "all other traffic" if act == "permit" else "all traffic", "ospf": "OSPF routing messages, so the neighbor is not lost"}.get(pr)}[x]
    return f"{'Allow' if act=='permit' else 'Block'} {what} from {s} to {d}."
E_ = [(r"no ip domain-lookup", "Stops the device treating a mistyped command as a host name and waiting for DNS."),
 (r"hostname (\S+)", "Sets the device name to {0}."), (r"ip domain-name \S+", "Sets the domain name. It is needed before RSA keys can be created."),
 (r"service password-encryption", "Hides plain text passwords in the configuration with weak type 7 encoding."),
 (r"enable secret \S+", "Password for privileged mode, stored as an MD5 hash."), (r"username admin .*", "Creates the local user admin with full rights (level 15) and a hashed password."),
 (r"crypto key generate rsa .*", "Creates the 1024-bit RSA key pair that SSH needs. <b>Type this on the device; it is not stored in the .pkt.</b>"),
 (r"ip ssh version 2", "Uses only the safer SSH version 2. <b>Type it after creating the key.</b>"), (r"banner motd .*", "Shows a warning message before login. <b>Optional; not stored in the .pkt.</b>"),
 (r"logging host \S+", "Sends log messages to the syslog server SRV-SYSLOG."), (r"access-list 10 permit (\S+) (\S+)", "Standard ACL 10: matches a source in {net}."),
 (r"line vty 0 4", "Enters the five remote login lines."), (r"access-class 10 in", "Accepts remote logins only from sources permitted by ACL 10."), (r"login local", "Checks the user name and password in the local user list."),
 (r"transport input ssh", "Allows SSH and refuses Telnet, which sends passwords in clear text."), (r"ip routing", "Turns on Layer 3 routing on the multilayer switch."),
 (r"vlan (\d+)", "Creates VLAN {0}."), (r"name (\S+)", "Names the VLAN {0}."), (r"ip access-list extended (\S+)", "Starts the named extended ACL {0}. Rules are read from top to bottom and the first match wins."),
 (r"((permit|deny) .*)", None), (r"ip dhcp excluded-address (\S+) (\S+)", "Keeps {0} to {1} out of the pool for the gateway and static hosts."), (r"ip dhcp pool (\S+)", "Creates the DHCP pool {0}."),
 (r"network (\S+) (0\.\S+) area 0", "Runs OSPF in area 0 on every interface whose address is inside 172.31.48.0/20."), (r"network (\S+) (255\S+)", "Addresses this DHCP pool hands out: {0} with mask {1}."),
 (r"default-router (\S+)", "Default gateway given to DHCP clients."), (r"dns-server (\S+)", "DNS server given to DHCP clients."),
 (r"spanning-tree vlan \S+ root primary", "Makes this switch the STP root bridge for these VLANs. It is stored in the file as priority 24576."),
 (r"interface range (.+)", "Selects several ports at once: {0}."), (r"interface Vlan(\d+)", "Virtual interface (SVI) of VLAN {0}. On a Layer 3 switch it is the gateway; on a 2960 it is only for management."), (r"interface (\S+)\.(\d+)", "Creates a subinterface for VLAN {1} on the trunk port {0}."), (r"interface (\S+)", "Selects port {0}."),
 (r"description (\S+)", "A label for humans; no effect on traffic."), (r"ip address (\S+) (\S+)", "Gives the interface the address {0} with mask {1}."), (r"ip access-group (\S+) in", "Filters packets <b>entering</b> this interface with ACL {0}."), (r"ip access-group (\S+) out", "Filters packets <b>leaving</b> this interface with ACL {0}."),
 (r"no shutdown", "Turns the interface on."), (r"switchport trunk encapsulation dot1q", "Selects 802.1Q tagging. The 3560 needs this before trunk mode; the 2960 supports only 802.1Q."),
 (r"switchport mode trunk", "Makes the port a trunk that carries many VLANs with tags."), (r"switchport trunk allowed vlan (\S+)", "Carries only these VLANs on the trunk: {0}."), (r"no switchport", "Changes the switch port to a routed Layer 3 port that can have an IP address."),
 (r"ip ospf cost (\d+)", "Sets the OSPF cost to {0}, so this link is used only as backup."), (r"router ospf 1", "Starts OSPF process 1. The number matters only on this device."), (r"router-id (\S+)", "Sets the unique OSPF name of this router to {0}."),
 (r"passive-interface default", "Stops OSPF hello packets on all interfaces, so user networks cannot form neighbors."), (r"no passive-interface (\S+)", "Allows OSPF neighbors on {0}, a router link."),
 (r"switchport mode access", "Makes the port an access port for one VLAN."), (r"switchport access vlan (\d+)", "Puts the port in VLAN {0}."), (r"switchport port-security maximum 1", "Allows only one MAC address on the port."),
 (r"switchport port-security mac-address sticky", "Learns the first MAC address and keeps it as the allowed one."), (r"switchport port-security violation restrict", "Drops and counts frames from other MAC addresses but keeps the port up."), (r"switchport port-security", "Turns port security on."),
 (r"spanning-tree portfast", "Lets an end device port forward at once instead of waiting about 30 seconds."), (r"spanning-tree bpduguard enable", "Disables the port if a switch is connected to it, which prevents loops."),
 (r"ip default-gateway (\S+)", "Gateway for the switch's own management traffic."), (r"ip inspect name DC-STATEFUL (\S+)", "Adds {0} to the stateful inspection rule DC-STATEFUL."), (r"ip inspect DC-STATEFUL out", "Remembers sessions leaving through this port and lets their replies back in past the inbound ACL."),
 (r"encapsulation dot1Q (\d+)", "Links the subinterface to VLAN tag {0}."), (r"exit", "Leaves the current configuration mode.")]
def explain(ln):
    for p, t in E_:
        m = re.fullmatch(p, ln)
        if m: return rule(ln) if t is None else t.format(*m.groups(), net=VL[netof(*m.groups())] if "access-list 10" in ln else "")
    raise SystemExit("no explanation for: " + ln)
def blocks(lines):
    out, cur = [], None
    for ln in lines:
        if ln == "exit" and cur: cur = None; continue
        if ln.startswith(("interface ", "router ", "ip access-list ", "ip dhcp pool ", "line ", "vlan ")): cur = [ln]; out.append(cur)
        elif cur: cur.append(ln)
        else: out.append([ln])
    m = []                                                # merge equal neighbouring ports into a range
    for b in out:
        f = re.fullmatch(r"interface (FastEthernet0/)(\d+)", b[0])
        if f and m and m[-1][1] and m[-1][0][1:] == b[1:] and m[-1][1][1]+1 == int(f[2]): m[-1][1][1] += 1
        else: m.append([b, [int(f[2])]*2 if f else None])
    return [([f"interface range FastEthernet0/{r[0]} - {r[1]}"] if r and r[1] > r[0] else [b[0]]) + b[1:] for b, r in m]
def typed(lines, sep=False):
    o = []
    for b in blocks(lines): o += [b[0]] + [" " + x for x in b[1:]] + ([" exit"] if len(b) > 1 else [])
    return o
def ann(lines):
    rows = []
    for b in blocks(lines):
        for i, x in enumerate(b): rows.append([f"<code>{'&#160;'*2*(i>0)}{esc(x)}</code>", explain(x)])
    return table(["Command", "What it does"], rows, "a")
common_n = len(common("X"))
def body(n): return cfg[n][common_n:]
def pick(n, pre):   # blocks of a device whose first line starts with one of pre
    return [x for b in blocks(body(n)) if b[0].startswith(pre) for x in b + (["exit"] if len(b) > 1 else [])]
def acl_table(d, name): return "<h4>" + name + " on " + d + "</h4>" + table(["#", "Rule", "Meaning"], [[i+1, f"<code>{esc(r)}</code>", rule(r)] for i, r in enumerate(acls[d, name])], "acl")
def subnets():
    r = []
    def row(place, v, net, need=""):
        h = list((net.network_address+1, net.broadcast_address-1))
        r.append([place, v, f"{net}", mask(net), wild(net), host(net, 1), f"{h[0]} - {h[1]}", str(net.broadcast_address), net.num_addresses-2])
    for v, (n, net) in sorted(HO.items()): row("HO " + n, v, net)
    for b, V in BRV.items():
        for v, (n, net) in V.items(): row(f"BR{b} {n}", v, net)
    for v, (n, net) in DC.items(): row(n, v, net)
    return table(["Subnet", "VLAN", "Network", "Mask", "Wildcard", "Gateway", "Usable range", "Broadcast", "Usable"], r, "s")
def guide():
    for c in cfg.values(): [explain(x) for x in c]         # every configured line must be documented
    dn = {"3560-24PS": "Layer 3 switch", "2960-24TT": "Access switch", "2911": "Branch router", "2811": "Firewall router", "PC-PT": "PC / ATM", "Laptop-PT": "Laptop", "AccessPoint-PT": "Access point", "Server-PT": "Server", "NetworkController": "SDN controller"}
    from collections import Counter
    inv = Counter(v[0] for v in dev.values())
    ports = []
    for n in cfg:
        if dev[n][0] != "2960-24TT": continue
        for b in blocks(body(n)):
            if b[0].startswith("interface") and "Vlan" not in b[0]:
                a = next((x.split()[-1] for x in b if "access vlan" in x), None); ports.append([n, b[0].split(" ", 1)[1].replace("range ", ""), "Access" if a else "Trunk", a or next(x.split()[-1] for x in b if "allowed" in x), "Yes" if "switchport port-security" in b else "-"])
    mg = [[n, dev[n][0], next((l.split()[2] for i, l in enumerate(cfg[n]) if l.startswith("ip address") and cfg[n][i-1] in ("interface Vlan99", "interface Vlan199", "description DEVICE_MGMT")), {"DC-EDGE": host(WAN(11), 1), "DC-FW": host(DC[199][1], 1)}.get(n))] for n in cfg]
    alltests = table(["From", "To", "Test", "Expected result"], [[f"{a}<br>{hosts[a]['ip']}", f"{b}<br>{hosts[b]['ip']}", k.upper(), "Success" if test(a, b, k) is None else "Blocked by " + test(a, b, k)] for a, b, k, _ in TESTS])
    H = lambda t: f"<h1>{t}</h1>"
    S = []
    S.append(f"""<section class=cover><h1>Implementation and Configuration Guide</h1><p style="font-size:14pt">CSE348 Advanced Networking<br>Commercial Bank Network in Cisco Packet Tracer</p><table><tr><th>Project file</th><td>BankNetwork.pkt</td></tr><tr><th>Packet Tracer version</th><td>9.0.1 or newer</td></tr><tr><th>Address block</th><td>172.31.48.0/20</td></tr><tr><th>Size</th><td>{len(dev)} devices, {len(links)} cables, {len(cfg)} configured network devices</td></tr></table></section>""")
    toc = ["Overview", "Topology and devices", "IP addressing and subnetting", "VLANs and switch ports", "Base configuration (all devices)", "Inter-VLAN routing and DHCP", "OSPF routing and redundancy", "Access control lists", "Data center firewall", "Switch security and Spanning Tree", "Wireless", "Servers and SDN controller", "Verification", "Limitations and manual steps", "Appendix A: cabling and host addresses", "Appendix B: complete configurations"]
    S.append(f"""<section>{H("Contents")}<ol class=toc>{"".join(f"<li>{t}</li>" for t in toc)}</ol>{H("1. Overview")}
<p>The network joins a head office, five branches with ATM booths and Wi-Fi, and a data center. The design uses VLANs to separate departments, ACLs to control access, OSPF for routing, two WAN links per branch for reliability, and a stateful firewall in front of the servers.</p>
<p><b>How a packet travels.</b> A teller in Branch 1 opens the core banking page. The PC sends the packet to its gateway on BR1-R, where the ACL VLAN10-IN checks it. OSPF sends it over the primary WAN to HO-CORE, then to DC-EDGE. DC-FW checks it with OUTSIDE-IN and passes it to DC-SW1 and the server.</p>
<h2>How to read this guide</h2><ul><li>Commands are shown as you would type them in global configuration mode. Start with <code>enable</code> and <code>configure terminal</code>, and finish with <code>end</code> and <code>write memory</code>.</li>
<li>Neighboring ports with the same settings are shown as one <code>interface range</code>. The .pkt stores them port by port, with the same effect.</li><li>Interface commands are explained once for each kind of device. Appendix B holds the complete configuration of all {len(cfg)} devices.</li></ul>
<h2>Status</h2><p>The configuration was checked by software: no overlapping subnets, no port used twice, and {len(TESTS)} policy tests calculated from the ACLs. Those results are <b>expected</b> results. Confirm them in Packet Tracer (chapter 13).</p>
<h2>Login details</h2>{table(["Item","Value"],[["User name","admin"],["Password and enable secret","Bank@348"],["Remote access","SSH from the IT VLAN or the DC management zone only, after the RSA key is created"]])}</section>""")
    S.append(f"""<section>{H("2. Topology and devices")}{svg()}{table(["Model","Role","Qty"],[[m,dn[m],q] for m,q in inv.items()],"s")}
<h2>Network devices and management addresses</h2>{table(["Device","Model","Management address"],mg,"s")}</section>""")
    S.append(f"""<section>{H("3. IP addressing and subnetting")}<p>The given block 172.31.48.0/20 has 2<sup>12</sup> = 4096 addresses, from 172.31.48.0 to 172.31.63.255. The sites need very different sizes, so VLSM is used: sort by size, give the largest site the first block, then continue.</p>
<h2>Method</h2><ol><li>Count the computers and find the smallest number of host bits h with 2<sup>h</sup> - 2 at least that large.</li><li>The prefix is 32 - h. The block size in the interesting octet is 256 minus the mask value.</li><li>Divide the site block into department subnets.</li></ol>
{table(["Site","Computers","Host bits","Block","Usable in block","Why the next smaller block fails"],[["Branch 2",1035,11,"172.31.48.0/21",2046,"/22 has 1022"],["Head office",408,9,"172.31.56.0/23",510,"/24 has 254"],["Branch 4",230,8,"172.31.58.0/24",254,"/25 has 126"],["Branch 5",205,8,"172.31.59.0/24",254,"/25 has 126"],["Branch 3",128,8,"172.31.60.0/24",254,"/25 has 126, two short"],["Branch 1",110,7,"172.31.61.0/25",126,"/26 has 62"],["Data center",17,5,"172.31.61.128/27",30,"/28 has 14"]])}
<p>Splitting a site block costs addresses, because each subnet needs its own network, broadcast and gateway address. The department subnets were checked after the split: for example, Branch 1 has 2 x 61 = 122 host addresses for 110 computers.</p>
<h2>All LAN subnets</h2>{subnets()}<h2>WAN links (all /30, mask 255.255.255.252)</h2>{table(["Link","Network","First end","Second end"],[[t,str(n),host(n,1),host(n,2)] for n,t in WN.items()])}
<p>The first end is the device named first. Free for growth: 172.31.61.232 - .255, 172.31.63.180 - .183 and 172.31.63.240 - .255.</p></section>""")
    S.append(f"""<section>{H("4. VLANs and switch ports")}<p>A VLAN is a separate broadcast domain. Devices in different VLANs can communicate only through a router or Layer 3 switch, and that is where the ACLs are placed.</p>
{table(["Site","VLAN","Name","Subnet"],[["Head office",v,n,str(x)] for v,(n,x) in sorted(HO.items())]+[["Every branch",v,n,"see chapter 3"] for v,(n,x) in BRV[1].items()]+[["Data center",v,n,str(x)] for v,(n,x) in DC.items()])}
<p>VLAN numbers repeat between branches without a conflict, because a router separates the sites and VLAN tags never cross the WAN.</p>
<h2>Port assignment</h2>{table(["Switch","Ports","Mode","VLAN(s)","Port security"],ports)}
<p>Ports not listed keep the default setting (VLAN 1, which has no gateway).</p><h2>Creating the VLANs (HO-SW1)</h2>{ann(pick("HO-SW1",("vlan ",)))}
<h2>Access and trunk ports (BR1-SW)</h2>{ann(pick("BR1-SW",("interface","ip default")))}</section>""")
    S.append(f"""<section>{H("5. Base configuration (all devices)")}<p>Every router and switch starts with these commands. Only the host name changes.</p>{ann(common("HO-CORE"))}</section>""")
    S.append(f"""<section>{H("6. Inter-VLAN routing and DHCP")}<h2>Head office: SVIs on HO-CORE</h2><p>HO-CORE is a Layer 3 switch. Each VLAN has a virtual interface that is the default gateway, so routing between VLANs happens inside the switch.</p>
{ann([x for x in body("HO-CORE") if x=="ip routing"]+pick("HO-CORE",("interface Vlan10","interface Vlan30","interface GigabitEthernet0/2")))}
{table(["Interface","Address","Inbound ACL"],[[f"Vlan{v} ({n})",f"{host(x,1)} {mask(x)}",bind.get(("HO-CORE",v,"in"),"none")] for v,(n,x) in sorted(HO.items())])}
<h2>Branches: router-on-a-stick</h2><p>One physical port, G0/2, carries all branch VLANs. Each VLAN has a subinterface with its own tag and gateway address.</p>{ann(pick("BR1-R",("interface GigabitEthernet0/2",)))}
<p>BR2-R to BR5-R use the same commands with the addresses from chapter 3.</p>
<h2>DHCP</h2><p>HO-CORE and each branch router give addresses to their local user and Wi-Fi VLANs. The visible test PCs, ATMs and servers use static addresses, so the tests are repeatable; the laptops use DHCP.</p>{ann([x for b in blocks(body("BR1-R")) if b[0]=="ip dhcp pool STAFF_WIFI" or b[0].startswith("ip dhcp excluded-address 172.31.63") for x in b])}
<p>The client finds the server with four messages: Discover, Offer, Request and Acknowledge (DORA). Check with <code>show ip dhcp binding</code>.</p></section>""")
    S.append(f"""<section>{H("7. OSPF routing and redundancy")}<p>All routers and Layer 3 switches run OSPF in area 0. They share link information, and each one calculates the lowest-cost path with the SPF (Dijkstra) algorithm.</p>
{table(["Device","Router ID","Active OSPF ports"],[[n,next(x.split()[1] for x in c if x.startswith("router-id")),", ".join(x.split()[-1] for x in c if x.startswith("no passive"))] for n,c in cfg.items() if "router ospf 1" in c])}
<h2>WAN and OSPF commands (BR1-R)</h2>{ann(pick("BR1-R",("interface GigabitEthernet0/0","interface GigabitEthernet0/1","router")))}<h2>Routed WAN port on the head office switch</h2>{ann([x for b in blocks(body("HO-CORE")) if b[0]=="interface FastEthernet0/1" for x in b])}
<h2>Primary and backup path</h2><p>With the default reference bandwidth of 100 Mbps, FastEthernet and GigabitEthernet links both have cost 1. From BR1-R to DC-EDGE:</p><ul><li><b>Primary:</b> BR1-R to HO-CORE (1) to DC-EDGE (1) = cost 2.</li><li><b>Backup:</b> BR1-R directly to DC-EDGE = cost 50.</li></ul><p>OSPF therefore uses the primary path. If it fails, the neighbor is removed and the backup path enters the routing table. The same cost is set on the DC-EDGE side, so replies use the same path.</p></section>""")
    S.append(f"""<section>{H("8. Access control lists")}<ul><li>An ACL is read from top to bottom. The first matching rule decides, so order matters.</li><li>An invisible <code>deny ip any any</code> ends every ACL.</li><li>A wildcard mask is the inverse of the subnet mask: 0 means the bit must match, 1 means ignore it.</li>
<li>User ACLs are placed inbound on the gateway, so unwanted traffic is dropped before it is routed.</li><li>The <code>echo-reply</code> and <code>established</code> rules let a department answer a session that another department started. They do not let it start one.</li></ul>
<h2>Head office</h2>{"".join(acl_table("HO-CORE",f"VLAN{v}-IN") for v in (10,20,40,50,60))}<p>VLAN 30 (IT) and VLAN 99 have no ACL, because IT must be able to manage every zone.</p>
<h2>Branch 1</h2>{"".join(acl_table("BR1-R",f"VLAN{v}-IN") for v in (10,20,30,40))}<p>Branches 2 to 5 have the same four ACLs. Only their own subnet addresses differ; see Appendix B.</p>
<h2>Data center</h2>{"".join(acl_table("DC-FW",x) for x in ("OUTSIDE-IN","TO-DATABASE","TO-MGMT"))}
<h2>Where each ACL is applied</h2>{table(["Device","Interface","ACL","Direction"],[["HO-CORE",f"Vlan{v}",a,x] if d_=="HO-CORE" else [d_,f"G0/2.{v}",a,x] if d_!="DC-FW" else [d_,"Fa0/0" if v=="out" else f"Fa0/1.{v}",a,x] for (d_,v,x),a in bind.items()])}
<h2>Remote login ACL</h2><p>Standard ACL 10 with <code>access-class 10 in</code> on the VTY lines allows SSH only from HO IT (172.31.57.128/26) and the DC management zone (172.31.61.152/29).</p></section>""")
    S.append(f"""<section>{H("9. Data center firewall")}<p>DC-FW is a Cisco 2811 used as a firewall. Fa0/0 is the outside port toward DC-EDGE. Fa0/1 is the inside trunk, with one gateway per server zone. It is the only path to the servers.</p>
<h2>Zones</h2>{table(["Zone","VLAN","Gateway","Protection"],[["Application",100,host(DC[100][1],1),"OUTSIDE-IN decides which services are open"],["Database",110,host(DC[110][1],1),"OUTSIDE-IN, then TO-DATABASE"],["Management",130,host(DC[130][1],1),"OUTSIDE-IN, then TO-MGMT"],["Switch management",199,host(DC[199][1],1),"OUTSIDE-IN permits only IT to reach it from outside"]])}
<h2>Firewall commands</h2>{ann(pick("DC-FW",("ip inspect","interface")))}
<h2>Why both an ACL and inspection</h2><p>An ACL checks each packet alone (stateless). OUTSIDE-IN blocks everything not listed, including the replies to sessions that a server starts. <code>ip inspect</code> remembers those sessions and opens a temporary return path only for them (stateful). This is called CBAC.</p></section>""")
    S.append(f"""<section>{H("10. Switch security and Spanning Tree")}<h2>Spanning Tree</h2><p>HO-CORE, HO-SW1 and HO-SW2 form a triangle. Without STP, broadcast frames would circulate forever. STP blocks one port and reopens it if another link fails. HO-CORE is forced to be the root bridge:</p>{ann(pick("HO-CORE",("spanning-tree",)))}
<h2>Port protection (server port on DC-SW1)</h2>{ann([x for b in blocks(body("DC-SW1")) if b[0].startswith("interface range") for x in b])}<p>Port security is used on ATM ports and data center server ports. It is not used on user ports, where devices change often. PortFast and BPDU guard are on every access port.</p></section>""")
    S.append(f"""<section>{H("11. Wireless")}{table(["Access point","SSID","Switch port","VLAN","Laptop"],[[a,s,next(f"{d_} {q}" for x,p,d_,q,_ in links if x==a),50 if s=="BANK-STAFF" else 60 if s=="BANK-GUEST" else 40,{"BANK-STAFF":"LAP-HO-STAFF","BANK-GUEST":"LAP-HO-GUEST","BANK-BR1":"LAP-BR1"}.get(s,"-")] for a,s in aps.items()])}
<p>The AP connects to a normal access port, so the switch port decides the VLAN. DHCP and the VLAN's ACL then apply to wireless users just as they do to wired users.</p>
<h2>Turn on WPA2 (needed in the final file)</h2><p>The delivered file uses open Wi-Fi. For each AP and laptop:</p><ol><li>AP: <b>Config &gt; Port 1</b>. Check the SSID, select <b>WPA2-PSK</b>, enter a pass phrase of 8 to 63 characters, and select <b>AES</b>.</li><li>Laptop: <b>Config &gt; Wireless0</b>. Enter the same SSID, WPA2-PSK, pass phrase and AES. Select DHCP.</li><li>Check with <code>ipconfig</code> on the laptop.</li></ol>
<h2>Faults in BankNetwork_wireless_faults.pkt</h2>{table(["Fault","How to find it","Fix"],[["Laptops use SSID Default","No association with the AP","Enter the correct SSID on each laptop"],["BR1-SW Fa0/20 is in VLAN 1","Laptop is associated but has 169.254.x.x; show vlan brief","interface FastEthernet0/20, then switchport access vlan 40"],["Security mismatch (create it yourself)","Laptop drops after WPA2 is set on the AP only","Use the same type and pass phrase on both"]])}
<p>The guest laptop cannot ping any bank address, including its gateway. This is the guest policy and not a fault. Check the guest connection with <code>ipconfig</code>.</p></section>""")
    S.append(f"""<section>{H("12. Servers and SDN controller")}{table(["Server","Address","Zone","Switch port"],[[n,z["ip"],{100:"Application",110:"Database",130:"Management"}[z["vlan"]],next(f"{d_} {q}" for x,p,d_,q,_ in links if x==n)] for n,z in hosts.items() if n.startswith("SRV") or n.startswith("SDN")])}
<ul><li><b>DNS:</b> SRV-DNS has two A records: corebank.bank.local = {CORE} and atm.bank.local = {SWITCH}. ATMs use the IP address, because their ACL does not permit DNS.</li><li><b>HTTP and HTTPS</b> are on by default on every server. The ACLs decide who can open them.</li><li>The other server names show the planned role. Their special services (mail, AAA, backup and database software) are not configured.</li></ul>
<h2>SDN controller, manual setup</h2><ol><li>Create the SSH key on every device (chapter 5).</li><li>On HO-IT1 open <code>http://172.31.61.157</code> and create the first user.</li><li>Add a CLI credential: user admin, password and enable password Bank@348.</li><li>Start a discovery with the management addresses in chapter 2.</li></ol></section>""")
    S.append(f"""<section>{H("13. Verification")}<h2>Show commands</h2>{table(["Command","Device","What to look for"],[["show vlan brief","Switches","Each port is in the right VLAN"],["show interfaces trunk","Switches","Trunk ports and allowed VLANs"],["show ip interface brief","Routers, 3560","Interfaces are up/up with the right address"],["show ip ospf neighbor","Routers, 3560","State FULL with each neighbor; HO-CORE has 6, DC-EDGE has 7, each branch router has 2, DC-FW has 1"],["show ip route","Routers, 3560","Routes marked O were learned by OSPF"],["show access-lists","Routers, 3560","Match counters increase after a test"],["show ip dhcp binding","Routers, HO-CORE","Addresses given to laptops"],["show spanning-tree","Head office switches","HO-CORE is root; one port is blocking"],["show port-security interface Fa0/24","BRn-SW","One secure MAC address, violation count"],["show ip inspect sessions","DC-FW","Sessions opened by servers"],["show ip ssh","All","SSH enabled, after the key is created"]])}
<h2>Policy tests</h2><p>Ping from the Command Prompt. Open HTTP and HTTPS in the Web Browser with the destination address.</p>{alltests}
<h2>Redundancy test</h2><ol><li>On BR1-TELLER run <code>tracert {CORE}</code> and note the path through HO-CORE.</li><li>On BR1-R: <code>interface GigabitEthernet0/0</code>, <code>shutdown</code>.</li><li>Wait up to one minute and ping again. The path now goes directly to DC-EDGE.</li><li>Run <code>no shutdown</code> to restore the primary link.</li></ol></section>""")
    S.append(f"""<section>{H("14. Limitations and manual steps")}<h2>Finish by hand</h2><ul><li>Turn on WPA2 on every AP and laptop.</li><li>Create the RSA key and enable SSH version 2 on each device. Until then remote login does not work.</li><li>Set up the SDN controller.</li></ul>
<h2>Known limits of the design</h2><ul><li>HO-CORE, DC-EDGE and DC-FW are single devices. A failure of DC-FW cuts off all servers.</li><li>The <code>established</code> rule is stateless: it checks only TCP flags, so it is weaker than real stateful inspection.</li><li>Tellers in one branch can reach loan PCs in <b>another</b> branch. Only the loan VLAN of their own branch is blocked. Add deny rules if this must be closed.</li><li>OSPF has no authentication, and WAN links are not encrypted. A real bank would add OSPF authentication and IPsec VPN.</li><li>The internet connection is not modeled, so guests have no real destination to open.</li><li>The host PCs are samples. The subnets, not the drawn devices, are sized for the full number of computers.</li></ul></section>""")
    S.append(f"""<section>{H("Appendix A: cabling and host addresses")}<h2>All {len(links)} cables</h2>{table(["Device A","Port","Device B","Port","Cable"],[[a,p,b,q,"Crossover" if t=="cross" else "Straight-through"] for a,p,b,q,t in links],"s")}<h2>Host addresses</h2>{table(["Host","Address","Mask","Gateway","VLAN"],[[n,z["ip"],mask(z["net"]),host(z["net"],1),z["vlan"]] for n,z in hosts.items()],"s")}<p>All hosts use DNS server {DNS}. The three laptops use DHCP.</p></section>""")
    S.append(f"""<section>{H("Appendix B: complete configurations")}<p>The base commands of chapter 5 are included in every listing. The three lines <code>crypto key</code>, <code>ip ssh version 2</code> and <code>banner</code> are not stored in the .pkt and must be typed.</p>{"".join(f"<h2>{n} ({dev[n][0]})</h2><pre class=cols>{esc(chr(10).join(['enable','configure terminal']+typed(c)+['end','write memory']))}</pre>" for n,c in cfg.items())}</section>""")
    return "".join(S)
CSS2 = """.a td:first-child{width:43%} .acl td:first-child{width:4%} .acl td:nth-child(2){width:48%} .s{font-size:7.6pt} .toc{columns:2} h4{margin:8px 0 2px;font-size:10.4pt} .cols{columns:2;column-gap:14px;font-size:7.2pt} h2,h4{break-after:avoid}"""
