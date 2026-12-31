const { chromium } = require("playwright"), { execFileSync } = require("child_process"), path = require("path");
(async () => { const html = execFileSync("python3", [path.join(__dirname, "answers.py")], { maxBuffer: 1e8 }).toString();
  const b = await chromium.launch(), p = await b.newPage(); await p.setContent(html);
  await p.pdf({ path: path.join(__dirname, "..", "Assignment_Answers.pdf"), preferCSSPageSize: true, printBackground: true }); await b.close(); })();
