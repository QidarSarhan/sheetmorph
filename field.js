'use strict';
const byId=id=>document.getElementById(id);
const ar=document.documentElement.lang==='ar';
const paper=byId('paper'),g=paper.getContext('2d'), report=byId('report');
const rm=matchMedia('(prefers-reduced-motion: reduce)');
const choices=[...document.querySelectorAll('[data-value]')];
const fmt=n=>n.toLocaleString('en-US').replace('-','−');
const assets=1000,liabilities=500;
let equity=250, delta=250, progress=1, frame=0, began=0, active=true, w,h,dpr,hover=0,tilt=0;
const menu=byId('menu'),nav=byId('nav');
function toggle(open){
  menu.setAttribute('aria-expanded',String(open));nav.classList.toggle('open',open);
}
menu.onclick=()=>toggle(!nav.classList.contains('open'));
nav.onclick=()=>toggle(false);
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&nav.classList.contains('open')){toggle(false);menu.focus()}});
for(const b of document.querySelectorAll('.copy')){
  const icon=b.innerHTML, label=b.getAttribute('aria-label');
  b.onclick=async()=>{
    const pre=b.previousElementSibling;
    try{await navigator.clipboard.writeText(pre.textContent)}
    catch{
      const range=document.createRange();range.selectNodeContents(pre);
      getSelection().removeAllRanges();getSelection().addRange(range);
      if(!document.execCommand('copy'))return;
      getSelection().removeAllRanges();
    }
    b.textContent='✓';b.setAttribute('aria-label',ar?'تم النسخ':'Copied');
    clearTimeout(b.restore);b.restore=setTimeout(()=>{b.innerHTML=icon;b.setAttribute('aria-label',label)},1700);
  };
}
function show(value){
  equity=value;
  // This demo offers integer EGP amounts only. The CLI accepts four decimal places.
  const subtotal=liabilities+equity;
  delta=assets-subtotal;
  byId('sum').textContent=fmt(subtotal);
  byId('subtract').textContent='B2 − '+fmt(subtotal);
  choices.forEach(b=>b.setAttribute('aria-pressed',Number(b.dataset.value)===equity));
  byId('equation').textContent=fmt(assets)+' − '+fmt(liabilities)+' − '+fmt(equity)+' = '+fmt(delta);
  byId('status').textContent=delta?(ar?'الفرق':delta<0?'Difference':'Off by'):(ar?'متوازن':'Balanced');
  byId('amount').textContent=delta?fmt(delta)+' EGP':'';
  byId('signal').textContent=delta?'!':'✓';
  report.classList.toggle('equal',!delta);
  report.dataset.difference=delta.toFixed(4);
  began=performance.now();progress=rm.matches?1:0;schedule();
}
choices.forEach(b=>b.onclick=()=>show(Number(b.dataset.value)));
function resize(){
  w=paper.clientWidth;h=paper.clientHeight;
  dpr=Math.min(2.5,Math.max(1.5,devicePixelRatio));
  paper.width=Math.round(w*dpr);paper.height=Math.round(h*dpr);
  g.setTransform(dpr,0,0,dpr,0,0);draw();
}
function draw(){
  if(!w||!h||!active||document.hidden)return;
  g.clearRect(0,0,w,h);
  const narrow=w<700, extent=Math.min(w*1.02,1780), span=narrow?w*1.74:extent;
  const u=span/6, v=Math.min(h*.127,u*.46), mid=w/2;
  const time=progress, wave=Math.sin(time*Math.PI);
  // Perspective projection of a thin, flexible sheet. z is the height above the resting plane.
  function P(x,y,layer=0){
    const a=x/3, b=y/3;
    const pulse=wave*Math.exp(-4*(x-1+time*2.8)**2);
    const z=(.63*Math.sin(a*4.65+b*.83+.33)+.74*a*a+.28*b*a+tilt*a*.48+.54*pulse);
    const k=1/(1-.116*b-.022*z);
    return [mid+u*(x-(narrow?.13:.25)*b+.06*a*b)*k+layer*3, h*(narrow?.416:.427)+v*((y-.22*x)*k-z*(narrow?.66:.92))+layer*(5+3*Math.sin(a*4+b))];
  }
  function path(points,close=true){
    g.beginPath();points.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));if(close)g.closePath();
  }
  function edge(x1,y1,x2,y2,l=0){
    const n=Math.ceil(Math.hypot(x1-x2,y1-y2)*10);
    return Array.from({length:n+1},(_,i)=>P(x1+(x2-x1)*i/n,y1+(y2-y1)*i/n,l));
  }
  function box(x,y,r,b,l=0){
    path([...edge(x,y,r,y,l),...edge(r,y,r,b,l),...edge(r,b,x,b,l),...edge(x,b,x,y,l)]);
  }
  function stroke(color,width=1){g.strokeStyle=color;g.lineWidth=width;g.stroke()}
  function fill(color){g.fillStyle=color;g.fill()}
  function grad(stops){
    const f=g.createLinearGradient(mid-span/2,h*.64,mid+span/2,h*.29);
    stops.forEach(([i,c])=>f.addColorStop(i,c));return f;
  }
  const L=-3.12,R=3.08,T=-2.18,B=2.37;
  g.save();
  g.translate(0,6);g.shadowColor='#681700ab';g.shadowBlur=24*dpr;g.shadowOffsetY=18*dpr;
  box(L,T,R,B,3);fill('#b94d29');g.restore();
  for(let i=4;i>=1;i--){
    box(L,T,R,B,i);fill(grad([[0,'#ffb28b'],[.18,'#fff3dd'],[.33,'#ffb787'],[.58,'#ffd6b4'],[.89,'#fa9463'],[1,'#fff6de']]));
    stroke('#a7442266',.9);
  }
  box(L,T,R,B);
  fill(grad([[0,'#f6c899'],[.11,'#fff4dc'],[.2,'#fffdf5'],[.37,'#f6d7bf'],[.49,'#ffefd8'],[.67,'#fffdf4'],[.8,'#fff4de'],[.95,'#f1bd9e'],[1,'#ffdcb4']]));
  stroke('#fff4d6',1.5);
  box(L,T,R,-1.53);fill('#b46b401c');
  box(L,-1.53,-2.5,B);fill('#b46b4017');
  box(-1.5,-.55,1.5,.73);fill('#ff5b202c');
  const xGrid=[L,-2.5,-1.5,-.5,.5,1.5,2.5,R],yGrid=[T,-1.53,-.55,.73,1.55,B];
  for(const x of xGrid.slice(1,-1)){path(edge(x,T,x,B),false);stroke('#75422570',1)}
  for(const y of yGrid.slice(1,-1)){path(edge(L,y,R,y),false);stroke('#75422570',1)}
  // The three mapped operands are one range. D2 is the editable value in this illustration.
  for(let i=0;i<3;i++){
    const x=i-1, strength=wave*Math.exp(-((time*3.7-(2-i)-.5)**2)*3);
    if(strength>.01){box(x-.5,-.55,x+.5,.73);fill('rgba(255,92,32,'+strength*.68+')')}
  }
  box(-1.5,-.55,1.5,.73);stroke('#cf3610',2);
  box(.5,-.55,1.5,.73);fill(delta?'#ff5a28':'#99dfea');stroke('#2c1811',2.6);
  for(const x of [.5,1.5])for(const y of [-.55,.73]){
    const [X,Y]=P(x,y);g.fillStyle='#2c1811';g.fillRect(X-3.5,Y-3.5,7,7);
  }
  function textAt(str,x,y,size,color,bold=false,mono=false){
    const [cx,cy]=P(x,y),[rx,ry]=P(x+.02,y),[tx,ty]=P(x,y+.02);
    const slope=(ry-cy)/(rx-cx),skew=(tx-cx)/(ty-cy);
    g.save();g.translate(cx,cy);g.transform(1,Math.max(-.54,Math.min(.54,slope)),Math.min(.25,Math.max(-.32,skew)),1,0,0);
    g.font=(bold?'bold ':'')+size+'px '+(mono?'Consolas,monospace':'Arial,sans-serif');
    g.fillStyle=color;g.textAlign='center';g.textBaseline='middle';g.fillText(str,0,0,u*.88);
    g.restore();
  }
  const small=Math.min(19,Math.max(13,u*.09)),body=Math.min(v*.57,u*.186),label=Math.max(14,Math.min(24,u*.115));
  const labels=['entry_id','assets','liabilities','equity','currency'],data=['JE-07',fmt(assets),fmt(liabilities),fmt(equity),'EGP'];
  for(let i=narrow?1:0;i<(narrow?4:5);i++){
    textAt('ABCDE'[i],i-2,-1.85,small,'#593622',true,true);
    textAt(labels[i],i-2,-1.04,label,'#462917',true,true);
    textAt(data[i],i-2,.09,i===0||i===4?body*.76:body,'#24130d',true,true);
  }
  if(!narrow&&w>1140)for(const [str,y] of [['1',-1.04],['2',.09]])textAt(str,-2.71,y,small,'#593622',true,true);
  const [anchorX,anchorY]=P(1,.73);
  // This address identifies the chosen input. The finding belongs to the row.
  g.save();
  const tagW=narrow?33:44, tagH=narrow?21:26;
  g.translate(anchorX,anchorY);
  g.fillStyle='#22130f';g.beginPath();
  if(g.roundRect)g.roundRect(-tagW/2,-2,tagW,tagH,[0,0,5,5]);else g.rect(-tagW/2,-2,tagW,tagH);g.fill();
  g.font='bold '+(narrow?13:16)+'px Consolas,monospace';
  g.fillStyle='#fff8e9';g.textAlign='center';g.textBaseline='middle';
  g.fillText('D2',0,tagH/2-1);g.restore();
  const px=narrow?w/2:Math.min(w-report.offsetWidth/2-18,anchorX-report.offsetWidth*.16);
  const tip=Math.min(report.offsetWidth/2-22,anchorX-px);
  report.style.setProperty('--tip',tip+'px');
  const py=Math.min(h-report.offsetHeight-16,anchorY+Math.min(95,h*(narrow?.212:.14)));
  const rise=(1-Math.min(1,Math.max(0,(time-.32)/.68)))**2;
  report.style.left=px+'px';report.style.top=(py+rise*28)+'px';
  report.style.opacity=String(1-rise*.48);
  byId('sum').style.transform='translateY('+(1-Math.min(1,time/.42))*9+'px)';
  byId('amount').style.transform='translateY('+rise*9+'px)';
  path([[anchorX,anchorY+tagH-2],[anchorX,anchorY+tagH],[px+tip,py-18],[px+tip,py+rise*28]],false);stroke('#22130f',2);
  
}
function step(now){
  frame=0;
  if(!active||document.hidden)return;
  progress=rm.matches?1:Math.min(1,Math.max(0,(now-began)/850));
  tilt=rm.matches?0:tilt+(hover-tilt)*.12;
  draw();
  if(progress<1||(!rm.matches&&Math.abs(tilt-hover)>.002))schedule();
}
function schedule(){if(!frame&&active&&!document.hidden)frame=requestAnimationFrame(step)}
function sync(){
  if(!active||document.hidden){cancelAnimationFrame(frame);frame=0}
  else schedule();
}
paper.addEventListener('pointermove',e=>{if(e.pointerType==='mouse'&&!rm.matches){hover=e.offsetX/w-.5;schedule()}});
paper.addEventListener('pointerleave',()=>{hover=0;schedule()});
document.addEventListener('visibilitychange',sync);
rm.addEventListener('change',sync);
new IntersectionObserver(([e])=>{active=e.isIntersecting;sync()}).observe(paper);
new ResizeObserver(resize).observe(paper);
document.fonts.ready.then(resize);
resize();show(250);
