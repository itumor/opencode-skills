// Every frame is a pure function of t. One continuous 3D world; the camera travels, there are no slide cuts.
const $=s=>document.querySelector(s), W=$('#world'), P=1700;
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), lerp=(a,b,k)=>a+(b-a)*k;
const io=x=>x<.5?16*x**5:1-(-2*x+2)**5/2, ios=x=>-(Math.cos(Math.PI*x)-1)/2, out=x=>1-(1-x)**4;
const back=x=>1+2.2*(x-1)**3+1.2*(x-1)**2;
const p=(t,s,d,e=out)=>e(cl((t-s)/d));
const fmt=n=>Math.round(n).toLocaleString('en-US');
const S=TL.sents, DUR=TL.dur;
const q=(i,word,nth=0)=>{const m=S[i].words.filter(w=>w.w.toLowerCase().replace(/[^a-z0-9-]/g,'')===word);if(!m[nth])throw Error('cue '+i+' '+word);return m[nth].s};
const FIN='<path d="M18 170C60 150 95 60 158 22C128 62 112 110 108 161C78 160 46 163 18 170Z" fill="url(#fa)"/><path d="M158 22C138 62 132 118 176 170C150 164 128 162 108 161C112 110 128 62 158 22Z" fill="url(#fb)"/>';

// ---------- nodes ----------
const N=[];
function add(scene,html,o={}){const e=document.createElement('div');e.className='n '+(o.c||'');e.innerHTML=html;
  if(o.w)e.style.width=o.w+'px';if(o.h)e.style.height=o.h+'px';if(o.fs)e.style.fontSize=o.fs+'px';if(o.css)e.style.cssText+=';'+o.css;
  W.appendChild(e);const n=Object.assign({e,scene,x:0,y:0,z:0,rx:0,ry:0,rz:0,k:1,o:1,ax:.5,b:0},o);n.base={...n};N.push(n);return n}
const win=(scene,img,o,extra='')=>add(scene,`<div class=in><img src="img/${img}.png"></div>${extra}<div class=sheen></div>`,{...o,c:'win'});
const sheen=(n,t,s,d=1.6)=>{n.e.querySelector('.sheen').style.backgroundPositionX=lerp(130,-40,ios(cl((t-s)/d)))+'%'};
const inn=n=>n.e.querySelector('.in');

// station origins
const O={1:[0,0,0],2:[2700,0,0],3:[7900,-120,0],4:[10900,120,0],5:[13900,-140,0],6:[17100,60,0],7:[23600,0,0]};
const STEP=1240;

// cues
const c={ebrahim:q(1,'ebrahim'),shark:q(1,'shark'),research:q(2,'research'),verify:q(2,'verify'),draft:q(2,'draft'),visual:q(2,'visual'),
 review:q(3,'review'),approve:q(3,'approve'),publish:q(4,'publish'),measure:q(4,'measure'),h72:q(4,'seventy-two'),
 since:S[5].s,grew:q(5,'grew'),n419:q(5,'four'),n6591:q(5,'six'),end5:S[5].e,
 seven:S[6].s,imp:q(6,'hundred'),reach:q(6,'sixty-six'),saves:q(6,'ninety-nine'),out:q(7,'ninety-six'),outside:q(7,'outside'),
 k8s:S[8].s,n87:q(8,'eighty-seven'),post:S[9].s,room:q(9,'control'),sample:q(9,'here'),dash:q(9,'track'),lib:q(9,'plan'),ana:q(9,'compare'),h2:q(9,'seventy-two'),end9:S[9].e,
 ideas:q(0,'engineering'),useful:q(0,'useful'),target:S[10].s,ten:q(10,'ten'),one:q(11,'one'),cont:q(11,'continuous')};
const T2=c.research-1.0,T3=c.since-.62,T4=c.seven-.72,T5=c.k8s-.62,T6=c.post-.72,T7=c.target-.62;
const vis={1:[-1,T2+.75],2:[T2-.1,T3+.7],3:[T3-.1,T4+.75],4:[T4-.1,T5+.7],5:[T5-.1,T6+.75],6:[T6-.1,T7+.7],7:[T7-.1,99]};

// ---------- 1 opening ----------
const g1=win(1,'desk',{w:1050,h:497,x:-960,y:-230,z:-900,ry:30,b:3}), g2=win(1,'content',{w:560,h:760,x:1010,y:-230,z:-850,ry:-32,b:3}),
 g3=win(1,'art',{w:760,h:508,x:1500,y:560,z:-1700,ry:-20,b:5}), g4=win(1,'audfull',{w:620,h:523,x:-1500,y:620,z:-1700,ry:22,b:5});
const water=add(1,`<svg width=3600 height=300 viewBox="0 0 3600 300"><path fill=none stroke="url(#ln)" stroke-width=5 stroke-linecap=round /><path fill=none stroke="#2F7BFF" stroke-opacity=.35 stroke-width=2.5 /><path fill=none stroke="#3FD6C4" stroke-opacity=.22 stroke-width=2 /></svg>`,{w:3600,h:300,y:20});
const fin1=add(1,`<svg width=420 height=420 viewBox="0 0 200 200" style="overflow:visible;filter:drop-shadow(0 0 46px rgba(47,123,255,.55))">${FIN}</svg>`,{w:420,h:420,y:-150,z:30});
const nm=add(1,'<span>Ebrahim</span><span class=s style="font-weight:400;margin:0 34px">×</span><span>Shark</span>',{c:'t',fs:148,y:165,z:60});
const sub=add(1,'The LinkedIn growth journey',{c:'s',fs:50,y:290,z:60,css:'color:#C8D5EE'});

const TOP=[['AI',-320,-440,'#A78BFF'],['Leadership',300,-445,'#FF7D9C'],['Kubernetes',-610,-395,'#5B9BFF'],['GitOps',590,-400,'#5B9BFF'],['AWS FinOps',-740,-170,'#3FD6C4'],['DevOps',760,-180,'#FFB454']]
 .map(([h,x,y,col])=>({n:add(1,`<span style="display:inline-block;width:18px;height:18px;border-radius:9px;background:${col};margin-right:14px"></span>${h}`,{c:'pill',fs:38,x,y,z:120}),x,y}));
const RG=[0,1,2].map(i=>add(1,`<svg width=900 height=900 viewBox="0 0 100 100"><circle cx=50 cy=50 r=48 fill=none stroke="${i%2?'#5B9BFF':'#3FD6C4'}" stroke-width=.7 /></svg>`,{w:900,h:900,y:-150,z:10}));
const bornA=win(1,'caption',{w:330,h:330,x:-420,y:-300,z:90,ry:16}), bornB=win(1,'art',{w:400,h:267,x:430,y:-300,z:90,ry:-16});

// ---------- 2 workflow ----------
const stx=i=>i*STEP;
const RL=STEP*3+1500;
const rail=add(2,`<svg width=${RL} height=120><path id=rl0 fill=none stroke="#29427A" stroke-width=4 /><path id=railp fill=none stroke="url(#ln)" stroke-width=8 stroke-linecap=round /></svg>`,{w:RL,h:120,x:STEP*1.5,y:372,z:-20});
const swim=add(2,`<svg width=130 height=130 viewBox="0 0 200 200" style="overflow:visible;filter:drop-shadow(0 0 20px rgba(47,123,255,.8))">${FIN}</svg>`,{w:130,h:130,y:312,z:90});
const TT=[['Research & verify',c.research],['Draft & visual',c.draft],['Ebrahim approves',c.review],['Publish. Measure.',c.publish]];
const ttl=TT.map(([a],i)=>add(2,a,{c:'t',fs:92,x:stx(i),y:-372,z:70}));
const w1=win(2,'caption',{w:860,h:516,x:stx(0),y:-30,ry:9},`<div class=mark id=mk1></div><div class=mark id=mk2></div>`);
const w2=win(2,'art',{w:820,h:547,x:stx(1),y:-20,ry:-8});
const w3a=win(2,'caption',{w:510,h:562,x:stx(2)-240,y:-15,z:-60,ry:12}), w3b=win(2,'art',{w:620,h:414,x:stx(2)+170,y:-40,z:60,ry:-7});
const seal=add(2,`<svg width=260 height=260 viewBox="0 0 100 100"><circle cx=50 cy=50 r=46 fill="#0A1A3E" stroke="#3FD6C4" stroke-width=4 pathLength=100 stroke-dasharray=100 /><path d="M30 52L45 66L72 37" fill=none stroke="#fff" stroke-width=8 stroke-linecap=round stroke-linejoin=round pathLength=100 stroke-dasharray=100 /></svg>`,{w:240,h:240,x:stx(2)+430,y:140,z:170});
const w4=win(2,'art',{w:660,h:441,x:stx(3)-330,y:-25,z:-40,ry:12});
const dial=add(2,`<svg width=560 height=560 viewBox="0 0 200 200" style="overflow:visible"><circle cx=100 cy=100 r=92 fill="#081330" fill-opacity=.93 /><circle cx=100 cy=100 r=84 fill=none stroke="#1C3160" stroke-width=9 /><circle id=da cx=100 cy=100 r=84 fill=none stroke="url(#ln)" stroke-width=9 stroke-linecap=round pathLength=100 transform="rotate(-90 100 100)"/><text id=dn x=100 y=112 text-anchor=middle font-size=66 font-weight=800 letter-spacing=-3 fill="#fff">0</text><text x=100 y=141 text-anchor=middle font-size=19 font-weight=600 fill="#A9B8D6">hours, ± 6</text></svg>`,{w:500,h:500,x:stx(3)+310,y:-25,z:90});

// ---------- 3 growth ----------
const PT=[[0,6172,'Nov 23'],[9,6215,'Dec 2'],[20,6374,'Dec 13'],[30,6518,'Dec 23'],[36,6591,'Dec 29']];
const CW=1560,CH=400,px=d=>60+d/36*(CW-140),py=v=>CH-20-(v-6140)/(6600-6140)*(CH-60);
const LEN=[0];for(let i=1;i<5;i++)LEN.push(LEN[i-1]+Math.hypot(px(PT[i][0])-px(PT[i-1][0]),py(PT[i][1])-py(PT[i-1][1])));
const pl=PT.map(a=>px(a[0])+' '+py(a[1])).join('L');
const chart=add(3,`<svg width=${CW} height=${CH+80} style="overflow:visible"><defs><clipPath id=cc><rect id=ccr x=0 y=-80 width=0 height=${CH+80} /></clipPath></defs>
<line x1=20 x2=${CW-20} y1=${CH-10} y2=${CH-10} stroke="#29427A" stroke-width=2.5 />
<path d="M${pl}L${px(36)} ${CH-10}L${px(0)} ${CH-10}Z" fill="url(#ar)" clip-path="url(#cc)"/>
<path id=gl d="M${pl}" fill=none stroke="url(#ln)" stroke-width=9 stroke-linejoin=round stroke-linecap=round style="filter:drop-shadow(0 0 16px rgba(63,140,255,.7))"/>
${PT.map((a,i)=>`<g class=pt><line x1=${px(a[0])} x2=${px(a[0])} y1=${py(a[1])} y2=${CH-10} stroke="#5B9BFF" stroke-opacity=.35 stroke-width=2 stroke-dasharray="4 8"/><circle cx=${px(a[0])} cy=${py(a[1])} r=${i==4?17:11} fill="#050A16" stroke="${i==4?'#3FD6C4':'#8CC0FF'}" stroke-width=6 />${i<4?`<text x=${px(a[0])} y=${py(a[1])-32} text-anchor=middle font-size=40 font-weight=700 fill="#DCE8FF">${fmt(a[1])}</text>`:''}<text x=${px(a[0])} y=${CH+42} text-anchor=middle font-size=34 font-weight=600 fill="#A9B8D6">${a[2]}</text></g>`).join('')}
<circle id=hd r=13 fill="#fff" style="filter:drop-shadow(0 0 18px #5B9BFF)"/></svg>`,{w:CW,h:CH+80,y:140});
const dots=add(3,`<canvas width=${CW} height=${CH} style="display:block"></canvas>`,{w:CW,h:CH,y:100,z:12});
let ds=11;const dr=()=>(ds=(ds*16807)%2147483647)/2147483647;
const DOT=[];for(let i=1;i<5;i++)for(let j=0,n=PT[i][1]-PT[i-1][1];j<n;j++){const u=(j+dr())/n,X=lerp(px(PT[i-1][0]),px(PT[i][0]),u),Y=lerp(py(PT[i-1][1]),py(PT[i][1]),u);DOT.push([X,lerp(Y+20,CH-22,dr()**.9),dr(),i])}
if(DOT.length!==419)throw Error('dots '+DOT.length);
const leg=add(3,'<span style="display:inline-block;width:16px;height:16px;border-radius:8px;background:#7FE9DB;margin-right:14px"></span>each dot = one new follower',{c:'s',fs:32,x:-790,y:-22,z:60,ax:0,css:'color:#C8D5EE'});
const h419=add(3,'+0',{c:'big',fs:250,x:-800,y:-300,z:80,ax:0}), l419=add(3,'net new followers<br><span style="color:#A9B8D6;font-weight:500;font-size:34px;letter-spacing:-.01em">my account, since Nov 23, 2026</span>',{c:'t',fs:54,x:-790,y:-120,z:60,ax:0,css:'line-height:1.3'});
const p68=add(3,'+6.8%',{c:'big teal',fs:112,x:-70,y:-136,z:70,ax:0});
const e6591=add(3,'6,591',{c:'big',fs:124,x:612,y:-158,z:90});
const audW=win(3,'aud',{w:600,h:156,x:490,y:-352,z:60,ry:-8}), audT=add(3,'LinkedIn Audience Analytics',{c:'s',fs:32,x:490,y:-250,z:60,ry:-8});

// ---------- 4 seven days ----------
const DS=800/551,cwin=win(4,'discovery',{w:800,h:360,x:-455,y:150,z:30,ry:8},'<div class=hl id=h1></div><div class=hl id=h2></div><div class=hl id=h3></div>');
const cch=win(4,'cumchart',{w:640,h:341,x:-500,y:-250,z:-120,ry:12}), cct=add(4,'Cumulative impressions, by day',{c:'s',fs:30,x:-500,y:-448,z:-120,ry:12,css:'color:#C8D5EE'});
const NN=25,net=add(4,`<svg width=320 height=320 viewBox="-200 -200 400 400" style="overflow:visible"><circle r=70 fill="#0D2150" stroke="#2F7BFF" stroke-width=3 /><g transform="translate(-34 -38) scale(.36)">${FIN}</g>${Array.from({length:NN},(_,i)=>{const a=i/NN*6.2832-1.57,rr=i?160+(i*37%5)*9:52;return `<g class=nd><line x1=${Math.cos(a)*72} y1=${Math.sin(a)*72} x2=${Math.cos(a)*rr} y2=${Math.sin(a)*rr} stroke="#3FD6C4" stroke-opacity=${i?.45:0} stroke-width=2 /><circle cx=${Math.cos(a)*rr} cy=${Math.sin(a)*rr} r=${i?10:8} fill="${i?(i%3?'#3FD6C4':'#8CC0FF'):'#fff'}"/></g>`}).join('')}</svg>`,{w:320,h:320,x:705,y:10,z:60});
const eyebrow=add(4,'LinkedIn analytics &nbsp;·&nbsp; Dec 23 – 29, 2026 UTC',{c:'pill',fs:34,x:40,y:-420,z:60,ax:0});
const ST=[[100545,'impressions',c.imp],[66387,'members reached',c.reach],[99,'saves',c.saves],[96,'of impressions came from<br>outside my network',c.out]];
const stat=ST.map(([v,l],i)=>add(4,`<div class=big style="font-size:${[196,196,250,176][i]}px">0</div><div class="t" style="font-size:${i==3?48:68}px;margin-top:10px;color:#C8D5EE">${l}</div>`,{x:70,y:[-20,40,130,186][i],z:80,ax:0}));
const sec=add(4,'332 reactions &nbsp;·&nbsp; 59 comments',{c:'s',fs:38,x:76,y:326,z:50,ax:0});

// ---------- 5 post ----------
const post=win(5,'art',{w:890,h:595,x:-425,y:-45,ry:9});
const RP=[0,1,2,3].map(i=>add(5,`<svg width=1000 height=1000 viewBox="0 0 100 100"><circle cx=50 cy=50 r=48 fill=none stroke="${i%2?'#3FD6C4':'#5B9BFF'}" stroke-width=.6 /></svg>`,{w:1000,h:1000,x:-425,y:-45,z:-60}));
const HT='<path d="M50 86C20 62 8 46 8 30C8 16 18 8 29 8C38 8 46 13 50 21C54 13 62 8 71 8C82 8 92 16 92 30C92 46 80 62 50 86Z" fill="#fff"/>',CB='<path d="M18 16H82Q92 16 92 26V60Q92 70 82 70H46L26 88V70H18Q8 70 8 60V26Q8 16 18 16Z" fill="#fff"/>';
const FL=Array.from({length:18},(_,i)=>add(5,`<svg width=64 height=64 viewBox="-30 -30 160 160"><circle cx=50 cy=50 r=78 fill="${i%3?'#2F7BFF':'#1FA598'}"/>${i%3?HT:CB}</svg>`,{w:64,h:64,z:130}));
const e5=add(5,'Kubernetes file ownership post',{c:'s',fs:36,x:92,y:-300,z:70,ax:0,css:'color:#C8D5EE'});
const n87=add(5,'0',{c:'big',fs:172,x:85,y:-175,z:100,ax:0}), l87=add(5,'lifetime impressions<br><span style="color:#A9B8D6;font-weight:500;font-size:34px;letter-spacing:-.01em">as viewed Dec 29, 2026</span>',{c:'t',fs:54,x:92,y:0,z:80,ax:0,css:'line-height:1.35'});
const r5=add(5,'<span class="big blue" style="font-size:84px">286</span><span class=s style="font-size:34px;margin:0 36px 0 12px">reactions</span><span class="big blue" style="font-size:84px">17</span><span class=s style="font-size:34px;margin-left:12px">comments</span>',{x:92,y:170,z:70,ax:0});

// ---------- 6 Postfolio ----------
const DW=1440,DK=DW/1514,DX=1640, dbox=(b,pad=0)=>`left:${(b[0]-pad)*DK}px;top:${(b[1]-pad)*DK}px;width:${(b[2]-b[0]+2*pad)*DK}px;height:${(b[3]-b[1]+2*pad)*DK}px`;
const pf=(n,i,x)=>win(6,'sm_'+n,{w:DW,h:784*DK,x:i*DX,y:-2,ry:i?-9:-38,rx:i?0:16},x);
const smp=`<div class=pill style="position:absolute;right:18px;top:11px;z-index:5;width:262px;text-align:center;font-size:33px;background:#0B7F74;padding:9px 0;box-shadow:none">SAMPLE DATA</div>`;
const RW=(id,y,h)=>`<div class=mark id=${id} style="left:${24*DK}px;width:${1466*DK}px;top:${y*DK}px;height:${h*DK}px;border-radius:0"></div>`;
const desk=pf('dashboard',0,`<div class=hl id=d1 style="${dbox([24,389,895,769],-1)}"></div>${smp}`), lib=pf('posts',1,[0,1,2,3,4].map(i=>RW('r'+i,337+i*81.8,81)).join('')+smp),
 ana=pf('analytics',2,[0,1,2].map(i=>RW('a'+i,386+i*53.5,52)).join('')+`<div class=hl id=d4 style="${dbox([1300,338,1462,544],0)};border-color:#0FA595;box-shadow:0 0 30px rgba(15,165,149,.5)"></div>${smp}`);
const PL=['Track followers','Plan every post','Compare results at 72 h'].map((h,i)=>add(6,h,{c:'t',fs:66,x:i*DX,y:-440,z:60}));

// ---------- 7 target + close ----------
const BW=1500,bx=v=>v/10000*BW;
const bar=add(7,`<svg width=${BW+40} height=60 style="overflow:visible"><rect x=20 y=14 width=${BW} height=32 rx=16 fill="#132450" stroke="#2C4A8C" stroke-width=2 /><rect id=bf x=20 y=14 width=0 height=32 rx=16 fill="url(#ln)" style="filter:drop-shadow(0 0 20px rgba(47,123,255,.7))"/></svg>`,{w:BW+40,h:60,y:70});
const fin7=add(7,`<svg width=150 height=150 viewBox="0 0 200 200" style="overflow:visible;filter:drop-shadow(0 0 22px rgba(47,123,255,.6))">${FIN}</svg>`,{w:150,h:150,y:22,z:20});
const b1=add(7,'0',{c:'big',fs:190,x:-BW/2,y:-190,z:60,ax:0}), b1l=add(7,'followers, Dec 29',{c:'s',fs:42,x:-BW/2+6,y:-60,z:50,ax:0});
const b2=add(7,'10,000',{c:'big blue',fs:120,x:BW/2,y:-150,z:60,ax:1}), b2l=add(7,'next target',{c:'s',fs:42,x:BW/2,y:-60,z:50,ax:1});
const b3=add(7,'65.9% of the way',{c:'t teal',fs:64,y:190,z:40});
const finE=add(7,`<svg width=360 height=360 viewBox="0 0 200 200" style="overflow:visible;filter:drop-shadow(0 0 46px rgba(47,123,255,.55))">${FIN}</svg>`,{w:360,h:360,y:-250,z:40});
const water7=add(7,`<svg width=3600 height=300 viewBox="0 0 3600 300"><path fill=none stroke="url(#ln)" stroke-width=5 /><path fill=none stroke="#2F7BFF" stroke-opacity=.35 stroke-width=2.5 /><path fill=none stroke="#3FD6C4" stroke-opacity=.22 stroke-width=2 /></svg>`,{w:3600,h:300,y:-86});
const RG7=[0,1,2].map(i=>add(7,`<svg width=900 height=900 viewBox="0 0 100 100"><circle cx=50 cy=50 r=48 fill=none stroke="${i%2?'#5B9BFF':'#3FD6C4'}" stroke-width=.7 /></svg>`,{w:900,h:900,y:-250,z:10}));
const e1=add(7,'One workflow.',{c:'t',fs:124,y:40,z:60}), e2=add(7,'Continuous improvement.',{c:'t',fs:124,y:178,z:60}), e3=add(7,'Ebrahim <span style="opacity:.6;font-weight:400;margin:0 10px">×</span> Shark',{c:'s',fs:52,y:308,z:50,css:'color:#C8D5EE;font-weight:600'});

// ---------- camera: additive eased moves, so velocity is always continuous ----------
const M=[];const mv=(t0,d,o,e=io)=>M.push([t0,d,o,e]);
const go=(t0,d,a,b,dz=520)=>{mv(t0,d,{x:b[0]-a[0],y:b[1]-a[1],z:b[2]-a[2]});M.push([t0,d,{z:dz},x=>Math.sin(Math.PI*x)**2]);};
const cam0={x:0,y:-190,z:-760,rx:0,ry:0};
mv(0,2.3,{y:190,z:760},ios); mv(3,T2-3,{z:-130,ry:0},ios);
const s2=i=>[O[2][0]+stx(i),O[2][1],0];
go(T2,1.35,[0,0,-130],s2(0));
go(c.draft-.75,1.15,s2(0),s2(1),260); go(c.review-.85,1.1,s2(1),s2(2),260); go(c.publish-.85,1.1,s2(2),s2(3),260);
go(T3,1.4,s2(3),O[3]); mv(T3+1.2,c.end5-T3-1.2,{z:-110},ios); go(T4,1.4,[O[3][0],O[3][1],-110],O[4]);
mv(T4+1.2,T5-T4-1.2,{z:-40},ios);
mv(T5-.3,1.5,{x:-345,y:10,z:-420}); go(T5,1.4,[O[4][0],O[4][1],-40],O[5]); mv(c.n87-1.25,1.5,{x:345,y:-10,z:420}); mv(c.n87,T6-c.n87,{z:-50},ios);
go(T6,1.4,[O[5][0],O[5][1],-50],O[6]);
const s6=i=>[O[6][0]+i*DX,O[6][1],0];go(c.lib-.6,1.05,s6(0),s6(1),240);go(c.ana-.6,1.1,s6(1),s6(2),240);mv(c.ana+.5,c.end9-c.ana-.1,{x:70,y:10,z:-110},ios);go(T7,1.4,[s6(2)[0]+70,O[6][1]+10,-110],O[7]);
mv(T7+1.2,DUR-T7-1.2,{z:-110},ios);
function cam(t){const k={...cam0};for(const[t0,d,o,e]of M){const f=e(cl((t-t0)/d));for(const a in o)k[a]+=o[a]*f}
  k.ry+=Math.sin(t*.42)*1.6;k.rx+=Math.sin(t*.33+1)*.9;k.x+=Math.sin(t*.5)*10;k.y+=Math.cos(t*.41)*7;return k}

// ---------- background ----------
const bg=$('#bg').getContext('2d');let sd=7;const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;
const DUST=Array.from({length:900},()=>[rnd()*24500-2000,(rnd()-.5)*2600,-rnd()*2600+500,rnd()]);
function back0(t,k){const g=bg;g.globalCompositeOperation='source-over';let G=g.createLinearGradient(0,0,0,1080);G.addColorStop(0,'#071129');G.addColorStop(.6,'#050B1A');G.addColorStop(1,'#040812');g.fillStyle=G;g.fillRect(0,0,1920,1080);
  g.globalCompositeOperation='lighter';
  const blob=(x,y,r,col,a)=>{G=g.createRadialGradient(x,y,0,x,y,r);G.addColorStop(0,`rgba(${col},${a})`);G.addColorStop(1,`rgba(${col},0)`);g.fillStyle=G;g.fillRect(0,0,1920,1080)};
  blob(960+700*Math.sin(k.x*.00045+.6),330+90*Math.sin(t*.2),950,'32,88,220',.30);blob(960-760*Math.sin(k.x*.00037+1.1),860,760,'20,130,140',.15);
  for(const[x,y,z,s]of DUST){const d=P-(z-k.z);if(d<250)continue;const f=P/d,X=960+(x-k.x)*f-k.ry*8,Y=540+(y-k.y+Math.sin(t*.3+s*9)*18)*f;if(X<-40||X>1960)continue;
    const foc=Math.abs(z-k.z)/1500,r=(1.1+s*1.5)*f+foc*1.7;g.fillStyle=`rgba(${s>.8?'95,220,205':'130,175,255'},${(.38-foc*.16)*(.4+s*.6)})`;g.beginPath();g.arc(X,Y,Math.max(.4,r),0,7);g.fill()}}

// ---------- per-scene animation ----------
const rise=(n,t,s,d=.7,dy=46)=>{const k=p(t,s,d);n.o=k;n.y=n.base.y+(1-k)*dy};
const fly=(n,t,s,d=1.1,o={})=>{const k=p(t,s,d);n.o=cl(k*1.6);n.z=n.base.z+(1-k)*(o.z??-700);n.y=n.base.y+(1-k)*(o.y??90);n.ry=n.base.ry+(1-k)*(o.ry??-26);n.rx=n.base.rx+(1-k)*(o.rx??10)};
function anim(t){
  // 1
  [g1,g2,g3,g4].forEach((n,i)=>{const k=p(t,.35+i*.28,1.8);n.o=k*(i<2?.62:.4);n.z=n.base.z-(1-k)*600;n.x=n.base.x+Math.sin(t*.3+i*2)*22+(i%2?-1:1)*t*6;n.y=n.base.y+Math.cos(t*.35+i)*14;n.b=n.base.b;sheen(n,t,1.5+i*1.3,2.6)});
  [water,water7].forEach(w=>w.e.querySelectorAll('path').forEach((a,j)=>{let d='';for(let x=0;x<=3600;x+=30){const u=(x-1800)/1800,y=150+j*20+(12+j*7)*Math.sin(x*.0062+t*(1.5-j*.35)+j*1.7)*Math.exp(-u*u*1.1)+6*Math.sin(x*.013-t*1.1);d+=(x?'L':'M')+x+' '+y.toFixed(1)}a.setAttribute('d',d)}));
  water.e.style.clipPath=`inset(-50px ${lerp(52,0,p(t,0,1.7,io))}% -50px ${lerp(47,0,p(t,0,1.7,io))}%)`;water.o=.95;
  const f=p(t,.25,1.5);fin1.y=fin1.base.y+(1-f)*330;fin1.e.style.clipPath=`inset(-80px -80px ${lerp(96,12,f)}% -80px)`;fin1.rz=(1-f)*9;
  const pul=1+.05*Math.exp(-(((t-c.shark-.18)/.2)**2))+.09*Math.exp(-(((t-c.useful+.1)/.16)**2));fin1.k=pul;
  rise(nm,t,1.15,.9);rise(sub,t,2.0,.8);
  const sp=nm.e.children,lit=p(t,c.ebrahim-.15,.3)-p(t,c.shark-.1,.3),lis=p(t,c.shark-.1,.3);
  sp[0].style.color=`rgb(${lerp(244,91,lit)},${lerp(248,155,lit)},255)`;sp[2].style.color=`rgb(${lerp(244,63,lis)},${lerp(248,214,lis)},${lerp(255,196,lis)})`;
  TOP.forEach(({n,x,y},i)=>{const a=p(t,1.9+i*.13,.7),k=cl((t-c.ideas+.35-i*.1)/.95)**2.4,an=t*.6+i;n.o=a*(1-cl((k-.82)/.18));n.x=lerp(x+Math.sin(an)*26,20,k);n.y=lerp(y+Math.cos(an*1.2)*18,-150,k)-Math.sin(k*Math.PI)*90;n.k=lerp(.8+.2*a,.25,k)});
  RG.forEach((n,i)=>{const k=cl((t-c.useful+.25-i*.16)/1.3);n.o=k>0?(1-k)**1.6*.6:0;n.k=lerp(.25,1.7,out(k))});
  [bornA,bornB].forEach((n,i)=>{const k=p(t,c.useful-.12+i*.12,.95);n.o=cl(k*2)*(1-p(t,T2-.1,.5));n.k=lerp(.12,1,k);n.x=lerp(10,n.base.x,k)+Math.sin(t*.7+i*2)*8;n.y=lerp(-150,n.base.y,k)-Math.sin(k*Math.PI)*70+Math.cos(t*.6+i)*7;n.rz=(1-k)*(i?16:-16);sheen(n,t,c.useful+.7+i*.2,1.3)});
  // 2
  {const X0=STEP*1.5-RL/2,hx=cam(t+.12).x-O[2][0]+150,wy=x=>60+12*Math.sin(x*.009-t*3.2),pa=(a,b)=>{let d='';for(let x=a;x<=b;x+=20)d+=(d?'L':'M')+x.toFixed(0)+' '+wy(x).toFixed(1);return d};
   $('#rl0').setAttribute('d',pa(0,RL));const e=cl(hx-X0,30,RL);$('#railp').setAttribute('d',pa(0,e));swim.x=hx;swim.y=swim.base.y+(wy(e)-60);swim.rz=5*Math.cos(e*.009-t*3.2);swim.o=p(t,T2+.45,.5);rail.o=p(t,T2+.3,.6)}
  ttl.forEach((n,i)=>rise(n,t,TT[i][1]-(i?.35:.45),.6));
  fly(w1,t,T2+.1,1.1);const sc=ios(cl((t-c.research)/(c.draft-c.research-.25)));inn(w1).style.transform=`translateY(${-sc*428}px)`;
  [['#mk1',299,c.verify+.05],['#mk2',319,c.verify+.4]].forEach(([s,y,at],i)=>{const e=$(s);const K=860/551;Object.assign(e.style,{left:10*K+'px',top:(y*K+ -sc*428)+'px',width:(i?58:512)*K+'px',height:21*K+'px',transform:`scaleX(${p(t,at,.45,ios)})`})});
  fly(w2,t,c.draft-.45,1.1);sheen(w2,t,c.visual-.2,1.2);w2.ry+=(t-c.draft)*1.6;
  fly(w3a,t,c.review-.6,1);fly(w3b,t,c.review-.45,1);
  {const k=p(t,c.approve-.1,.55,back);seal.o=cl((t-c.approve+.1)/.12);seal.k=lerp(1.7,1,k);const a=seal.e.querySelectorAll('circle,path');a[0].style.strokeDashoffset=100-100*p(t,c.approve-.1,.5);a[1].style.strokeDashoffset=100-100*p(t,c.approve+.12,.4)}
  fly(w4,t,c.publish-.65,1);sheen(w4,t,c.publish,1.1);
  {fly(dial,t,c.publish-.1,.9,{ry:20});const k=p(t,c.measure-.1,c.h72+.55-c.measure,ios);$('#da').style.strokeDasharray=`${k*100} 200`;$('#da').style.opacity=k>0?1:0;$('#dn').textContent=Math.round(72*k)}
  // 3
  {fly(chart,t,T3+.2,1.1,{y:140,ry:0,rx:24});const k=ios(cl((t-c.since-.15)/(c.n419+.85-c.since-.15))),L=k*LEN[4];let i=1;while(i<4&&LEN[i]<L)i++;
   const u=cl((L-LEN[i-1])/(LEN[i]-LEN[i-1])),X=lerp(px(PT[i-1][0]),px(PT[i][0]),u),Y=lerp(py(PT[i-1][1]),py(PT[i][1]),u);
   $('#gl').style.strokeDasharray=`${L} 9999`;h419.e.textContent='+'+fmt(lerp(PT[i-1][1],PT[i][1],u)-6172);$('#ccr').setAttribute('width',X);$('#hd').setAttribute('cx',X);$('#hd').setAttribute('cy',Y);$('#hd').style.opacity=k>0&&k<1?1:0;$('#gl').style.opacity=k>0?1:0;
   dots.z=chart.z-chart.base.z+12;dots.y=dots.base.y+chart.y-chart.base.y;dots.rx=chart.rx;dots.o=chart.o;
   {const g=dots.e.firstChild.getContext('2d');g.clearRect(0,0,CW,CH);for(const[x,y,r,i]of DOT){const v=cl((X+160*p(t,c.n419+.6,.7,ios)-x)/150);if(v<=0||k<=0)continue;const e=back(v),tw=.72+.28*Math.sin(t*2.6+r*40);g.globalAlpha=cl(v*2)*tw;g.fillStyle=r>.55?'#7FE9DB':r>.25?'#8CC0FF':'#fff';g.beginPath();g.arc(x+(1-e)*(r-.5)*220,y-(1-e)*(50+r*70),lerp(9,4.6,cl(v)),0,7);g.fill()}g.globalAlpha=1}
   chart.e.querySelectorAll('.pt').forEach((g,j)=>g.style.opacity=cl((L-LEN[j]+(j?60:30))/60)*(k>0||j?1:cl((t-T3-.9)*3)));}
  rise(h419,t,T3+.75,.6);rise(l419,t,T3+.95,.6);rise(leg,t,T3+1.15,.6);rise(p68,t,c.n419+.95,.6);
  {const k=p(t,c.n6591+.1,.6,back);e6591.o=cl((t-c.n6591-.1)/.15);e6591.k=lerp(.6,1,k)}
  fly(audW,t,c.n6591+.75,1,{ry:-40});sheen(audW,t,c.n6591+1.3,1.2);rise(audT,t,c.n6591+1.1,.5,20);
  // 4
  {const k=p(t,c.imp-1.15,1.25,ios);fly(cch,t,T4+.1,1.2,{ry:30});fly(cwin,t,T4+.3,1.2,{ry:30});cwin.x=lerp(130,-455,k);cch.x=lerp(-330,-500,k);cct.x=cch.x;cct.z=cch.z;cct.ry=cch.ry;cct.o=cch.o*p(t,T4+.7,.5);sheen(cwin,t,c.imp-.8,1.4);sheen(cch,t,c.seven+.4,1.6);
   [['#h1',[17,74,206,104],c.imp,c.reach-.3],['#h2',[17,206,232,238],c.reach,c.saves-.2],['#h3',[14,160,536,188],c.out,99]].forEach(([s,b,a,z])=>{const e=$(s),k=p(t,a,.35)*(1-p(t,z,.25));Object.assign(e.style,{left:b[0]*DS+'px',top:b[1]*DS+'px',width:(b[2]-b[0])*DS+'px',height:(b[3]-b[1])*DS+'px',opacity:k})})}
  net.o=p(t,c.out-.05,.4);net.rz=(t-c.out)*3;net.k=lerp(.6,1,p(t,c.out-.05,.8));net.e.querySelectorAll('.nd').forEach((g,i)=>{const k=p(t,c.out+.15+i*.065,.55,back);g.setAttribute('transform',`scale(${k.toFixed(3)})`);g.style.opacity=cl(k*2)});
  rise(eyebrow,t,c.imp-.75,.6);
  stat.forEach((n,i)=>{const[v,,at]=ST[i],inK=p(t,at-.1,.45);let push=0;for(let j=i+1;j<4;j++)push+=p(t,ST[j][2]-.62,.6,io);const first=cl(push);
   n.o=cl(inK*1.4)*(1);n.k=lerp(lerp(.8,1,inK),.4,first);n.y=lerp(n.base.y+(1-inK)*60,-292+i*134,first);
   const kk=p(t,at-.12,i==2?.6:.7);n.e.firstChild.textContent=i==3?Math.round(96*kk)+'%':fmt(v*kk)});
  rise(sec,t,c.saves+.35,.5,24);sec.o*=1-p(t,c.out-.6,.35);
  // 5
  fly(post,t,T5+.05,1.2,{ry:30});post.ry-=5*p(t,c.k8s,4,ios);sheen(post,t,c.k8s+.5,1.7);
  RP.forEach((n,i)=>{const k=cl((t-c.n87+.1-i*.42)/2.2);n.o=k>0?(1-k)**1.5*.38:0;n.k=lerp(.55,2.2,out(k))});
  FL.forEach((n,i)=>{const u=(i*.618)%1,k=cl((t-c.n87-.5-i*.11)/1.9);n.o=k>0?Math.min(1,k*6)*(1-cl((k-.55)/.45)):0;n.x=-810+u*760+Math.sin(k*5+i)*26;n.y=260-k*(430+u*150);n.k=.55+.5*((i*.37)%1)});
  rise(e5,t,c.n87-.55,.6);rise(n87,t,c.n87-.2,.5);n87.e.textContent=fmt(87299*p(t,c.n87-.2,1.25));rise(l87,t,c.n87+.45,.6);rise(r5,t,c.n87+1.15,.6);
  // 6
  fly(desk,t,T6+.08,1.1,{z:-900,ry:-20});{const k=p(t,c.post+.35,c.sample+.4-c.post,ios);desk.ry=lerp(desk.ry,0,k);desk.rx=lerp(desk.rx,0,k)}sheen(desk,t,c.room+.2,1.8);
  [[lib,c.lib],[ana,c.ana]].forEach(([n,at])=>{fly(n,t,at-1.0,1.1,{ry:-30});n.ry*=1-p(t,at-.5,1,ios);sheen(n,t,at,1.4)});
  rise(PL[0],t,c.dash-.45,.6);rise(PL[1],t,c.lib-.3,.5);rise(PL[2],t,c.ana-.3,.5);
  $('#d1').style.opacity=p(t,c.dash-.1,.35);$('#d4').style.opacity=p(t,c.h2,.4);
  const sw=(id,a)=>{const e=$(id),k=p(t,a,.3,ios);e.style.transform=`scaleX(${k})`;e.style.opacity=1-.75*p(t,a+.3,.6)};
  for(let i=0;i<5;i++)sw('#r'+i,c.lib+.2+i*.13);for(let i=0;i<3;i++)sw('#a'+i,c.ana+.45+i*.25);
  // 7
  const ex=p(t,c.one-.55,.65,ios),bk=p(t,c.target-.05,1.35,ios);
  [bar,fin7,b1,b1l,b2,b2l,b3].forEach(n=>{n._ex=ex});
  fly(bar,t,T7+.4,.9,{ry:0,rx:0,z:0,y:60});$('#bf').setAttribute('width',bx(6591)*bk);
  fin7.o=p(t,T7+.6,.5);fin7.x=-BW/2+bx(6591)*bk-22;fin7.y=fin7.base.y+Math.sin(t*3)*3;fin7.rz=-(1-bk)*4;
  rise(b1,t,T7+.6,.5);b1.e.textContent=fmt(6591*bk);rise(b1l,t,T7+.8,.5);rise(b2,t,c.ten-.1,.5);rise(b2l,t,c.ten+.3,.5);rise(b3,t,c.target+1.3,.5);
  [bar,fin7,b1,b1l,b2,b2l,b3].forEach(n=>{n.o*=1-ex;n.y+=ex*-60;n.z=n.base.z-ex*300});
  {const k=p(t,c.one-.35,1);finE.o=cl(k*1.5);finE.y=finE.base.y+(1-k)*140;finE.k=lerp(.8,1,k)}
  water7.o=p(t,c.one-.2,.8)*.95;water7.e.style.clipPath=`inset(-50px ${lerp(50,0,p(t,c.one-.3,1.5,io))}%)`;
  RG7.forEach((n,i)=>{const k=cl((t-c.cont-i*.2)/1.7);n.o=k>0?(1-k)**1.6*.5:0;n.k=lerp(.3,2,out(k))});
  rise(e1,t,c.one-.1,.65);rise(e2,t,c.cont-.1,.65);rise(e3,t,c.cont+.75,.7);
}
function renderFrame(t){
  const k=cam(t),a=cam(t-1/60),b=cam(t+1/60);back0(t,k);anim(t);
  W.style.transform=`perspective(${P}px) rotateX(${k.rx}deg) rotateY(${k.ry}deg) translate3d(${-k.x}px,${-k.y}px,${-k.z}px)`;
  for(const n of N){const[v0,v1]=vis[n.scene],o=O[n.scene],V=cl((t-v0)/.25)*(1-cl((t-v1+.3)/.3)),op=V*n.o;
    if(op<.003){n.e.style.display='none';continue}n.e.style.display='';n.e.style.opacity=op;
    n.e.style.transform=`translate(${-n.ax*100}%,-50%) translate3d(${o[0]+n.x}px,${o[1]+n.y}px,${o[2]+n.z}px) rotateY(${n.ry}deg) rotateX(${n.rx}deg) rotateZ(${n.rz}deg) scale(${n.k})`;
    n.e.style.transformOrigin=`${n.ax*100}% 50%`;n.e.style.filter=n.b?`blur(${n.b}px) brightness(.62)`:''}
  const vx=Math.abs(b.x-a.x)*.17,vy=Math.abs(b.y-a.y)*.17;
  if(vx+vy>1.2){$('#mbg').setAttribute('stdDeviation',`${vx.toFixed(2)} ${vy.toFixed(2)}`);$('#stage').style.filter='url(#mb)'}else $('#stage').style.filter='';
  let cp=null;for(const s of S)if(s.id<11)for(const c of s.caps)if(t>=c.s-.04&&t<c.e)cp=c;
  const C=$('#cap span');if(cp){C.textContent=cp.t;C.style.opacity=cl((t-cp.s+.04)/.12)}else C.style.opacity=0;
  $('#cap').style.display=window.NOCAP?'none':'';
  $('#fade').style.opacity=Math.max(1-cl(t/.35),cl((t-DUR+.55)/.5));
}
function renderThumb(){renderFrame(0);const e=$('#thumb');$('#fade').style.opacity=0;$('#world').style.display='none';$('#cap').style.display='none';const k=cam(8);back0(8,{...k,x:300});
  e.style.display='block';e.innerHTML=`<div class=win style="position:absolute;left:1130px;top:240px;width:740px;height:625px;transform:perspective(1600px) rotateY(-20deg) rotateX(4deg);opacity:.95"><div class=in><img src="img/audfull.png"></div></div>
  <svg style="position:absolute;left:100px;top:84px;filter:drop-shadow(0 0 30px rgba(47,123,255,.6))" width=210 height=210 viewBox="0 0 200 200">${FIN}</svg>
  <div class=t style="position:absolute;left:330px;top:140px;font-size:88px">Ebrahim <span style="font-weight:400;opacity:.6">×</span> Shark</div>
  <div class=big style="position:absolute;left:88px;top:370px;font-size:380px;text-shadow:0 20px 80px rgba(5,10,22,.9)">+419</div>
  <div class=t style="position:absolute;left:104px;top:775px;font-size:84px;text-shadow:0 6px 30px #050A16">LinkedIn followers</div>
  <div class=s style="position:absolute;left:108px;top:885px;font-size:46px;color:#C8D5EE">Net, Nov 23 – Dec 29, 2026</div>`}
window.ready=Promise.all([...[400,500,600,700,800].map(w=>document.fonts.load(w+' 40px Inter')),...[...document.images].map(i=>i.decode())]).then(()=>true);
