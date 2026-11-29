const { chromium } = require('playwright');
const fs = require('fs'); const path = require('path');
(async () => {
  const [abcFile, jsFile, outPng] = process.argv.slice(2);
  const abc = fs.readFileSync(abcFile, 'utf8');
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1000, height: 800 } });
  await p.setContent('<html><body style="background:#fff;margin:0"><div id="o"></div></body></html>');
  await p.addScriptTag({ path: jsFile });
  const res = await p.evaluate((abc) => {
    const t = ABCJS.renderAbc('o', abc, { staffwidth: 940, add_classes: true });
    return { warnings: t[0].warnings || [], lines: t[0].lines.length };
  }, abc);
  console.log(JSON.stringify(res, null, 1).slice(0, 2000));
  await p.screenshot({ path: outPng, fullPage: true }); await b.close();
})();
