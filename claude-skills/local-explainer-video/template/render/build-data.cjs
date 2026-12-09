// Builds V/render/data.js for the player. The player runs from file://, so fetch() is not
// available; this embeds script.json, the timeline, the captures, the code slices and the
// architecture region map. Display-only masking is applied to the whole data.js text.
// Usage: node build-data.cjs           (uses V/audio/timeline.json if present, else a stub)
// Reads only: V/script.json, V/audio/timeline.json, V/captures/*, V/assets/*, K files, TF file.
const fs = require('fs');
const path = require('path');

const V = '/Users/eramadan/gitwork/iac/docs/coint-21929-onprem-irsa-demo/video';
const K = '/Users/eramadan/gitwork/iac/docs/coint-21929-onprem-irsa-demo';
const TF = '/Users/eramadan/gitwork/iac/.worktrees/pref-coint21929-irsa-lab-stage2/lower/dev/services/onprem_irsa_lab.tf';
const ANSI = /\x1B\[[0-9;?]*[A-Za-z]/g;

const rd = (p) => (fs.existsSync(p) ? fs.readFileSync(p, 'utf8') : null);
const script = JSON.parse(fs.readFileSync(path.join(V, 'script.json'), 'utf8'));

// ---- timeline: real one if the AUDIO worker wrote it, else a 3.5 s-per-sentence stub ----
let timeline;
let timelineSource;
const realTl = path.join(V, 'audio/timeline.json');
if (fs.existsSync(realTl)) {
  timeline = JSON.parse(fs.readFileSync(realTl, 'utf8'));
  timelineSource = 'audio/timeline.json';
} else {
  let t = 0;
  const scenes = script.scenes.map((sc) => {
    const sentences = sc.sentences.map((s, i) => {
      const gap = i === sc.sentences.length - 1 ? 0.9 : 0.35;
      const st = t;
      const en = t + 3.5;
      t = en + gap;
      return { i, start_s: +st.toFixed(3), end_s: +en.toFixed(3), text: s.text };
    });
    return { id: sc.id, start_s: sentences[0].start_s, end_s: sentences[sentences.length - 1].end_s, sentences };
  });
  timeline = { sample_rate: 24000, total_s: scenes[scenes.length - 1].end_s, scenes };
  timelineSource = 'render/timeline.stub.json';
  fs.writeFileSync(path.join(V, 'render/timeline.stub.json'), JSON.stringify(timeline, null, 2));
}

// ---- captures: every capture the script references, ANSI stripped ----
const capKeys = new Set(['captures/usage.txt']);
const codeKeys = {};
script.scenes.forEach((sc) =>
  sc.sentences.forEach((s) => {
    const v = s.visual;
    if (v.type === 'terminal' && v.capture) capKeys.add(v.capture);
    if (s.requires) capKeys.add(s.requires);
    if (v.type === 'code') codeKeys[v.file] = true;
  })
);
const captures = {};
for (const k of capKeys) {
  const txt = rd(path.join(V, k));
  if (txt !== null) captures[k] = txt.replace(ANSI, '');
}

// ---- code slices: full file text, split into lines (1-based numbering done in the player) ----
const code = {};
for (const k of Object.keys(codeKeys)) {
  let p;
  if (k === 'TF') p = TF;
  else if (k.startsWith('captures/')) p = path.join(V, k);
  else p = path.join(K, k);
  const txt = rd(p);
  code[k] = txt === null ? null : txt.replace(/\s+$/, '').split('\n');
}

// ---- architecture image: size from the PNG header (IHDR), no image library needed ----
const imgPath = path.join(V, 'assets/architecture.png');
const imageOk = fs.existsSync(imgPath);
let imgW = 2300;
let imgH = 1394;
if (imageOk) {
  const hdr = fs.readFileSync(imgPath).subarray(0, 24);
  if (hdr.toString('ascii', 12, 16) !== 'IHDR') throw new Error('architecture.png is not a PNG');
  imgW = hdr.readUInt32BE(16);
  imgH = hdr.readUInt32BE(20);
}

// Named regions, in pixels of assets/architecture.png (measured on the 2300 x 1394 PNG).
// Keys are the architecture scene sentences in order (index 0..8).
const ARCH_KEYS = ['intro', 'step1', 'step2', 'step3', 'step4', 'step5', 'step6', 'step7', 'callout'];
const REGION_PX = {
  intro: null, // full view, then slow zoom to 1.25x centre (player)
  // step 1: webhook stack box + namespace demo box (service account, pod)
  step1: [75, 405, 965, 855],
  // step 2: signing key box + kube-apiserver + token text + pod
  step2: [75, 215, 870, 830],
  // step 3: pod and AWS STS with arrows 3 and 6 between them
  step3: [535, 660, 1470, 830],
  // step 4: STS, arrow 4, CloudFront, S3 bucket, ACM, Route 53
  step4: [1205, 240, 1935, 830],
  // step 5: STS, IAM role, IAM OIDC provider
  step5: [1200, 672, 2210, 860],
  // step 6: pod, arrows 6 and 6b, box "AWS services the pod calls"
  step6: [535, 660, 2225, 1145],
  // step 7: STS and CloudTrail
  step7: [1200, 672, 1880, 1045], // widened so the IAM role label is not cut at the region edge
  // callout: orange network note at the bottom right + STS
  callout: [1200, 672, 2265, 1305],
};
const regions = {};
for (const k of ARCH_KEYS) {
  const b = REGION_PX[k];
  regions[k] = b === null ? null : [b[0] / imgW, b[1] / imgH, b[2] / imgW, b[3] / imgH];
}
// AWS account id digits "468381823127" in the header line of the AWS box (x 1386..1485, y 173..185),
// covered with a 2 px margin by an opaque white box (child of the zoomed image layer).
const ACCOUNT_MASK_PX = [1384, 170, 1488, 189];
const maskFrac = [ACCOUNT_MASK_PX[0] / imgW, ACCOUNT_MASK_PX[1] / imgH, ACCOUNT_MASK_PX[2] / imgW, ACCOUNT_MASK_PX[3] / imgH];

let data = {
  script,
  timeline,
  timelineSource,
  captures,
  code,
  imageOk,
  imgW,
  imgH,
  archKeys: ARCH_KEYS,
  regions,
  maskFrac,
};

// ---- display masking (applies to every string in data.js; source files and captures untouched) ----
const MASKS = [
  [/468381823127/g, '************'],
  [/AROA[A-Z0-9]{17}/g, 'AROA*****************'],
  [/\/Users\/eramadan\//g, '/Users/<user>/'],
  [/sfo-devopsgit01\.eqxdev\.exigengroup\.com/g, '<gitlab-host>'],
];
let json = JSON.stringify(data);
const maskCounts = {};
for (const [re, rep] of MASKS) {
  maskCounts[String(re)] = (json.match(re) || []).length;
  json = json.replace(re, rep);
}

fs.writeFileSync(path.join(V, 'render/data.js'), 'window.DATA = ' + json + ';\n');
const missingCaps = [...capKeys].filter((k) => !(k in captures));
const missingCode = Object.keys(code).filter((k) => code[k] === null);
console.log(JSON.stringify({
  timelineSource,
  total_s: timeline.total_s,
  captures_embedded: Object.keys(captures),
  captures_missing: missingCaps,
  code_embedded: Object.keys(code).filter((k) => code[k] !== null),
  code_missing: missingCode,
  imageOk,
  imgW,
  imgH,
  mask_replacements: maskCounts,
}, null, 2));
