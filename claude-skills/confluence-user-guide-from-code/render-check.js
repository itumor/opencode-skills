// Paste into mcp__claude-in-chrome__javascript_tool after navigate (one item per page in a browser_batch).
// Confluence DC view page: checks only the part before <h1>Manual way (drop `man` logic for a whole page).
await new Promise(r=>setTimeout(r,1500));
const mc=document.querySelector('#main-content');
const all=[...mc.querySelectorAll('h1,h2')];
const man=all.find(h=>h.tagName=='H1'&&/^Manual way/.test(h.textContent.trim()));
const before=e=>man?!!(e.compareDocumentPosition(man)&4):true;
const h2=all.filter(h=>h.tagName=='H2'&&before(h)).map(h=>h.textContent.trim());
const tocs=[...mc.querySelectorAll('.toc-macro')].map(t=>[...t.querySelectorAll('a')].map(a=>a.textContent.trim()));
const ex=[...mc.querySelectorAll('.expand-container')].filter(before).map(c=>{const b=c.querySelector('.expand-content');
  return{title:(c.querySelector('.expand-control-text')||{}).textContent,open:!!b&&getComputedStyle(b).display!='none'&&b.offsetHeight>0}});
JSON.stringify({ver:(document.querySelector('meta[name=page-version]')||{}).content,h2,toc:tocs[0],
  tocEqH2:tocs[0]?JSON.stringify(tocs[0])==JSON.stringify(h2):null,
  expands:ex.length,open:ex.filter(e=>e.open).map(e=>e.title),
  macroErr:(mc.innerText.match(/Error rendering macro|Unknown macro|Unable to render/g)||[]).length,
  unresolved:mc.querySelectorAll('a.unresolved,a.createlink').length,
  ANum:[...mc.querySelectorAll('h1,h2,h3,h4')].map(h=>h.textContent.trim()).filter(t=>/^A\d+\./.test(t)),
  brokenImg:[...mc.querySelectorAll('img')].filter(i=>before(i)&&i.complete&&i.naturalWidth==0).length})
