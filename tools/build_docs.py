#!/usr/bin/env python3
"""Builds the three PDFs. Usage: python3 tools/build_docs.py"""
import base64, json, os, subprocess, tempfile
from generate import ROOT, check
import report, guide, viva
check()
b64 = lambda w: base64.b64encode(open(f"{ROOT}/tools/fonts/noto-sans-bengali-bengali-{w}-normal.woff2", "rb").read()).decode()
FONT = "".join(f"@font-face{{font-family:Bn;font-weight:{w};src:url(data:font/woff2;base64,{b64(w)})}}" for w in (400, 700))
page = lambda t, css, body: f"<!doctype html><html><meta charset=utf-8><title>{t}</title><style>{css}</style><body>{body}</body></html>"
docs = [["1_Assignment_Report", "CSE348 Assignment Report", report.CSS, report.report()],
        ["2_Implementation_Configuration_Guide", "Implementation and Configuration Guide", report.CSS + guide.CSS2, guide.guide()],
        ["3_Viva_Preparation_Guide", "Viva Preparation Guide", FONT + report.CSS + viva.CSS3, viva.viva()]]
job = [dict(path=f"{ROOT}/{n}.pdf", title=t, html=page(t, c, b)) for n, t, c, b in docs]
JS = """const {chromium}=require("playwright"),job=JSON.parse(require("fs").readFileSync(process.argv[2]));
(async()=>{const b=await chromium.launch();for(const d of job){const p=await b.newPage();await p.setContent(d.html);await p.evaluate(()=>document.fonts.ready);
await p.pdf({path:d.path,format:"A4",printBackground:true,outline:true,tagged:true,margin:{top:"13mm",bottom:"15mm",left:"14mm",right:"14mm"},displayHeaderFooter:true,headerTemplate:"<span></span>",
footerTemplate:`<div style="font-size:8px;width:100%;text-align:center;color:#555">${d.title} &nbsp;|&nbsp; <span class=pageNumber></span> / <span class=totalPages></span></div>`});}await b.close();})()"""
with tempfile.TemporaryDirectory() as t:
    open(t+"/j.json", "w").write(json.dumps(job)); open(t+"/r.js", "w").write(JS); subprocess.run(["node", t+"/r.js", t+"/j.json"], check=True)
