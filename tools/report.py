#!/usr/bin/env python3
"""PDF 1: assignment report. Also holds the helpers shared by the other two PDFs."""
from generate import *
def table(head, rows, cls=""):
    return f"<table class='{cls}'><tr>" + "".join(f"<th>{x}</th>" for x in head) + "</tr>" + \
        "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in rows) + "</table>"
def svg():
    o = ["<svg viewBox='0 0 1000 560' style='width:100%'>"]
    col = dict(core="#1f5f8b", r="#2f7d4f", sw="#5b6b7b", fw="#b3392f", ap="#7a4fa3", pc="#f3f5f7")
    def ln(a, b, c, d, dash="", s="#333"): o.append(f"<line x1='{a}' y1='{b}' x2='{c}' y2='{d}' stroke='{s}' stroke-width='1.4' {'stroke-dasharray=\"5 4\"' if dash else ''}/>")
    boxes = []
    def bx(x, y, w, h_, t, k):
        t = t.split("|"); f = "#111" if k == "pc" else "#fff"
        boxes.append(f"<rect x='{x-w/2}' y='{y-h_/2}' width='{w}' height='{h_}' rx='4' fill='{col[k]}' stroke='#333' stroke-width='.7'/>" +
          "".join(f"<text x='{x}' y='{y+4+(i-(len(t)-1)/2)*12}' text-anchor='middle' font-size='10.5' fill='{f}'>{s}</text>" for i, s in enumerate(t)))
    for x, y, w, h_, t in ((8, 8, 385, 262, "HEAD OFFICE (408 PCs)"), (585, 8, 407, 262, "DATA CENTER (17 servers)"), (8, 335, 984, 217, "REGIONAL BRANCHES, each with an ATM booth and Wi-Fi")):
        o.append(f"<rect x='{x}' y='{y}' width='{w}' height='{h_}' fill='none' stroke='#999' stroke-dasharray='3 3'/><text x='{x+8}' y='{y+(15 if y < 100 else 209)}' font-size='11' font-weight='bold'>{t}</text>")
    ln(340, 130, 545, 130); ln(340, 130, 190, 80); ln(340, 130, 190, 190); ln(190, 80, 190, 190)
    for y, a in ((50, 80), (80, 80), (110, 80), (165, 190), (195, 190)): ln(70, y, 190, a)
    ln(190, 190, 130, 240); ln(190, 190, 265, 240)
    ln(545, 130, 665, 130); ln(665, 130, 770, 130); ln(770, 130, 770, 220)
    ln(770, 130, 915, 80); ln(770, 220, 915, 175); ln(770, 220, 915, 212); ln(770, 220, 915, 248)
    for i in range(5):
        x = 105 + 197*i
        ln(340, 130, x, 375); ln(545, 130, x, 375, 1, "#b3392f"); ln(x, 375, x, 430)
        for k in range(4): ln(x, 430, x-69+46*k, 500)
        bx(x, 375, 88, 26, f"BR{i+1}-R (2911)", "r"); bx(x, 430, 88, 26, f"BR{i+1}-SW", "sw")
        for k, t in enumerate(("Teller|V10", "Loan|V20", "ATM|V30", "AP|V40")): bx(x-69+46*k, 500, 42, 30, t, "ap" if k == 3 else "pc")
    bx(340, 130, 92, 34, "HO-CORE|3560 L3", "core"); bx(545, 130, 74, 34, "DC-EDGE|3560 L3", "core")
    bx(190, 80, 70, 24, "HO-SW1", "sw"); bx(190, 190, 70, 24, "HO-SW2", "sw")
    for y, t in ((50, "Operations V10"), (80, "Finance V20"), (110, "IT V30"), (165, "Operations V10"), (195, "Executive V40")): bx(70, y, 92, 22, t, "pc")
    bx(130, 240, 100, 22, "AP staff V50", "ap"); bx(265, 240, 100, 22, "AP guest V60", "ap")
    bx(665, 130, 80, 34, "DC-FW|2811 firewall", "fw"); bx(770, 130, 66, 24, "DC-SW1", "sw"); bx(770, 220, 66, 24, "DC-SW2", "sw")
    bx(915, 80, 130, 34, "Application zone|V100, 10 servers", "pc"); bx(915, 175, 130, 30, "Database V110|4 servers", "pc")
    bx(915, 212, 130, 30, "Management V130|3 servers", "pc"); bx(915, 248, 130, 24, "SDN controller V130", "ap")
    o += boxes + ["<text x='690' y='544' font-size='11'>Solid = primary WAN&#160;&#160;&#160; Red dashed = backup WAN</text></svg>"]
    return "".join(o)

F = lambda n: f"{n}"
sites = [["Branch 2", 1035, "172.31.48.0/21", "Tellers 48.0/22, Loans 52.0/22"], ["Head office", 408, "172.31.56.0/23", "Operations 56.0/24, Finance 57.0/25, IT 57.128/26, Executive 57.192/27, Mgmt 57.224/27"],
  ["Branch 4", 230, "172.31.58.0/24", "58.0/25, 58.128/25"], ["Branch 5", 205, "172.31.59.0/24", "59.0/25, 59.128/25"], ["Branch 3", 128, "172.31.60.0/24", "60.0/25, 60.128/25"],
  ["Branch 1", 110, "172.31.61.0/25", "61.0/26, 61.64/26"], ["Data center", 17, "172.31.61.128/27", "App 61.128/28, DB 61.144/29, Mgmt 61.152/29"],
  ["ATM booths", 5, "172.31.61.192/26", "one /29 per branch: .192 .200 .208 .216 .224"], ["Head office Wi-Fi", "-", "172.31.62.0/24", "Staff 62.0/25, Guest 62.128/25"],
  ["Branch Wi-Fi", "-", "172.31.63.0/24 (part)", "one /27 per branch: .0 .32 .64 .96 .128"], ["Switch mgmt, WAN", "-", "172.31.63.160 - .239", "/30 per branch switch, DC switches .184/29, 12 WAN /30 links from .192"]]
def results(rows):
    r = []
    for a, b, k, w in rows:
        why = test(a, b, k); r.append([a, b, k.upper(), "Success" if why is None else "Blocked by " + why, ""])
    return table(["From", "To", "Test", "Expected result", "Observed"], r, "t")
acl_t, vlan_t = TESTS[:13], [t for t in TESTS[13:] if t[0] != "SDN-CONTROLLER"]
pre = lambda d, n, k=99: "<pre>ip access-list extended " + n + "\n" + "\n".join(" " + x for x in acls[d, n][:k]) + "</pre>"
CSS = """
body{font:10.4pt/1.36 'Liberation Serif',serif;color:#111;margin:0} section{break-before:page} section:first-of-type{break-before:auto}
h1{font-size:14.5pt;margin:0 0 5px;border-bottom:1.5px solid #1f5f8b} h2{font-size:11.5pt;margin:9px 0 3px;color:#1f5f8b} p{margin:4px 0} ul,ol{margin:3px 0;padding-left:18px}
table{border-collapse:collapse;width:100%;margin:4px 0;font-size:9pt;line-height:1.25} td,th{border:.6px solid #888;padding:2px 5px;text-align:left;vertical-align:top} th{background:#e6edf3} tr{break-inside:avoid}
.t td:last-child{width:15%} pre{font:7.9pt/1.25 'Liberation Mono',monospace;background:#f4f6f8;padding:4px 6px;margin:4px 0;white-space:pre-wrap} .two{display:flex;gap:10px} .two>*{flex:1} svg text{font-family:'Liberation Sans',sans-serif}
h2{break-after:avoid} #q2 pre{font-size:7pt} #q2 td,#q2 th{padding-top:1.5px;padding-bottom:1.5px} .cover{text-align:center;padding-top:52mm} .cover h1{border:0;font-size:23pt} .cover table{width:70%;margin:14mm auto;font-size:11pt} .cover td{padding:7px} code{font:90% 'Liberation Mono',monospace;background:#f1f3f5;padding:0 2px}"""
def report():
    return f"""<section class=cover><p style="font-size:14pt">Department of Computer Science and Engineering<br>Course: Advanced Networking &#160;|&#160; Course Code: CSE348<br>Semester: Fall 2026 &#160;|&#160; Section: 1</p>
<h1>Assignment Report</h1><p style="font-size:14pt">Design, Implementation, Security and Troubleshooting<br>of a Commercial Bank Network</p>
<table><tr><th>Student name</th><td>&#160;</td></tr><tr><th>Student ID</th><td>&#160;</td></tr><tr><th>Packet Tracer file</th><td>BankNetwork.pkt (submit as YourID.pkt)</td></tr><tr><th>Submission date</th><td>&#160;</td></tr></table></section>
<section id=q1><h1>Question 1. Network topology, devices and justification</h1>{svg()}
<p>The design is a dual-homed hub and spoke. Every branch has a primary link to the head office core (HO-CORE) and a backup link to the data center edge (DC-EDGE). OSPF area 0 chooses the path: the backup link has cost 50, so it carries traffic only when the primary fails. All data center traffic passes through the firewall DC-FW.</p>
<h2>Addressing plan (VLSM on 172.31.48.0/20, largest site first)</h2>{table(["Site","Computers","Block","Subnets (172.31.x.x)"],sites)}
<p>Branch 2 needs a /21, because a /22 gives only 1022 usable addresses and 1035 are required. Branch 3 needs a /24, because a /25 gives only 126 usable addresses and 128 are required. The largest blocks are placed first so that nothing overlaps; 172.31.61.232 - .255 and 172.31.63.240 - .255 stay free for growth.</p>
{table(["Example","Calculation"],[["Branch 2, 1035 computers","2<sup>10</sup> - 2 = 1022 is too small, 2<sup>11</sup> - 2 = 2046 is enough: 11 host bits, /21, mask 255.255.248.0"],["Head office, 408 computers","2<sup>8</sup> - 2 = 254 is too small, 2<sup>9</sup> - 2 = 510 is enough: 9 host bits, /23, mask 255.255.254.0"],["Data center, 17 servers","2<sup>4</sup> - 2 = 14 is too small, 2<sup>5</sup> - 2 = 30 is enough: 5 host bits, /27, mask 255.255.255.224"],["Router to router link, 2 addresses","2<sup>2</sup> - 2 = 2 is exact: 2 host bits, /30, mask 255.255.255.252"]])}
<h2>Devices and justification</h2>{table(["Device","Qty","Why it was selected"],[
["Cisco 3560-24PS multilayer switch","2","HO-CORE and DC-EDGE. Hardware inter-VLAN routing with SVIs, routed ports for the WAN links, ACL, DHCP and OSPF support in one device."],
["Cisco 2911 router","5","One per branch. Three Gigabit ports match the need exactly: primary WAN, backup WAN and LAN trunk (router-on-a-stick)."],
["Cisco 2811 router as firewall","1","DC-FW. Its security IOS image supports stateful inspection (ip inspect) with ACLs, and it still runs OSPF. A dedicated ASA is the production choice."],
["Cisco 2960-24TT switch","9","Access layer: VLANs, trunks, port security, PortFast and BPDU guard at low cost."],
["Access point","7","Staff and guest at the head office, one at each branch. Each SSID maps to its own VLAN."],
["Server","17","10 application, 4 database and 3 management servers."],["Network controller","1","SDN controller for central inventory, monitoring and policy."],
["PCs, laptops, ATMs","23","Representative hosts: 15 PCs, 3 laptops and 5 ATM terminals. The subnets are sized for every computer in the scenario."]])}
<p>For the full number of computers, 48-port access switches would be needed as follows: head office 9, Branch 1: 3, Branch 2: 22, Branch 3: 3, Branch 4: 5, Branch 5: 5.</p>
<h2>Interconnections</h2><ul><li><b>Branch to head office and data center:</b> two separate leased Ethernet links, so one line failure does not isolate a branch. Each uses a /30, which wastes no addresses.</li>
<li><b>HO-CORE, HO-SW1, HO-SW2:</b> a triangle of trunks. Spanning Tree blocks one link and reopens it on failure. HO-CORE is the root bridge.</li>
<li><b>DC-EDGE to DC-FW to DC-SW1:</b> in series, so no server can be reached without passing the firewall.</li>
<li><b>ATM booths:</b> wired in their own VLAN, never on Wi-Fi, with port security limiting the port to one MAC address.</li><li><b>Wireless:</b> each AP connects to one access port, so its users enter exactly one VLAN and that VLAN's ACL applies to them.</li></ul>
<h2>How the design meets the requirements</h2>{table(["Requirement","How it is met"],[["Wired and wireless access","Access switches in every site; staff Wi-Fi everywhere and separate guest Wi-Fi at the head office"],["Secure financial transactions","ATMs reach one server on one port (HTTPS); databases are not reachable by users"],["Departmental isolation","One VLAN and one subnet per department, with an ACL on each user gateway"],["Reliable branch connectivity","Two WAN links per branch with OSPF failover"],["Limited resources","VLSM fits every site in one /20 and leaves room for growth"],["Scalability and SDN","Repeated branch template and a central controller in the management zone"]])}
<p><b>Known limitation:</b> HO-CORE and DC-FW are single devices. A production bank should duplicate both.</p></section>

<section id=q2><h1>Question 2. ACL-based access policies</h1><p>The policy is least privilege: allow only what each group needs, then deny the rest. Extended ACLs filter unwanted traffic close to the source, and the firewall checks it again in front of the servers.</p>
{table(["Group","Allowed","Denied"],[["ATM booths","HTTPS to the ATM switch server only","Everything else, including staff PCs and databases"],["Branch and head office staff","Core banking (HTTP/HTTPS), DNS, ping to the application zone","Databases, management zone, ATM VLANs"],
["IT administration","All zones, SSH to network devices","-"],["Guest Wi-Fi","DHCP and outside addresses only","All bank addresses (172.16.0.0/12)"],["Application servers","Database zone","Starting sessions to the management zone"]])}
<h2>Main configuration</h2><div class=two><div><p><b>BR1-R:</b> ATM VLAN, inbound on G0/2.30</p>{pre("BR1-R","VLAN30-IN")}<p><b>DC-FW:</b> database zone, outbound on Fa0/1.110</p>{pre("DC-FW","TO-DATABASE")}</div><div><p><b>DC-FW:</b> inbound on Fa0/0 (outside)</p>{pre("DC-FW","OUTSIDE-IN")}</div></div>
<pre>ip inspect name DC-STATEFUL tcp      (also udp and icmp; lets replies to server-initiated sessions back in)
interface FastEthernet0/0
 ip access-group OUTSIDE-IN in
 ip inspect DC-STATEFUL out
access-list 10 permit 172.31.57.128 0.0.0.63      (only IT and the management zone may use SSH)
line vty 0 4
 access-class 10 in
 transport input ssh</pre>
<h2>Verification</h2><p>PING is run from the Command Prompt. HTTP and HTTPS are opened in the Web Browser, for example https://{SWITCH} from the ATM.</p>{results(acl_t)}
<p><b>show access-lists</b> on BR1-R and DC-FW confirms the result: the match counter of the permit or deny line increases after each test. A blocked ping shows "Destination host unreachable" from the filtering router, or "Request timed out".</p></section>

<section id=q3><h1>Question 3. VLANs, inter-VLAN routing and restrictions</h1>
{table(["Site","VLANs"],[["Head office","10 Operations, 20 Finance, 30 IT, 40 Executive, 50 Staff Wi-Fi, 60 Guest Wi-Fi, 99 Device management"],["Each branch","10 Tellers, 20 Loans, 30 ATM, 40 Staff Wi-Fi, 99 Device management"],["Data center","100 Application, 110 Database, 130 Management, 199 Switch management"]])}
<div class=two><div><p><b>Head office:</b> SVIs on the 3560</p><pre>ip routing
interface Vlan10
 ip address 172.31.56.1 255.255.255.0
 ip access-group VLAN10-IN in
interface GigabitEthernet0/2
 switchport trunk encapsulation dot1q
 switchport mode trunk</pre></div><div><p><b>Branch 1:</b> router-on-a-stick</p><pre>interface GigabitEthernet0/2.10
 encapsulation dot1Q 10
 ip address 172.31.61.1 255.255.255.192
 ip access-group VLAN10-IN in
interface FastEthernet0/1      (on BR1-SW)
 switchport mode access
 switchport access vlan 10</pre></div></div>
<p>Restriction example, Operations on HO-CORE. The first lines let replies out, so IT can reach Operations while Operations cannot start a session to Finance, IT or Executive.</p>{pre("HO-CORE","VLAN10-IN")}
<h2>Verification results</h2>{results(vlan_t)}
<p><b>show vlan brief</b>, <b>show interfaces trunk</b> and <b>show ip route</b> confirm the port membership, the trunks and one connected route per VLAN.</p></section>

<section id=q4><h1>Question 4. Wireless troubleshooting</h1><p><b>Method:</b> work upward through the layers: radio association, security, VLAN, DHCP address, gateway, then ACL.</p>
{table(["Symptom","Layer to check","Tool"],[["No wireless link line to the AP","SSID, security key, distance","AP and laptop Config tab"],["Link is up but the address is 169.254.x.x","AP switch port VLAN, trunk, DHCP pool","show vlan brief, show interfaces trunk, show ip dhcp binding"],["Correct address but no access","Gateway, then ACL","ping gateway, show access-lists"]])}
<p>Problems 1 and 3 are present in the practice file BankNetwork_wireless_faults.pkt. Problem 2 appears when WPA2 is enabled on the AP only. Problem 4 is a coverage and channel planning issue.</p><h2>Problem 1. SSID mismatch</h2><p><b>Identified:</b> LAP-HO-STAFF has no link to AP-HO-STAFF and no valid address. The laptop still uses the SSID "Default", while the AP broadcasts "BANK-STAFF".</p><p><b>Solution:</b> on the laptop, Config &gt; Wireless0, set the SSID to BANK-STAFF. Set BANK-GUEST on LAP-HO-GUEST and BANK-BR1 on LAP-BR1.</p>
<h2>Problem 2. Security mismatch</h2><p><b>Identified:</b> after WPA2-PSK is enabled on the AP (Config &gt; Port 1), the laptop drops off even though its SSID is right, because its authentication is still Disabled.</p><p><b>Solution:</b> choose WPA2-PSK with AES and the same pass phrase on both sides. The key is case-sensitive. WPA2 also corrects the original weakness of an open bank network.</p>
<h2>Problem 3. Access point in the wrong VLAN</h2><p><b>Identified:</b> LAP-BR1 associates with AP-BR1 but receives a 169.254.x.x address. <b>show vlan brief</b> on BR1-SW lists Fa0/20 in VLAN 1, which has no gateway and no DHCP pool. This fault was introduced for the exercise with <b>switchport access vlan 1</b>.</p><p><b>Solution:</b></p><pre>BR1-SW(config)# interface FastEthernet0/20
BR1-SW(config-if)# switchport access vlan 40</pre><p>Then on the laptop run <b>ipconfig /renew</b>. It receives an address in 172.31.63.0/27.</p>
<h2>Problem 4. Weak signal or interference</h2><p><b>Identified:</b> a laptop placed outside the AP coverage area loses its link, and two nearby APs on the same channel interfere with each other.</p><p><b>Solution:</b> move the laptop closer or add an AP, and use non-overlapping channels: AP-HO-STAFF on channel 1 and AP-HO-GUEST on channel 6.</p>
<h2>Verification after the fixes</h2>{table(["Test","Expected result","Observed"],[["LAP-HO-STAFF: ipconfig","Address in 172.31.62.0/25, gateway 172.31.62.1",""],["LAP-HO-STAFF: ping "+CORE,"Success",""],["LAP-HO-GUEST: ipconfig","Address in 172.31.62.128/25, gateway 172.31.62.129",""],["LAP-HO-GUEST: ping "+CORE,"Blocked by VLAN60-IN. This is the guest policy, not a fault.",""],["LAP-BR1: ipconfig","Address in 172.31.63.0/27, gateway 172.31.63.1",""],["LAP-BR1: http://"+CORE,"Core banking page opens",""]],"t")}</section>

<section id=q5><h1>Question 5. Data center LAN, SDN and segmentation</h1><h2>Design</h2>
{table(["Zone","VLAN and subnet","Servers","Who may enter"],[["Application","100, 172.31.61.128/28","10: core banking, ATM switch, DNS, mail, internet banking, card payment, loan, HR/ERP, file, reporting","Staff to core banking and DNS, ATMs to the ATM switch, IT"],["Database","110, 172.31.61.144/29","4: primary, standby, cards, archive","Application servers, IT, management zone"],["Management","130, 172.31.61.152/29","3: AAA, syslog, backup, plus the SDN controller","IT; syslog messages from devices"],["Switch management","199, 172.31.63.184/29","-","Protected by the outside ACL and SSH access class"]])}
<pre>HO and branches --- DC-EDGE (3560) --- [ DC-FW 2811 ] ---802.1Q trunk--- DC-SW1 ---trunk--- DC-SW2
                                      outside | inside                  App V100         DB V110, Mgmt V130</pre>
<ul><li><b>Firewall:</b> DC-FW is the only path into the data center and the gateway of every server VLAN. It therefore also filters traffic between zones, not only traffic from outside.</li><li><b>Stateful inspection:</b> replies to sessions started by servers return automatically, so no wide permit rule is needed.</li>
<li><b>Switches:</b> server ports use access mode, port security, PortFast and BPDU guard. Only the needed VLANs are allowed on trunks.</li><li><b>Remaining risk:</b> a single firewall and single inter-switch trunk are single points of failure. In production, add an active/standby firewall pair and an EtherChannel.</li></ul>
<h2>How SDN-based central management helps</h2><p>SDN separates the control plane (decisions) from the data plane (forwarding). The controller learns the topology, holds the policy and sends it to the devices through its southbound interface, such as SSH, NETCONF or OpenFlow. Applications use its northbound REST API. In this network the controller is at 172.31.61.157, and the ACLs and VTY rules already allow it to reach the devices over SSH. Creating its first user, the SSH keys and the device discovery is a manual step.</p>
{table(["Goal","SDN central management","Network segmentation"],[["Scalability","A new branch or switch receives a standard template instead of manual configuration on each device.","A new service gets its own VLAN and subnet without redesigning the others. Broadcasts stay inside each zone."],
["Security","One policy is applied everywhere, so rules do not drift between branches. An infected host can be isolated quickly from one place.","A compromised web or application server cannot freely reach management systems. Database access is limited to approved zones."],
["Resource management","Central view of link and device load. Traffic can be moved to less used paths and faults are found faster.","Bandwidth, QoS and server capacity can be planned per zone, with payment traffic given priority."]])}
<p><b>Limitation:</b> the controller is a valuable target and a possible single point of failure. It is placed in the management zone, is reachable only by IT, and should be deployed as a cluster in production. If it fails, OSPF and the existing device configurations keep forwarding traffic.</p>
<p><b>Conclusion:</b> segmentation limits what an attacker or a fault can affect, and SDN keeps that segmentation consistent as the bank grows.</p></section>"""
