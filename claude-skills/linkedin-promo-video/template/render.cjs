// node render.cjs prev t1 t2 ... | node render.cjs seg W N [nocap] | node render.cjs thumb
const {chromium}=require('/Users/eramadan/node_modules/playwright');const fs=require('fs'),{spawn}=require('child_process');
const FPS=30,[,,mode,...a]=process.argv;
(async()=>{
  const exe=fs.readdirSync(process.env.HOME+'/Library/Caches/ms-playwright').filter(d=>d.startsWith('chromium_headless_shell')).sort().pop();
  const root=process.env.HOME+'/Library/Caches/ms-playwright/'+exe+'/',sub=fs.readdirSync(root).find(d=>d.startsWith('chrome'));
  const br=await chromium.launch({executablePath:root+sub+'/chrome-headless-shell'});
  const pg=await br.newPage({viewport:{width:1920,height:1080}});const errs=[];pg.on('pageerror',e=>errs.push(e.message));pg.on('requestfailed',r=>errs.push(r.url()));
  await pg.goto('file://'+__dirname+'/index.html');await pg.evaluate('window.ready');
  if(errs.length){console.log('ERR',errs);process.exit(1)}
  const shot=(q=95)=>pg.screenshot({type:'jpeg',quality:q});
  if(mode==='prev'){fs.mkdirSync('prev',{recursive:true});for(const t of a){await pg.evaluate(`renderFrame(${t})`);fs.writeFileSync(`prev/f_${(+t).toFixed(2).padStart(5,'0')}.jpg`,await shot(85))}}
  else if(mode==='thumb'){await pg.evaluate('renderThumb()');await pg.waitForTimeout(300);await pg.screenshot({path:'thumb.png'})}
  else{const D=await pg.evaluate('DUR'),N=Math.round(D*FPS),w=+a[0],k=+a[1],nc=a[2]==='nocap';if(nc)await pg.evaluate('window.NOCAP=1');
    const s=Math.floor(N*w/k),e=Math.floor(N*(w+1)/k);
    const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',FPS,'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-vf','scale=out_color_matrix=bt709:out_range=tv',`${nc?'nc':'seg'}${w}.mp4`],{stdio:['pipe','inherit','inherit']});
    for(let i=s;i<e;i++){await pg.evaluate(`renderFrame(${i/FPS})`);if(!ff.stdin.write(await shot()))await new Promise(r=>ff.stdin.once('drain',r))}
    ff.stdin.end();await new Promise(r=>ff.on('close',r));console.log('seg',w,e-s)}
  if(errs.length)console.log('ERR',errs.slice(0,5));await br.close()})();
