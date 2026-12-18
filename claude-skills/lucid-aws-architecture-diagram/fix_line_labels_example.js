// Per page: move line labels off nodes / other labels. Try locations, keep first clean one; white label background.
const B = skills.basecanvasediting, L = skills.lines;
const res = {};
const t0 = Date.now();
for (const p of B.getPages()) {
  if (Date.now() - t0 > 20000) { res[p.title] = 'skipped: time'; continue; }
  B.navigateToPage(p.id);
  const v = await B.validateCanvas({validators: ['lineTextOverlapsBlock']});
  const bad = [...new Set(v.issues.map(i => (i.description.match(/Line (\S+) text, (Block|Line \S+ text)/) || [])[1]).filter(Boolean))];
  const fixed = [], left = [];
  for (const id of bad) {
    const ta = (L.getText(id) || {textAreas: []}).textAreas[0];
    if (!ta || !ta.text) continue;
    L.setTextStyle(id, ta.textAreaName, {backgroundColor: '#ffffff'});
    let ok = false;
    for (const loc of [0.5, 0.3, 0.7, 0.2, 0.8, 0.12, 0.88]) {
      L.setTextPosition(id, ta.textAreaName, {location: loc, side: 'on'});
      const c = await B.validateCanvas({itemIds: [id], validators: ['lineTextOverlapsBlock']});
      if (!c.issues.some(i => i.description.includes('Line ' + id + ' text'))) { ok = true; fixed.push(id + '@' + loc); break; }
    }
    if (!ok) { L.setTextPosition(id, ta.textAreaName, {location: 0.5, side: 'on'}); left.push(id + ':' + ta.text); }
  }
  res[p.title] = {fixed, left};
}
return res;
