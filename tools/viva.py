#!/usr/bin/env python3
"""PDF 3: viva guide. Questions live in viva.txt."""
import html, re
from generate import ROOT, dev, links
from report import table
CSS3 = """.b,.b td{font-family:'Liberation Sans','Bn',sans-serif} .q{break-inside:avoid;margin:7px 0 9px;padding-left:9px;border-left:2.5px solid #1f5f8b} .q b{font-family:'Liberation Sans',sans-serif;font-size:10pt} .q p{font-family:'Liberation Sans','Bn',sans-serif;font-size:9.8pt;line-height:1.6;margin:3px 0} code{font-family:'Liberation Mono',monospace} h1{break-after:avoid;margin-top:16px}"""
fmt = lambda s: re.sub(r"2\^(\d+)", r"2<sup>\1</sup>", re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(s, quote=False)))
def viva():
    o, n, k, q = [], 0, 0, None
    for ln in open(f"{ROOT}/tools/viva.txt", encoding="utf-8"):
        ln = ln.strip()
        if ln.startswith("## "): k += 1; o.append(f"<h1>{k}. {ln[3:]}</h1>")
        elif ln.startswith("Q: "): assert q is None, q; q = ln[3:]
        elif ln.startswith("A: "): n += 1; o.append(f"<div class=q><b>Q{n}. {html.escape(q)}</b><p>{fmt(ln[3:])}</p></div>"); q = None
        else: assert not ln, ln
    code = lambda s: f"<code>{s}</code>"
    facts = [["Address block","172.31.48.0/20 = 4096 addresses"],["Devices and cables",f"{len(dev)} devices, {len(links)} cables"],["Site blocks","Branch 2: /21, Head office: /23, Branches 3, 4 and 5: /24, Branch 1: /25, Data center: /27"],["Core banking server","172.31.61.130"],["ATM switch server","172.31.61.131"],["DNS server","172.31.61.132"],["Syslog server","172.31.61.155"],["SDN controller","172.31.61.157"],["Head office VLANs","10 Operations, 20 Finance, 30 IT, 40 Executive, 50 Staff Wi-Fi, 60 Guest Wi-Fi, 99 Device management"],["Branch VLANs","10 Tellers, 20 Loans, 30 ATM, 40 Staff Wi-Fi, 99 Device management"],["Data center VLANs","100 Application, 110 Database, 130 Management, 199 Switch management"],["OSPF","Process 1, area 0, backup link cost 50"],["Login","admin / Bank@348"]]
    demo = [["BR1-TELLER","ping 172.31.61.130","Success: teller core banking server-এ যেতে পারে"],["BR1-TELLER","ping 172.31.61.146","Fail: database firewall-এ block"],["ATM-BR1 browser","https://172.31.61.131","Page খুলবে: ATM-এর একমাত্র অনুমোদিত server"],["ATM-BR1","ping 172.31.61.130","Fail: ATM ACL-এ block"],["HO-OPS1","ping 172.31.57.4","Fail: Operations থেকে Finance block"],["HO-IT1","ping 172.31.57.4","Success: IT সব জায়গায় যেতে পারে"],["BR1-R","show access-lists","Match counter বেড়েছে"],["BR1-R","show ip ospf neighbor","দুইটা neighbor, state FULL"],["HO-SW1","show vlan brief","VLAN ও port-এর তালিকা"]]
    return f"""<section class=cover><h1>Viva Preparation Guide</h1><p style="font-size:14pt">CSE348 Advanced Networking<br>Commercial Bank Network Project</p><p style="font-size:12pt">{n} questions in English with answers in Bangla</p></section>
<section><h1>Quick facts to remember</h1>{table(["Item","Value"],facts)}<h1>Commands for a live demo</h1><p class=b>Viva-র আগে এগুলো নিজে একবার চালিয়ে দেখো। ডান পাশে প্রত্যাশিত ফলাফল দেওয়া আছে।</p>{table(["Device","Command","Expected result"],[[a,code(b),c] for a,b,c in demo],"b")}
<h1>How to use this guide</h1><ul class=b><li>উত্তর মুখস্থ না করে নিজের ভাষায় বলার চেষ্টা করো।</li><li>Packet Tracer খুলে রেখে পড়ো এবং command-গুলো নিজে চালাও।</li><li>যেটা জানো না বা test করোনি, সেটা সৎভাবে বলো।</li></ul></section><section>{"".join(o)}</section>"""
