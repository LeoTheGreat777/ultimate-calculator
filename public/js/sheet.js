// The sheets from the bottom of the screen: History, and on phones All modes and the ? dialog (the working, Tips, Functions,
// charts). They all behave the same, like the iPhone's: a sheet floats, a little in from the edges with round corners. A long one
// opens at part of the screen; dragged up it follows the finger and fills the screen, the gaps closing as it goes, and dragged
// down it floats again and then closes. Over a list, the list scrolls first; back at its top, the same drag moves the sheet.
//
// While it moves it is as tall as when fully open and only pushed down (transform) and cut to its shape (clip-path), both set in
// the same frame, so nothing inside is laid out again. Once still it gets the height that shows, so its list can be scrolled to its end.
const SHEET_GAP=8,SHEET_TOP=30,SHEET_BOTTOM=40;// CSS px: the space around a floating sheet, its corners
function sheetSafeTop(){return parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop)||0}// the phone's status bar (styles.css)
function sheetSpring(from,to,v,step,done){// v: px per ms. A critically damped spring: it starts at the finger's speed and never overshoots a drag's end by much
 const w=.0145,a=from-to,b=v+w*a,t0=performance.now();let raf=0;
 const tick=()=>{const t=performance.now()-t0,x=(a+b*t)*Math.exp(-w*t);if(t>150&&Math.abs(x)<.5||t>700){step(to);done();return}step(to+x);raf=requestAnimationFrame(tick)};
 raf=requestAnimationFrame(tick);return ()=>cancelAnimationFrame(raf);
}
// card: the sheet. o: list (the part that scrolls), head (what a mouse can drag), on() (it is a sheet now, and open), part(h, avail)
// (how tall it may be while it floats), full(avail) (fully open), kb() (the phone's keyboard under it), fixed (always as tall as
// part, whatever is in it), busy() (another gesture has the touch), skip (its parts with gestures of their own), close().
function makeSheet(card,o){
 const Z=()=>window.__uiZoom||1,screenH=()=>innerHeight/Z(),list=o.list,kb=()=>o.kb?.()||0;
 const avail=()=>{const top=sheetSafeTop();return screenH()-kb()-(top?top+4:10)};
 const fullH=()=>Math.round(o.full?o.full(avail()):avail()),partH=()=>Math.round(kb()?avail():Math.min(o.part(screenH(),avail()),fullH()));
 let at='part',moving=false,F=0,M=0,s=0,stopSpring=null,d=null,draggedAt=-1e4;// s: how much of it shows, from its top to the screen's bottom
 const opens=()=>at==='full'||!kb()&&screenH()>=(o.fixed?0:500)&&(o.fixed||list.scrollHeight>list.clientHeight+1);// there is more to show than fits while it floats
 const edge=document.createElement('i');edge.className='sheet-edge';edge.setAttribute('aria-hidden','true');card.append(edge);// a thin line around the shape
 const shape=(k,below)=>{// k: 1 floating, 0 filling the screen
  const g=(SHEET_GAP*k).toFixed(2)+'px',b=(below+SHEET_GAP*k).toFixed(2)+'px',r=(SHEET_BOTTOM*k).toFixed(2)+'px',round=SHEET_TOP+'px '+SHEET_TOP+'px '+r+' '+r,at='0px '+g+' '+b+' '+g;
  card.style.clipPath='inset('+at+' round '+round+')';edge.style.inset=at;edge.style.borderRadius=round;
 };
 const still=()=>{stopSpring?.();stopSpring=null};
 // resting: its own height, nothing pushed down
 function rest(){
  still();d=null;moving=false;card.classList.remove('sheet-moving');card.classList.toggle('expanded',at==='full');
  card.style.transition='none';card.style.transform='';
  if(at==='full'){card.style.height=fullH()+'px';card.style.maxHeight='none';shape(0,0)}
  else{card.style.height=o.fixed?partH()+'px':'';card.style.maxHeight=partH()+'px';shape(1,0)}
  void card.offsetHeight;card.style.transition='';
 }
 function clear(){still();edge.style.inset=edge.style.borderRadius='';d=null;moving=false;at='part';card.classList.remove('sheet-moving','expanded');for(const k of ['height','maxHeight','clipPath','transform','transition'])card.style[k]=''}
 function place(v){
  s=v;const y=F-v,k=F>M?Math.min(1,Math.max(0,y/(F-M))):1;
  card.style.transform='translateY('+y.toFixed(2)+'px)';shape(k,Math.max(0,Math.min(y,F-M)));
 }
 function start(){
  still();if(moving)return;
  const h=card.offsetHeight,y=new DOMMatrix(getComputedStyle(card).transform).m42,more=opens();// caught on its way, it goes on from where it is
  F=more?fullH():h;M=more?Math.min(partH(),F):h;moving=true;
  card.classList.add('sheet-moving');card.style.transition='none';
  if(more){card.style.height=F+'px';card.style.maxHeight='none'}
  place(h-y);
 }
 function snap(full,v=0){
  start();at=full&&F>M?'full':'part';card.classList.toggle('expanded',at==='full');
  const to=at==='full'?F:M;if(reducedMotion()||Math.abs(to-s)<.5){rest();return}
  stopSpring=sheetSpring(s,to,v,place,rest);
 }
 // closing: from where it is, it slides out as it is (the sheet's own transition, styles.css)
 function leave(){still();d=null;moving=false;card.classList.remove('sheet-moving');card.style.transition='';card.style.transform=''}

 // d: {id, x, y, list, mode, moved, own, s0, at}. mode: null until the first move, then 'sheet', 'scroll' (the list's own) or 'none'.
 // own: the drag began by scrolling the list, whose own scrolling is still on underneath
 const begin=(x,y,inList,id)=>{d={id,x,y,list:inList,mode:null,moved:false,own:false,s0:0,at:[[performance.now(),y]]}};
 function decide(dx,dy){// at the first move: phones decide then whether anything scrolls
  if(Math.abs(dx)>Math.abs(dy))return 'none';if(!d.list)return 'sheet';
  if(dy>0)return list.scrollTop<=0?'sheet':'scroll';
  return at!=='full'&&opens()||list.scrollHeight<=list.clientHeight+1?'sheet':'scroll';
 }
 function move(x,y){// true: the sheet has this move
  const dx=x-d.x,dy=y-d.y,last=d.at.at(-1)[1];d.at.push([performance.now(),y]);if(d.at.length>8)d.at.shift();
  if(!d.mode){if(!dx&&!dy)return false;d.mode=decide(dx,dy)}
  if(d.mode==='scroll'&&y>last&&list.scrollTop<=0){d.mode='sheet';d.own=true;d.y=last}
  if(d.mode!=='sheet')return false;
  if(!d.moved){if(!d.own){if(Math.abs(y-d.y)<6)return true;d.y=y}d.moved=true;d.scroll=list.scrollTop;start();d.s0=s}
  const v=d.s0-(y-d.y);place(Math.min(F,v));
  // pulled up past its full height: the list scrolls on, and back again before the sheet comes down
  if(d.own&&v>=F){d.mode='scroll';d.moved=false}else if(d.list)list.scrollTop=d.own?0:d.scroll+Math.max(0,v-F);
  return true;
 }
 function end(){
  const g=d;d=null;if(!g||!moving||!g.moved&&!g.own)return;
  if(!g.moved){snap(at==='full');return}
  draggedAt=performance.now();const [t1,y1]=g.at.at(-1),[t0,y0]=g.at.find(a=>t1-a[0]<=100),v=draggedAt-t1>80||t1<=t0?0:(y1-y0)/(t1-t0);// its last 100 ms, down is positive
  const aim=s-v*200,down=M-s;// aim: where the flick would carry it
  if(down>90||down>0&&v>.35||aim<M-120)o.close();else snap(F>M&&aim>(M+F)/2,-v);
 }
 card.addEventListener('touchstart',e=>{if(e.touches.length>1){end();return}d=null;if(!o.on()||o.skip&&e.target.closest(o.skip))return;const p=e.touches[0];begin(p.clientX/Z(),p.clientY/Z(),list.contains(e.target))},{passive:true});
 card.addEventListener('touchmove',e=>{
  if(o.busy?.())d=null;if(!d)return;if(e.touches.length>1){end();return}
  const p=e.touches[0];if(move(p.clientX/Z(),p.clientY/Z())&&e.cancelable)e.preventDefault();// the sheet moves, not the page behind it
 },{passive:false});
 card.addEventListener('touchend',end,{passive:true});card.addEventListener('touchcancel',end,{passive:true});
 card.addEventListener('pointerdown',e=>{
  if(e.pointerType==='touch'||e.button>0||d||!o.on()||!e.target.closest(o.head)||e.target.closest(':is(button,input):not(.modes-handle)'))return;
  begin(e.clientX/Z(),e.clientY/Z(),false,e.pointerId);d.mode='sheet';try{card.setPointerCapture(e.pointerId)}catch{}
 });
 card.addEventListener('pointermove',e=>{if(d&&e.pointerId===d.id){move(e.clientX/Z(),e.clientY/Z());e.preventDefault()}});
 for(const k of ['pointerup','pointercancel'])card.addEventListener(k,e=>{if(d&&e.pointerId===d.id)end()});
 // a drag is not a press: what it started on is not used
 card.addEventListener('click',e=>{if(performance.now()-draggedAt<400){e.preventDefault();e.stopPropagation()}},true);
 list.addEventListener('scroll',()=>card.classList.toggle('sheet-scrolled',list.scrollTop>1),{passive:true});
 return {
  // show: puts the class that slides it in (styles.css). Opened again while it slides out, it turns back from where it is
  open(show){
   if(!o.on()){clear();void card.offsetHeight;show();return}
   const y=new DOMMatrix(getComputedStyle(card).transform).m42,h=card.offsetHeight;at='part';rest();
   if(y>0&&y<h-1){card.style.transition='none';card.style.transform='translateY('+y+'px)';void card.offsetHeight;card.style.transition=''}
   show();card.style.transform='';
  },
  fit(){if(!o.on())clear();else if(!d&&!moving){if(at==='full'&&kb())at='part';rest()}},// the screen, the keyboard or the language changed
  snap,leave,get full(){return at==='full'},get held(){return !!d}
 };
}
let historySheet=null,modesCard=null,howCard=null;// set up in setupHistoryGestures (history.js) and setupModes (modes.js)
addEventListener('resize',()=>{for(const x of [historySheet,modesCard,howCard])x?.fit()});
