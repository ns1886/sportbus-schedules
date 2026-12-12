// Macht ein Bild der offiziellen Panoramakarte (Arosa Lenzerheide) für die Apple-TV-App.
// Läuft in der GitHub Action "Pistenplan-Bild". Ergebnis: pistenplan.jpg + pistenplan.json
import { chromium } from "playwright";
import { writeFileSync } from "node:fs";

const URL = "https://apps.lenzerheide.swiss/maps/pistenplan/?lang=de&embed=1&fullscreen=1";

const browser = await chromium.launch();
const page = await browser.newPage({
  viewport: { width: 1920, height: 1080 },   // Format eines Fernsehers
  deviceScaleFactor: 2,                       // 3840×2160 → scharf auf 4K-TVs
  locale: "de-CH",
  timezoneId: "Europe/Zurich",
});

await page.goto(URL, { waitUntil: "networkidle", timeout: 90_000 });
// Panorama und Live-Status werden nachgeladen
await page.waitForTimeout(12_000);
await page.screenshot({ path: "pistenplan.jpg", type: "jpeg", quality: 82 });

writeFileSync("pistenplan.json", JSON.stringify({
  stand: new Date().toISOString().replace(/\.\d{3}Z$/, "Z"),
  quelle: "© Arosa Lenzerheide",
  url: "https://arosalenzerheide.swiss/de/Skigebiet/Skifahren-Snowboarden/Pistenplan/Panoramakarte",
}, null, 2));

await browser.close();
console.log("Pistenplan-Bild erstellt");
