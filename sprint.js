'use strict';
const $=id=>document.getElementById(id), ar=document.documentElement.lang==='ar', say=(en,arabic)=>ar?arabic:en;
const board=$('canvasContainer'),tray=$('weightArea'),motion=matchMedia('(prefers-reduced-motion: reduce)');
let S, running=false, paused=false, visible=true, pick,drag,last,raf;
const wins=()=>Math.abs(S.left-S.right)<5;
function hud(){
  for(const [id,key] of [['sc','score'],['wv','wave'],['hp','hp'],['tm','time'],['left','left'],['right','right']]){
    const v=String(Math.ceil(S[key]));
    if($(id).textContent!==v)$(id).textContent=v;
  }
  board.classList.toggle('uneven',!wins());
  const gap=String(Math.abs(S.left-S.right));
  if($('gap').textContent!==gap)$('gap').textContent=gap;
  $('beam').style.transform='rotate('+Math.max(-11,Math.min(11,(S.right-S.left)*1.15))+'deg)';
  $('meter').style.transform='scaleX('+(motion.matches?Math.ceil(S.time):S.time)/30+')';
}
function select(el){
  pick?.setAttribute('aria-pressed','false');
  pick=el;pick?.setAttribute('aria-pressed','true');
}
function fresh(){
  S={score:0,wave:1,time:30,hp:3,left:0,right:0,placed:[],combo:1};
}
function deal(){
  cancel();select(null);tray.replaceChildren();
  for(let i=0;i<Math.min(10,4+S.wave);i++){
    const el=document.createElement('button'),n=Math.floor(Math.random()*20)-10;
    el.className='weight';el.textContent=(n>0?'+':'')+n;
    el.dataset.val=n;el.setAttribute('aria-pressed','false');el.disabled=!running;
    el.addEventListener('pointerdown',e=>{
      if(!running||paused||drag||e.button!==0)return;
      select(el);el.setPointerCapture(e.pointerId);
      drag={el,x:e.clientX,y:e.clientY,id:e.pointerId};
    });
    el.addEventListener('click',()=>{if(running&&!paused&&!el.disabled)select(el)});
    el.addEventListener('keydown',e=>{
      if(['ArrowLeft','ArrowRight','1','2'].includes(e.key)){
        e.preventDefault();place(el,['1','ArrowLeft'].includes(e.key)?'left':'right');
      }
    });
    tray.append(el);
  }
  $('leftTrail').textContent=$('rightTrail').textContent='';
  hud();
}
function cancel(){
  if(!drag)return;
  const {el,id}=drag;drag=null;
  if(el.hasPointerCapture(id))el.releasePointerCapture(id);
  el.style.transform='';el.classList.remove('moving');
}
addEventListener('pointercancel',cancel);
addEventListener('pointermove',e=>{
  if(!drag||drag.id!==e.pointerId)return;
  drag.el.classList.add('moving');
  drag.el.style.transform='translate('+(e.clientX-drag.x)+'px,'+(e.clientY-drag.y)+'px)';
});
addEventListener('pointerup',e=>{
  if(!drag||drag.id!==e.pointerId)return;
  const {el}=drag;cancel();
  const pan=document.elementFromPoint(e.clientX,e.clientY)?.closest('[data-pan]');
  if(pan)place(el,pan.dataset.pan);
});
function burst(pan){
  if(motion.matches)return;
  for(let i=0;i<10;i++){
    const bit=document.createElement('i');pan.append(bit);
    const a=i*Math.PI/5;
    bit.animate([{opacity:1},{transform:'translate('+Math.cos(a)*68+'px,'+Math.sin(a)*56+'px) rotate(160deg)',opacity:0}],{duration:460,easing:'ease-out'}).onfinish=()=>bit.remove();
  }
}
function place(el,pan){
  if(!running||paused||!el||el.disabled)return;
  cancel();
  const val=Number(el.dataset.val);
  S[pan]+=val;S.placed.push({val,pan});
  $(pan+'Trail').textContent=S.placed.filter(e=>e.pan===pan).map(e=>e.val>0?'+'+e.val:e.val).join(' ');
  el.disabled=true;el.classList.add('used');select(null);hud();burst($(pan).parentElement);
  $('live').textContent=say('Left '+S.left+', right '+S.right,'اليسار '+S.left+'، اليمين '+S.right);
  (tray.querySelector('button:enabled')||$('pause')).focus({preventScroll:true});
}
for(const el of document.querySelectorAll('[data-pan]'))el.onclick=()=>place(pick,el.dataset.pan);
function finishWave(){
  let m;
  if(wins()){
    const gain=10*S.combo*S.wave;S.score+=gain;S.combo++;
    m=say('Balanced','متوازن')+'  +'+gain;
  }else{
    S.hp--;S.combo=1;m=say('Out of balance','غير متوازن')+'  −1';
  }
  $('live').textContent=m;
  if(!S.hp){
    board.querySelectorAll('.weight,[data-pan]').forEach(el=>el.disabled=true);
    running=false;cancel();$('gameOver').hidden=false;
    $('finalScore').textContent=say('Score ','النتيجة ')+S.score;
    $('restartBtn').focus();$('pause').disabled=true;hud();return;
  }
  $('message').textContent=m;
  if(!motion.matches)$('message').animate([{transform:'translateY(8px)',opacity:0},{transform:'none',opacity:1}],300);
  S.wave++;S.time=30;S.left=S.right=0;S.placed=[];deal();
  tray.firstElementChild.focus({preventScroll:true});
}
function tick(now){
  S.time=Math.max(0,S.time-(now-last)/1000);last=now;
  if(!S.time)finishWave();
  if(running){hud();schedule()}
}
function schedule(){
  if(motion.matches)timer=setTimeout(()=>{raf=requestAnimationFrame(tick)},Math.max(16,(S.time-Math.ceil(S.time)+1)*1000));
  else raf=requestAnimationFrame(tick);
}
let timer;
function sync(){
  clearTimeout(timer);cancelAnimationFrame(raf);
  if(running&&!paused&&visible&&!document.hidden){last=performance.now();raf=requestAnimationFrame(tick)}
  else cancel();
}
function start(){
  fresh();running=true;paused=false;
  board.querySelectorAll('[data-pan]').forEach(el=>el.disabled=false);
  $('gameOver').hidden=true;$('message').textContent='';
  $('start').textContent=say('Restart','أعد اللعب');
  $('pause').textContent=say('Pause (P)','توقّف مؤقتًا (P)');$('pause').disabled=false;
  board.classList.remove('paused');deal();sync();tray.firstElementChild.focus({preventScroll:true});
}
function pause(){
  if(!running)return;
  paused=!paused;board.classList.toggle('paused',paused);
  $('pause').textContent=paused?say('Resume (P)','تابع (P)'):say('Pause (P)','توقّف مؤقتًا (P)');sync();
}
$('start').onclick=$('restartBtn').onclick=start;$('pause').onclick=pause;
addEventListener('keydown',e=>{
  if(e.key.toLowerCase()==='p'&&!e.repeat)pause();
  if(e.key==='Enter'&&!running&&!e.target.closest('button,a'))start();
});
document.addEventListener('visibilitychange',sync);
motion.addEventListener('change',sync);
new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;sync()}).observe(board);
fresh();deal();
window.__LW={start,state:()=>({...S})};
