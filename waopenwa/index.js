require("dotenv").config();
const fs = require("fs");
const path = require("path");
const { parse } = require("csv-parse/sync");
const { create } = require("@open-wa/wa-automate");

function sanitizeNumber(num, cc="") {
  const digits = String(num || "").replace(/\D/g, "");
  if (!digits) return "";
  return cc && !digits.startsWith(cc) ? cc + digits : digits;
}

function fillTemplate(tpl, vars) {
  return tpl.replace(/\{(\w+)\}/g, (_, k) => (vars[k] ?? ""));
}

async function sleep(ms){ return new Promise(r => setTimeout(r, ms)); }

(async () => {
  const csvPath = path.resolve("customers.csv");
  const tplPath = path.resolve("template.txt");
  const customers = parse(fs.readFileSync(csvPath, "utf-8"), {
    columns: true,
    skip_empty_lines: true
  });
  const template = fs.readFileSync(tplPath, "utf-8").trim();

  const DEFAULT_CC = process.env.DEFAULT_CC || "";
  const DELAY = Math.max(Number(process.env.DELAY_SECONDS || 8), 6) * 1000;

  const client = await create({
    sessionId: "customer-outreach",
    multiDevice: true,
    useChrome: true,
    headless: false,        // visible is more reliable
    qrTimeout: 0,           // wait indefinitely for QR on first run
    authTimeout: 0,
    cacheEnabled: true
  });

  console.log("Logged in.");

  const fails = [];

  for (let i = 0; i < customers.length; i++) {
    const row = customers[i];
    const raw = row.phone;
    const number = sanitizeNumber(raw, DEFAULT_CC);
    if (!number || number.length < 10) {
      console.log(`[SKIP] Invalid number: ${raw}`);
      fails.push({ phone: raw, reason: "invalid" });
      continue;
    }

    const message = fillTemplate(template, row);
    const jid = `${number}@c.us`; // individual chat

    try {
      console.log(`[${i+1}/${customers.length}] ${jid} ← ${message.slice(0,60)}${message.length>60?'...':''}`);
      await client.sendText(jid, message);
      await sleep(DELAY);
    } catch (e) {
      console.log(`[FAIL] ${jid} -> ${e.message || e}`);
      fails.push({ phone: raw, reason: String(e) });
      await sleep(5000);
    }
  }

  if (fails.length) {
    fs.writeFileSync("failed.json", JSON.stringify(fails, null, 2));
    console.log(`Done with errors. See failed.json (${fails.length} failures).`);
  } else {
    console.log("All messages sent successfully.");
  }

  // Optional: gracefully close the client/browser when done
  // await client.kill();
})();
