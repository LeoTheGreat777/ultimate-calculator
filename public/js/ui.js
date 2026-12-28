// The app around the modes: language, switching modes (tabs), the explanation dialog, holding keys,
// and installing on a phone. Themes are in theme.js.
function showHow(){if(mode==='units')howData=unitsHow();if(!howData)return;$('#howTitle').textContent=t('how');$('#howContent').innerHTML=howHtml(howData);openHow()}
// The ? dialog opens and closes with History's movement (.open, styles.css): on phones a sheet from the bottom (modesSheet),
// elsewhere it rises into the middle. kind: help-open (Tips) or fn-open (Functions), for their own sizes.
const HOW_KINDS=['help-open','help-wide','fn-open'];
function openHow(kind){
 const m=$('#howModal');clearTimeout(closeHow.t);m.classList.remove('leaving','hidden',...HOW_KINDS);if(kind)m.classList.add(kind);
 howCard.open(()=>m.classList.add('open'));
}
// Closed at once for the rest of the app (.hidden); .leaving keeps it drawn, at the size it has, until it has slid away.
function closeHow(){
 const m=$('#howModal');if(m.classList.contains('hidden'))return;
 if(m.contains(document.activeElement))document.activeElement.blur();
 howCard.leave();m.classList.remove('open');m.classList.add('hidden');
 m.classList.add('leaving');clearTimeout(closeHow.t);closeHow.t=setTimeout(()=>m.classList.remove('leaving',...HOW_KINDS),reducedMotion()?250:430);
}
function modeIcon(m){return ICONS[m]||''}
function renderTool(){
 const calc=mode==='calc';
 if(!calc){$('#resultAlt')?.remove();const r=$('#result');if(r)delete r.dataset.ghost;$('#calculatorDisplay')?.classList.remove('has-alt')}// the polar line is the Calculator's
 renderDateBar();// the Working days chip shows only in Dates: every tab change hides or shows it
 const card=$('#calculatorCard');
 card.classList.toggle('mobile-tool',!calc&&isMobileDevice()&&mode!=='units'&&mode!=='graph');
 document.body.classList.toggle('mobile-tool-on',card.classList.contains('mobile-tool'));
 card.classList.remove('unit-keypad-open');
 // Graph mode (charts.js) builds its own display and keypad.
 card.classList.toggle('graph-mode',mode==='graph');
 document.body.classList.toggle('graph-on',mode==='graph');
 if(mode==='graph'){
   card.classList.remove('tool-mode');
   $('#toolPanel').classList.add('hidden');
   $('#calculatorDisplay').classList.remove('hidden');
   renderGraphMode();
   fitLayout();
   return;
 }
 if(mode==='units'){
   $('#calculatorCard').classList.add('tool-mode');
   $('#toolPanel').classList.add('hidden');
   $('#calculatorDisplay').classList.remove('hidden');
   renderUnitsDisplay();
   renderCalcKeypad();
   fitLayout();
   return;
 }
 restoreCalculatorDisplay();
 $('#calculatorCard').classList.toggle('tool-mode',!calc);
 $('#toolPanel').classList.toggle('hidden',calc);
 $('#calculatorDisplay').classList.toggle('tool-display',!calc);
 $('#calculatorDisplay').classList.remove('hidden');
 if(calc){
   renderCalcKeypad();
   render();
   fitLayout();
   return;
 }
 let html='';
 if(mode==='fuel')html='<div class="tool-grid kind-grid" style="--f:3">'+field('fuelD',T[lang].fuelD)+field('fuelC',T[lang].fuelC)+field('fuelP',T[lang].fuelP)+'</div>';
 if(mode==='vat')html='<div class="tool-grid">'+field('amount',T[lang].amount)+field('vatRate',T[lang].vatRate)+'</div>'+toggleHtml('vat');
 // Percent, Interest, Dates, Energy…: the switch goes above the fields, since it decides which fields there are
 if(KIND_FIELDS[mode])html=kindPanelHtml();
 if(mode==='stats')html=statsPanelHtml();
 if(mode==='prog')html=progPanelHtml();// Programmer (prog.js): the number in four bases// Statistics (stats.js): one field, the list of numbers, the details

 closeCalendar();
 $('#toolPanel').innerHTML=html;
 $$('#toolPanel input[data-tool-input]').forEach(i=>fitDisplayText(i,11));
 setActiveToolInput($('#toolPanel input[data-tool-input]'));
 renderToggles();
 if(mode==='compare')renderCmpDetails([],[],null);
 if(mode==='net')renderNetDetails(null);// its cells take room: in place before fitting the layout
 if(mode==='stats'){renderStatList();renderStatDetails(null)}
 renderToolKeypad();setActiveToolInput(toolActiveInput);// again, now that the keypad is there
 fitLayout();


}
function setMode(next){
 if(mode==='calc')calcHowData=howData;mode=next;howData=next==='calc'?calcHowData:null;toolResult=null;
 if(next==='calc')refreshCalcHow();
 // A tool starts empty (resetModeInput cleared it on the way out), with its defaults: VAT rate, tip rate and people.
 fillToolDefaults(next);
 if(next==='units'){unitActiveInput=unitSource;unitReplaceOnNextKey=true;window._unitCategory=window._unitCategory||'length';}
 renderTool();
 if(next!=='calc'&&next!=='graph'){runActiveTool();if(next!=='units')renderToolDisplay()}
 syncModeTabs();
}
// The modes, one tap each: a strip of tabs at the top of the card (scrolls sideways when they don't all fit). It shows
// the pinned modes and the one on screen (stripModes, modes.js); every mode is in the ⊞ sheet.
const MODE_LABELS=['calc','units','currency','graph','vat','pct','compare','loan','hours','dates','fuel','energy','net','transfer','prog','numbers','equation','stats'];
function renderModeTabs(){
 const track=$('#modeTabs .mode-tabs-track');if(!track)return;
 const pins=typeof pinnedModes!=='undefined'?pinnedModes:MODE_LABELS;
 const pill=tabPillEl(track);// kept, so it slides on from where it is
 track.innerHTML=(pill?'':'<span class="tabs-pill" aria-hidden="true"></span>')+stripModes().map(m=>'<button class="mode-tab" role="tab" type="button" data-mode="'+m+'" aria-label="'+esc(modeText(m))+'" title="'+esc(modeText(m))+'"><span class="mode-tab-icon" aria-hidden="true">'+modeIcon(m)+'</span><span class="mode-tab-label">'+esc(modeText(m))+'</span></button>').join('');
 if(pill)track.prepend(pill);
 track.querySelectorAll('.mode-tab').forEach(b=>b.classList.toggle('unpinned',!pins.includes(b.dataset.mode)));
 tabsDrawn=true;syncModeTabs(true);tabsDrawn=false;
}
// Highlight the current tab and bring it into view.
function syncModeTabs(instant){
 const track=$('#modeTabs .mode-tabs-track');if(!track)return;
 // the mode on screen joins the strip while it isn't pinned (and leaves it after)
 // (not while the pill is held: the tabs stay put under the finger, and the strip changes once it lets go)
 const tabsNow=[...track.querySelectorAll('.mode-tab')].map(b=>b.dataset.mode);
 if(!tabsNow.length||tabsNow.join()!==stripModes().join()&&!(pillHeld&&tabsNow.includes(currentTab()))){renderModeTabs();return}
 // a resize in the middle of a slide (iOS sends them while its bars move) measures the tabs where they end up
 if(instant)track.querySelectorAll('.mode-tab,.mode-tab-label').forEach(e=>e.getAnimations().forEach(a=>a.finish()));
 const before=instant?null:tabsBefore(track);
 // when the tabs don't all fit, the ones not on screen show only their icon (their name is in aria-label and title)
 const nav=$('#modeTabs');nav.classList.remove('icons');track.querySelectorAll('.mode-tab-label').forEach(l=>l.style.fontSize='');
 if(track.scrollWidth>track.clientWidth+1){
  nav.classList.add('icons');
  // still a little too wide (a long Greek name, a wide font): the name on screen gets a bit smaller first
  const lab=track.querySelector('.mode-tab[data-mode="'+currentTab()+'"] .mode-tab-label');
  for(let px=12.5;lab&&px>=11&&track.scrollWidth>track.clientWidth+1;px-=.5)lab.style.fontSize=px+'px';
 }
 let active=null;
 track.querySelectorAll('.mode-tab').forEach(b=>{const on=b.dataset.mode===currentTab();b.classList.toggle('active',on);b.setAttribute('aria-selected',String(on));b.tabIndex=on?0:-1;if(on)active=b});
 if(active){
  const pad=24,left=Math.min(Math.max(track.scrollLeft,active.offsetLeft+active.offsetWidth-track.clientWidth+pad),active.offsetLeft-pad);
  track.scrollTo({left:Math.max(0,left),behavior:instant||reducedMotion()?'auto':'smooth'});
 }
 syncTabEdges();
 pillChecks=0;syncTabPill(active,instant&&!tabsDrawn);
 tabsSlide(before);
}
// When only the tab on screen shows its name (a phone), a press moves the room for that name: the old tab's folds away and the
// new one's unfolds as the pill slides, at the pill's pace and curve (styles.css), so the tabs glide instead of jumping. The
// name itself is on the pill (setPillFace), so nothing of it shows in the tabs while they move. tabsBefore
// notes each tab as it is now (mid-way, if a slide is still running) and stops the slide; tabsSlide, once the tabs are
// laid out the new way, runs each change from there.
const TAB_SLIDE={duration:240,easing:'cubic-bezier(.32,.72,0,1)'};
function tabsBefore(track){
 if(reducedMotion()||!Element.prototype.animate)return null;
 const list=[...track.querySelectorAll('.mode-tab')].map(b=>{const l=b.querySelector('.mode-tab-label'),shown=!!l.offsetParent,ls=getComputedStyle(l);
  return {b,l,w:shown?l.offsetWidth:0,ml:shown?ls.marginLeft:null,pad:getComputedStyle(b).paddingLeft}});
 list.forEach(o=>{o.b.getAnimations().forEach(a=>a.cancel());o.l.getAnimations().forEach(a=>a.cancel());tabLabelPlain(o.l)});
 return list;
}
function tabLabelPlain(l){l.style.display=l.style.minWidth=l.style.opacity=''}
function tabsSlide(list){
 if(!list)return;let moved=false;
 for(const o of list){
  const {b,l}=o,shown=!!l.offsetParent,bs=getComputedStyle(b),gap=(parseFloat(bs.columnGap)||0)+'px';
  l.style.display='flex';const w=shown?l.offsetWidth:0;// measured as a flex box too, so the end matches
  if(Math.abs(w-o.w)>.5){
   l.style.minWidth='0';l.style.opacity='0';
   const a=l.animate([{maxWidth:o.w+'px',marginLeft:o.ml??'-'+gap},{maxWidth:w+'px',marginLeft:shown?'0px':'-'+gap}],TAB_SLIDE);
   a.onfinish=()=>tabLabelPlain(l);moved=true;
  }else tabLabelPlain(l);
  if(o.pad!==bs.paddingLeft)moved=!!b.animate([{paddingLeft:o.pad,paddingRight:o.pad},{paddingLeft:bs.paddingLeft,paddingRight:bs.paddingRight}],TAB_SLIDE);
 }
 if(moved)pillCheck();
}
// One pill marks the tab on screen and slides to it (.tabs-pill, the track's first child, placed by its own transform and
// width: a real element, as iPhone didn't always redraw a ::before placed by custom properties). It slides too when the
// tabs were drawn again (another language, a mode that joins the bar); a resize moves it at once.
// The pill carries the icon and the name of the mode on screen (.pill-face), and its tab only keeps the room for them: they
// are never cut at the pill's edge or left dark on the bar while it moves.
let tabsDrawn=false,tabPill=null,tabPillWatch=null,tabPillTab=null,pillHeld=false,pillChecks=0,pillRoom=0;
function tabPillEl(track){return track?.querySelector('.tabs-pill')}
function setPill(p,x,w){p.style.transform='translateX('+x+'px)';p.style.width=w+'px'}
// Another mode: the new face fades in over the old one, inside the pill. The same mode (another language, a smaller name): changed in place.
function setPillFace(p,tab,instant){
 const m=tab.dataset.mode,l=tab.querySelector('.mode-tab-label'),html=tab.querySelector('.mode-tab-icon').outerHTML+'<span class="pill-name" style="font-size:'+(l.style.fontSize||'')+'">'+esc(l.textContent)+'</span>';
 const old=[...p.children],now=old.at(-1);if(now?.dataset.mode===m){if(now.dataset.html!==html){now.innerHTML=html;now.dataset.html=html}return}
 const f=document.createElement('span');f.className='pill-face';f.dataset.mode=m;f.dataset.html=html;f.innerHTML=html;p.append(f);
 if(instant||!now||reducedMotion()||!f.animate){old.forEach(o=>o.remove());return}
 old.forEach(o=>{const a=o.animate([{opacity:getComputedStyle(o).opacity},{opacity:0}],{duration:90,easing:'ease-out',fill:'forwards'});a.onfinish=()=>o.remove()});
 f.animate([{opacity:0,transform:'scale(.92)'},{opacity:1,transform:'none'}],{duration:180,delay:70,easing:'ease-out',fill:'backwards'});
}
function syncTabPill(active,instant){
 const track=$('#modeTabs .mode-tabs-track'),p=tabPillEl(track);if(!p||!active)return;
 pillRoom=active.offsetWidth;setPillFace(p,active,instant);if(pillHeld)return;// a held pill is under the finger (setupPillDrag)
 const now=instant||tabPill===null||reducedMotion();
 if(now)track.classList.add('pill-now');
 setPill(p,active.offsetLeft,active.offsetWidth);
 if(now){void getComputedStyle(p).transform;track.classList.remove('pill-now')}
 tabPill=active.offsetLeft+'|'+active.offsetWidth;
 pillCheck();
 // a tab that changes size later (the font arrives, its name gets smaller) takes the pill along; not while the names
 // slide (the pill is already on its way to where its tab ends up, and pillCheck looks once they stop)
 if(window.ResizeObserver&&tabPillTab!==active){tabPillWatch?.disconnect();tabPillTab=active;
  tabPillWatch=new ResizeObserver(()=>{if(pillHeld||tabsMoving().length)return;const a=$('#modeTabs .mode-tab.active');if(a&&a.offsetLeft+'|'+a.offsetWidth!==tabPill)syncTabPill(a,true)});tabPillWatch.observe(active)}
}
// the slides running in the bar: the names folding and unfolding, and the pill's own
function tabsMoving(){return [...document.querySelectorAll('#modeTabs .mode-tab,#modeTabs .mode-tab-label,#modeTabs .tabs-pill')].flatMap(e=>e.getAnimations())}
// Once everything in the bar has stopped moving, the pill is checked where it is drawn: not covering the tab on screen
// (a slow phone drew the slide's first frame late, a resize came in the middle), it goes there, sliding the first time
// and at once if it is still off after that.
let pillCheckT=0;
function pillCheck(){clearTimeout(pillCheckT);pillCheckT=setTimeout(pillVerify,0)}
function pillVerify(){
 const track=$('#modeTabs .mode-tabs-track'),p=tabPillEl(track),a=track?.querySelector('.mode-tab.active');if(!p||!a||pillHeld)return;
 const run=tabsMoving();
 if(run.length){Promise.all(run.map(x=>x.finished.catch(()=>{}))).then(pillCheck);return}
 const r=p.getBoundingClientRect(),q=a.getBoundingClientRect(),z=window.__uiZoom||1;
 if(Math.abs(r.left-q.left)<=1.5*z&&Math.abs(r.width-q.width)<=1.5*z||pillChecks>=2)return;
 syncTabPill(a,pillChecks++>0);
}
// soft edges show that there are more tabs to scroll to
function syncTabEdges(){
 const nav=$('#modeTabs'),track=$('#modeTabs .mode-tabs-track');if(!track)return;
 const start=track.scrollLeft<=2,end=track.scrollLeft+track.clientWidth>=track.scrollWidth-2;
 track.classList.toggle('at-start',start);track.classList.toggle('at-end',end);
 nav.classList.toggle('at-start',start);nav.classList.toggle('at-end',end);nav.classList.toggle('all-fit',start&&end);
 // the slim bar under the tabs: as wide as the part in view, where the view is. Pulled past an end (the bounce of a
 // touch screen), the thumb stays at that end and gets shorter, like a phone's own scroll bars.
 const bar=nav.querySelector('.tabs-scrollbar'),thumb=bar?.querySelector('span');if(!thumb||start&&end)return;
 // tabsPull: how far a finger pulls past an end (Android stretches instead of moving the tabs, so it's measured here)
 const max=track.scrollWidth-track.clientWidth,x=track.scrollLeft,over=Math.max(x<0?-x:x>max?x-max:0,tabsPull);
 const room=bar.clientWidth,w=Math.max(10,Math.max(32,room*track.clientWidth/track.scrollWidth)-over*1.6);
 thumb.style.width=w+'px';thumb.style.transform='translateX('+(room-w)*Math.min(1,Math.max(0,x/Math.max(1,max)))+'px)';
}
// The bar can be grabbed, with a mouse or a finger: drag the thumb, or press the bar elsewhere to jump there.
// With a mouse the tabs themselves can be dragged sideways too. On a phone the tabs bounce past their ends (the
// phone's own overscroll) and the thumb shrinks against that end while they do.
// Dragging the pill: press the tab on screen and slide sideways, with a finger or a mouse. The pill follows the pointer
// one to one from the first pixel, as wide as its own name needs (pushed past the first or last tab or the edge of the view it
// stays against it, whole and round, and gets a little smaller from its free side, like a rubber band), and as soon as its middle
// is nearer another tab, that tab's mode opens (switchMode): the pill takes its name and width while the finger moves on. It is redrawn every
// frame while held (pillHeld; the tabs move as names fold), and the strip keeps its tabs until it lets go. Letting go, it
// settles with a small spring (.pill-snap) on the tab on screen. Under 6px it is a tap; more up or down than sideways
// springs back and changes nothing. The tab on screen has touch-action:none (styles.css) and touchmoves are cancelled
// while held, so the strip doesn't scroll under the finger. Every way a press can end lets go.
function setupPillDrag(){
 const nav=$('#modeTabs'),track=nav?.querySelector('.mode-tabs-track');if(!track)return;
 let d=null,suppress=false,snapT=0;const Z=()=>window.__uiZoom||1;
 const mid=t=>t.offsetLeft+t.offsetWidth/2;
 const place=()=>{
  const tabs=[...track.querySelectorAll('.mode-tab')];if(!tabs.length)return;const first=mid(tabs[0]),last=mid(tabs[tabs.length-1]);
  let c=d.mid+(d.cx-d.x)/Z()+track.scrollLeft-d.sl;// under the finger, also when the strip scrolls to a new tab
  let i=0;while(i<tabs.length-2&&mid(tabs[i+1])<c)i++;
  const a=tabs[i],b=tabs[i+1]||a,k=b===a?0:Math.min(1,Math.max(0,(c-mid(a))/(mid(b)-mid(a))));
  // its width goes to the one its name needs (pillRoom), softly, at the same pace on every screen
  const now=performance.now(),w=d.w+=(pillRoom-d.w)*(reducedMotion()?1:1-Math.exp((d.t-now)/55));d.t=now;
  // pushed against an end (the first or last tab, or the edge of the view, inside its fade), the pill stays against it, whole and
  // round, and gets smaller from its free side only, less and less the further it is pushed: a rubber band
  const lt=tabs[tabs.length-1],fade=18,
   wl=Math.max(tabs[0].offsetLeft,track.scrollLeft+(track.classList.contains('at-start')?0:fade)),
   wr=Math.min(lt.offsetLeft+lt.offsetWidth,track.scrollLeft+track.clientWidth-(track.classList.contains('at-end')?0:fade)),
   over=Math.max(wl-(c-w/2),(c+w/2)-wr,0),most=Math.min(18,w*.3),s=most*(1-Math.exp(-over*.6/most));
  const x=over<=0?c-w/2:wl-(c-w/2)>0?wl:wr-w+s;
  setPill(tabPillEl(track),x,w-s);
  const near=c<=first?tabs[0]:c>=last?tabs[tabs.length-1]:k<.5?a:b;
  if(d.on&&near.dataset.mode!==currentTab())switchMode(near.dataset.mode);
 };
 const frame=()=>{if(!d)return;place();d.raf=requestAnimationFrame(frame)};
 track.addEventListener('pointerdown',e=>{
  if(e.button>0||d)return;const t=e.target.closest?.('.mode-tab.active');if(!t)return;
  // the pill's middle starts where it is now (a slide may still be on its way)
  const cs=getComputedStyle(tabPillEl(track)),px=new DOMMatrixReadOnly(cs.transform).m41,pw=parseFloat(cs.width)||t.offsetWidth;
  d={id:e.pointerId,x:e.clientX,y:e.clientY,cx:e.clientX,mid:px+pw/2,w:pw,t:performance.now(),sl:track.scrollLeft,on:false};
  try{track.setPointerCapture(e.pointerId)}catch{}
  pillHeld=true;track.classList.remove('pill-snap');track.classList.add('pill-now');nav.classList.add('pill-drag');frame();
 });
 track.addEventListener('pointermove',e=>{
  if(!d||e.pointerId!==d.id)return;d.cx=e.clientX;
  const dx=Math.abs(e.clientX-d.x)/Z(),dy=Math.abs(e.clientY-d.y)/Z();
  if(!d.on&&(dx>=6||dy>=6)){if(dy>dx){end(e,false);return}d.on=true}// past 6px it is a drag, not a tap
 });
 track.addEventListener('touchmove',e=>{if(d)e.preventDefault()},{passive:false});
 function end(e){
  if(!d||e.pointerId!==undefined&&e.pointerId!==d.id)return;const was=d;d=null;cancelAnimationFrame(was.raf);
  pillHeld=false;nav.classList.remove('pill-drag');track.classList.remove('pill-now');
  if(was.on){suppress=true;setTimeout(()=>suppress=false,0)}// the click that ends a drag is not a tap
  if(!reducedMotion()){track.classList.add('pill-snap');clearTimeout(snapT);snapT=setTimeout(()=>track.classList.remove('pill-snap'),400)}
  syncModeTabs();// the strip as it should be now, the pill springing onto the tab on screen
 }
 track.addEventListener('pointerup',end);track.addEventListener('pointercancel',end);
 track.addEventListener('lostpointercapture',e=>{if(e.target===track)end(e)});// not the tab's (a finger's press starts captured by it)
 addEventListener('pointerup',end,true);addEventListener('pointercancel',end,true);
 addEventListener('touchend',e=>{if(d&&!e.touches.length)end({pointerId:d.id})},true);addEventListener('touchcancel',e=>{if(d)end({pointerId:d.id})},true);
 track.addEventListener('click',e=>{if(suppress){e.stopPropagation();e.preventDefault()}},true);
}
let tabsPull=0;
function setupTabsBar(){
 const nav=$('#modeTabs'),bar=nav?.querySelector('.tabs-scrollbar'),track=nav?.querySelector('.mode-tabs-track');if(!bar||!track)return;
 let drag=null,touch=null,grab=null,suppress=false;
 // a finger pulling past an end
 track.addEventListener('touchstart',e=>{if(e.target.closest?.('.mode-tab.active')){touch=null;return}const t=e.touches[0];touch={x:t.clientX,left:track.scrollLeft};nav.classList.remove('bar-release')},{passive:true});
 track.addEventListener('touchmove',e=>{
  if(!touch)return;const dx=(e.touches[0].clientX-touch.x)/(window.__uiZoom||1),m=track.scrollWidth-track.clientWidth;
  const pull=track.scrollLeft<=1&&dx>0?dx-touch.left:track.scrollLeft>=m-1&&dx<0?-dx-(m-touch.left):0;
  tabsPull=Math.max(0,pull)*.6;syncTabEdges();flashTabsBar();
 },{passive:true});
 const letGo=()=>{touch=null;if(!tabsPull)return;tabsPull=0;nav.classList.add('bar-release');syncTabEdges();setTimeout(()=>nav.classList.remove('bar-release'),400)};
 track.addEventListener('touchend',letGo);track.addEventListener('touchcancel',letGo);
 // dragging the tabs with a mouse (a click that doesn't move still picks the tab)
 track.addEventListener('pointerdown',e=>{if(e.pointerType!=='mouse'||e.button>0||nav.classList.contains('all-fit')||e.target.closest?.('.mode-tab.active'))return;// the tab on screen drags the pill (setupPillDrag)
 grab={id:e.pointerId,x:e.clientX,left:track.scrollLeft,moved:false}});
 track.addEventListener('pointermove',e=>{
  if(!grab||e.pointerId!==grab.id)return;const dx=e.clientX-grab.x;
  if(!grab.moved&&Math.abs(dx)<5)return;
  if(!grab.moved){grab.moved=true;track.setPointerCapture?.(e.pointerId);nav.classList.add('tabs-grab')}
  track.scrollLeft=grab.left-dx/(window.__uiZoom||1);
 });
 const drop=e=>{if(!grab||e.pointerId!==grab.id)return;if(grab.moved){suppress=true;setTimeout(()=>suppress=false,0)}grab=null;nav.classList.remove('tabs-grab')};
 track.addEventListener('pointerup',drop);track.addEventListener('pointercancel',drop);
 track.addEventListener('click',e=>{if(suppress){e.stopPropagation();e.preventDefault()}},true);
 const Z=()=>window.__uiZoom||1,max=()=>track.scrollWidth-track.clientWidth;
 const thumbW=()=>bar.querySelector('span').getBoundingClientRect().width/Z();
 const moveTo=clientX=>{const r=bar.getBoundingClientRect(),room=r.width/Z()-thumbW();track.scrollLeft=Math.min(max(),Math.max(0,(clientX/Z()-r.left/Z()-drag.grab)/Math.max(1,room)*max()))};
 bar.addEventListener('pointerdown',e=>{
  if(nav.classList.contains('all-fit')||e.button>0)return;
  e.preventDefault();e.stopPropagation();
  const t=bar.querySelector('span').getBoundingClientRect(),on=e.clientX>=t.left-6&&e.clientX<=t.right+6;
  drag={id:e.pointerId,grab:on?(e.clientX-t.left)/Z():thumbW()/2};
  bar.setPointerCapture?.(e.pointerId);nav.classList.add('bar-drag','show-bar');clearTimeout(tabsBarTimer);
  if(!on)moveTo(e.clientX);
 });
 bar.addEventListener('pointermove',e=>{if(drag&&e.pointerId===drag.id){e.preventDefault();moveTo(e.clientX)}});
 const end=e=>{if(!drag||e.pointerId!==drag.id)return;drag=null;nav.classList.remove('bar-drag');flashTabsBar(900)};
 bar.addEventListener('pointerup',end);bar.addEventListener('pointercancel',end);
}
// The bar shows while the tabs move (and for a moment when the app opens, to say there are more), then fades away.
let tabsBarTimer=0;
function flashTabsBar(ms=1200){const nav=$('#modeTabs');if(!nav||nav.classList.contains('all-fit'))return;nav.classList.add('show-bar');clearTimeout(tabsBarTimer);tabsBarTimer=setTimeout(()=>nav.classList.remove('show-bar'),ms)}
// Choosing a mode. Calculator -> Units moves the calculator's number into Units (into the value you last typed in
// there) and the calculator starts fresh; nothing comes back the other way (Units does its own math).
function switchMode(next){
 if(next===currentTab()){syncModeTabs();return}
 recordModeHistory();// the mode you leave keeps its result in its own History
 // Currency is the Units mode showing currencies: the tab sets unitView, the mode is 'units'
 const tab=next;next=tab==='currency'?'units':tab;
 if(mode==='calc'&&next==='units'){
  const v=calcNumberForUnits();
  if(v!==null){
   const side=unitSource==='to'?'to':'from';
   unitExpressions={from:'',to:''};unitExpressions[side]=v;unitSource=unitActiveInput=side;unitSourceTyped=false;
   clearAll();
  }
 }
 resetModeInput(mode);
 if(next==='units')unitView=tab==='currency'?'currency':'units';
 setMode(next);
 if(tab==='currency')refreshRates();
}
// Changing mode starts the one you leave over: the numbers typed and the results go, so a tab is a quick way to clear.
// Graph goes back to its example function. Choices stay (units picked, VAT add/remove, Percent's kind, Deg/Rad, f(x)),
// and so does History. Calculator -> Units moves the number across first (switchMode).
function resetModeInput(m){
 if(m==='calc'){clearAll();return}
 if(m==='graph'){graph=graphDefault();graphTrace=null;return}
 if(m==='units'){unitError='';unitExpressions={from:'0',to:'0'};unitSourceTyped=false;unitReplaceOnNextKey=true;unitActiveInput=unitSource;return}
 if(toolState[m]){toolState[m].inputs={};toolState[m].result=null}
}
// The calculator's current number: the result, or what is being typed (an unfinished calculation is worked out). null if none.
function calcNumberForUnits(){
 if(calcError)return null;
 try{
  let value;
  if(justCalculated&&lastResult)value=lastResult;
  else{
   let full=tidyParens(typedText());if(OP_END.test(full))full=full.slice(0,-1);
   if(!full)return null;
   const open=(full.match(/\(/g)||[]).length-(full.match(/\)/g)||[]).length;if(open>0)full+=')'.repeat(open);
   value=evalExpr(full);
  }
  return value?ratToDecimal(value,24):null;
 }catch{return null}
}
// Switch language in place, everything kept as it is (no page reload), with a short cross-fade where supported.
let langWanted=null;// the language asked for while the change is still on its way (pressed twice quickly: back to the first)
function setLanguage(next){
 langWanted=next;
 const run=()=>{
  if(langWanted===next)langWanted=null;
  try{localStorage.setItem('uc-lang',next)}catch{}
  if(!$('#howModal').classList.contains('hidden'))closeHow();
  applyLanguage();
  renderHistory();
 };
 if(document.startViewTransition&&!reducedMotion()){try{document.documentElement.classList.add('vt-lang');const vt=document.startViewTransition(run);vt.ready.catch(()=>{});// pressed again before it ended: skipped, not an error
  vt.finished.catch(()=>{}).finally(()=>document.documentElement.classList.remove('vt-lang'));return}catch{document.documentElement.classList.remove('vt-lang')}}
 run();
}
// The calculator's step-by-step explanation, in the current language.
function refreshCalcHow(){if(justCalculated&&lastExpression&&lastResult!==null){howData=explanationForExpression(lastExpression,lastResult)||howData;if(howData&&lastShown&&!howData.spaced)howData.formula=lastShown;calcHowData=howData}}
function applyLanguage(){
 lang=readLanguage();
 const savedInputs={};
 if(mode!=='calc'&&mode!=='units')$$('#toolPanel input[data-tool-input]').forEach(input=>savedInputs[input.id]=input.value);
 document.documentElement.lang=lang;
 $('#langButton').textContent=lang==='el'?'ΕΛ':'EN';
 {const l=lang==='el'?'Γλώσσα: Ελληνικά':'Language: English';$('#langButton').setAttribute('aria-label',l);$('#langButton').title=l}
 nameKeys();
 {const b=$('.preview-badge');if(b)b.textContent=lang==='el'?'Δοκιμαστική':'Preview';}
 $('#historyButtonText').textContent=t('history');
 $('#historyButton').setAttribute('aria-label',t('history'));$('#historyButton').title=t('history');
 $('#modeTabs')?.setAttribute('aria-label',lang==='el'?'Λειτουργίες':'Modes');
 renderModeTabs();
 {const b=$('#modesButton');if(b){b.setAttribute('aria-label',mText('title'));b.title=mText('title')}if(modesOpen())renderModesList()}
 $('#howTitle').textContent=t('how');
 $('#howButton')?.setAttribute('aria-label',t('how'));
 refreshSide(true);
 {const b=$('#unitHow');if(b){b.setAttribute('aria-label',t('how'));b.title=t('how')}}
 $('#historyPanel').setAttribute('aria-label',t('history'));
 $('#historyTitle').textContent=t('history');
 $('#clearHistory').textContent=t(historyClearConfirm?'confirmShort':'clear');
 $('#closeHow').setAttribute('aria-label',t('close'));
 $('#closeHistory').setAttribute('aria-label',t('close'));
 $('#historyChartButton')?.setAttribute('aria-label',t('chart'));
 $('#historyChartButton')?.setAttribute('title',t('chart'));
 $('#themeButton').setAttribute('aria-label',t('theme'));$('#themeButton').title=t('theme');if($('#themeMenu'))renderThemeMenu();renderThemeEditor();
 const hint=$('#hint');if(hint)hint.textContent=t('hint');
 syncInstallButton();
 syncHelpButton();
 const created=$('#createdBy');if(created)created.innerHTML=esc(t('created'))+' '+(AUTHORS[lang]||AUTHORS.en).map(n=>'<span class="author">'+esc(n)+'</span>').join(' &amp; ');
 if(mode==='calc')refreshCalcHow();
 renderTool();
 Object.entries(savedInputs).forEach(([id,value])=>{
   if(toolState[mode])toolState[mode].inputs[id]=value;
   const input=$('#'+id);if(input)input.value=value;
 });
 if(mode==='units'||TOOL_MODES.includes(mode))runActiveTool();
 else render();
 syncModeTabs();
 renderToggles();
}
// Holding ⌫, C or AC clears everything in every mode, as AC does (the defaults – VAT rate, /24, today – come back); in Graph
// every function, not only the one typed in. It happens while the key is still held, so it works on a phone too, where a
// long press may never end in a click.
function clearEverything(){if(mode==='calc')clearAll();else if(mode==='units')toolKeyInput('clear');else if(mode==='graph'){const was=undoState();recordModeHistory();graph.fns=[''];graph.active=0;graphChanged();offerUndo(was)}else clearToolFields()}
// Holding a key for half a second: ⌫, C and AC clear everything (C turns into AC while still held, like the iPhone's
// calculator), − changes the sign (±), + takes a minus off. A plain tap does the usual.
const HOLD_KEYS=[
 {sel:'[data-action="backspace"],[data-g="back"],[data-action="clear"],[data-action="clear-all"],[data-g="clear"]',run:()=>clearEverything()},
 {sel:'.key[data-value="-"]',when:()=>mode==='calc'||mode==='units',run:()=>{if(mode==='calc')negate();else toolKeyInput('negate')}},
 // a negative number back to positive; on a positive one + is only a plus, however long it is held
 {sel:'.key[data-value="+"]',when:()=>mode==='calc'?valueIsNegative():mode==='units'&&unitIsNegative(),run:()=>{if(mode==='calc')makePositive();else toolKeyInput('positive')}}
];
// Pressing a key: it lights up the moment it's touched, grows a little if held a moment (styles.css) and fades as it's
// let go (.pressed, the same with a mouse and a finger), and on a phone it ticks. Android: navigator.vibrate.
// iPhone has no vibrate for websites, but its own switch (<input type="checkbox" switch>, iOS 18+) ticks when toggled,
// and since iOS 26.5 only when a finger does it (a click made by a script stays silent). So on iPhone every key holds an
// invisible <label> over its whole face with a hidden switch inside (addKeyTicks): the tap lands on the label, the label
// passes it to its switch (the tick), and the same click goes on up to the keypad as a press of the key.
const IS_IOS=/iP(hone|od|ad)/.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);
function addKeyTicks(pad){
 for(const b of pad.querySelectorAll('button')){
  if(b.querySelector(':scope>.key-tick'))continue;
  const l=document.createElement('label'),i=document.createElement('input');
  l.className='key-tick';l.setAttribute('aria-hidden','true');i.type='checkbox';i.setAttribute('switch','');i.tabIndex=-1;
  i.addEventListener('click',e=>e.stopPropagation());// the label's click already is the key press
  l.appendChild(i);b.appendChild(l);
 }
}
// Keys showing only a symbol get a name a screen reader can say (and in the language on screen); keys with a name of
// their own (⌫, the scientific keys) keep it. Re-done whenever keys are re-drawn or re-labelled, and on a language switch.
const KEY_NAMES={'+':['Συν','Plus'],'−':['Μείον','Minus'],'-':['Μείον','Minus'],'×':['Επί','Times'],'÷':['Διά','Divided by'],'=':['Ίσον','Equals'],
 '%':['Τοις εκατό','Percent'],',':['Υποδιαστολή','Decimal comma'],'.':['Τελεία','Dot'],'±':['Αλλαγή προσήμου','Change sign'],'( )':['Παρενθέσεις','Parentheses'],
 '(':['Άνοιγμα παρένθεσης','Open bracket'],')':['Κλείσιμο παρένθεσης','Close bracket'],'√':['Τετραγωνική ρίζα','Square root'],'x²':['x στο τετράγωνο','x squared'],
 'xʸ':['Δύναμη','Power'],'π':['Πι','Pi'],'|x|':['Απόλυτη τιμή','Absolute value']};
function nameKeys(pad=$('#keypad')){
 if(!pad)return;
 for(const b of pad.querySelectorAll('button')){
  const n=KEY_NAMES[b.textContent.trim()];
  if(n){if(!b.hasAttribute('aria-label')||b.dataset.autoName){b.setAttribute('aria-label',n[lang==='el'?0:1]);b.dataset.autoName='1'}}
  else if(b.dataset.autoName){b.removeAttribute('aria-label');delete b.dataset.autoName}
 }
}
// The buttons at the top (All modes, language, theme, install) light up while pressed, also for a quick tap, and on
// touch screens too (:active alone isn't reliable on iPhone); their menus' buttons stay lit while open (styles.css)
// the buttons at the top and the chips on the display (f(x), M): .pressed while held, like the keys
function setupTopPress(){
 const SEL='.top-actions button,.sci-bar button';let on=null,since=0;
 const up=()=>{if(!on)return;const b=on;on=null;setTimeout(()=>b.classList.remove('pressed'),Math.max(0,110-(performance.now()-since)))};
 document.addEventListener('pointerdown',e=>{const b=e.target.closest?.(SEL);if(!b)return;up();on=b;since=performance.now();b.classList.add('pressed')});
 ['pointerup','pointercancel'].forEach(t=>document.addEventListener(t,up));
 document.addEventListener('pointerleave',e=>{if(on&&e.target===on)up()},true);
}
// Android (and other touch screens that aren't iPhones): one light tick the moment a finger touches a key, and the key
// is pressed when the finger lets go, like on the iPhone. The browser's own click is not used for a finger: after a long
// press Android sends none (so a key held a moment did nothing), so touchend is stopped (no click of the browser's own)
// and the key gets its click from here, if the finger is still on it. A long press's context menu (and its buzz) is blocked.
// A website can only switch the phone's motor on for a time, at full strength (no light "click" like Android's own keys),
// and a short pulse can feel like two knocks (the motor starting and braking), so the tick is the shortest there is: 1 ms.
// Never two within 80 ms.
const KEY_TICK_MS=1;let lastTick=-1e9;
function keyTick(ms=KEY_TICK_MS){const now=performance.now();if(now-lastTick<80)return;lastTick=now;try{navigator.vibrate?.(ms)}catch{}}
function setupTouchRelease(pad){
 let key=null,x0=0,y0=0;
 pad.addEventListener('touchstart',e=>{const t=e.touches[0];key=e.touches.length===1?e.target.closest?.('button'):null;if(key&&!key.disabled){x0=t.clientX;y0=t.clientY;keyTick()}},{passive:true});
 pad.addEventListener('touchmove',e=>{const t=e.touches[0];if(key&&Math.hypot(t.clientX-x0,t.clientY-y0)>24)key=null},{passive:true});
 ['touchcancel','pointercancel'].forEach(t=>pad.addEventListener(t,()=>key=null));
 pad.addEventListener('touchend',e=>{
  const b=key;key=null;if(!b)return;
  e.preventDefault();
  const t=e.changedTouches[0],at=document.elementFromPoint(t.clientX,t.clientY)?.closest?.('button');
  if(at!==b||b.disabled||!b.isConnected)return;
  b.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,clientX:t.clientX,clientY:t.clientY,view:window}));
 },{passive:false});
 pad.addEventListener('contextmenu',e=>{if(e.target.closest?.('button'))e.preventDefault()});
}
function setupPressFeedback(){
 const pad=$('#keypad');
 nameKeys(pad);new MutationObserver(()=>nameKeys(pad)).observe(pad,{childList:true,subtree:true,characterData:true});
 pad.addEventListener('pointerdown',e=>{
  const b=e.target.closest('button');if(!b||b.disabled)return;
  b.classList.add('pressed');b._pressedAt=performance.now();
 });
 if(!IS_IOS)setupTouchRelease(pad);
 // let go: fade back, after showing for at least a moment even on the quickest tap
 const release=e=>{const b=e.target.closest?.('button.pressed');if(!b)return;
  setTimeout(()=>b.classList.remove('pressed'),Math.max(0,90-(performance.now()-(b._pressedAt||0))))};
 ['pointerup','pointercancel','pointerleave'].forEach(t=>pad.addEventListener(t,release,true));
 // keys are re-drawn often (modes, 2nd, C/AC): every new or re-labelled key gets its switch back
 if(IS_IOS){addKeyTicks(pad);new MutationObserver(()=>addKeyTicks(pad)).observe(pad,{childList:true,subtree:true})}
}
// Typing on a keyboard lights the matching key on screen, held as long as the key is (.pressed, as with a mouse).
// keyFor: the on-screen key that does what this press will do (the same rules as main.js's keydown), or null.
function keyFor(e){
 const k=e.key,el=document.activeElement,pad=s=>$('#keypad button'+s);
 if(k==='Unidentified'||!$('#howModal').classList.contains('hidden')||!$('#historyPanel').classList.contains('hidden')||modesOpen()||themeEditorOpen()||pickOpen()||el?.closest?.('input[type=date],.cal-pop')||k==='Enter'&&el?.matches?.('.pick'))return null;
 if(e.ctrlKey||e.metaKey||e.altKey){
  const m=mode==='calc'&&(e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey&&MEM_SHORTCUTS[k.toLowerCase()];
  return m?pad('[data-mem="'+m+'"]'):null;
 }
 if(k==='Escape')return themeMenuOpen()||clipMenuOpen()||historyClearConfirm?null:mode==='calc'||mode==='units'?pad('[data-action="clear"]'):pad('[data-action="clear-all"]')||pad('[data-g="clear"]');
 if(k==='Backspace')return pad('[data-action="backspace"]')||pad('[data-g="back"]');
 if(mode==='graph'){
  let g=k===','||k==='Decimal'?'.':k==='('||k===')'?'paren':k==='Dead'&&G_DEAD_CARET.includes(e.code)?'^':k;
  if(g.length===1&&!/[a-zA-Zπ√]/.test(g)&&/^Key[A-Z]$/.test(e.code))g=e.code.slice(3);// Greek letters, as graphKeydown
  if(g.length===1)g=g==='√'?'√(':g.toLowerCase();
  return [...$$('#keypad button')].find(b=>b.dataset.g===g)||null;
 }
 if(/^[0-9+\-*/%]$/.test(k))return pad('[data-value="'+k+'"]');
 if(k===','||k==='.'||k==='Decimal'||k===':'&&mode==='hours')return pad('[data-value=","]');
 if(mode==='prog')return /^[a-f]$/i.test(k)?pad('[data-value="'+k.toUpperCase()+'"]'):null;
 if(mode==='stats')return k==='Enter'&&!el?.matches('button')?pad('[data-action="stat-add"]'):null;
 if(mode!=='calc'&&mode!=='units')return null;
 if(k==='Enter'||k==='=')return pad('[data-action="equals"]');
 if(k==='Delete')return pad('[data-action="clear"]');
 if(k==='F9'||k==='_')return pad('[data-action="negate"]');
 if(k==='('||k===')')return pad('[data-sci="'+(k==='('?'open':'close')+'"]')||pad('[data-action="paren"]');
 if(k==='^'||k==='Dead'&&G_DEAD_CARET.includes(e.code))return pad('[data-sci="pow"]');
 return k==='!'?pad('[data-sci="fact"]'):k==='i'?pad('[data-sci="i"]'):null;
}
function setupKeyboardLight(){
 const lit=new Map();// a keyboard key (its place, so letting go of Shift first doesn't matter) -> the key it lit
 const off=id=>{const b=lit.get(id);if(!b)return;lit.delete(id);if([...lit.values()].includes(b))return;
  const at=b._pressedAt;setTimeout(()=>{if(b._pressedAt===at)b.classList.remove('pressed')},Math.max(0,90-(performance.now()-at)))};
 const allOff=()=>[...lit.keys()].forEach(off);
 // first of all handlers, so it sees the screen as it was when the key was pressed
 window.addEventListener('keydown',e=>{
  const id=e.code||e.key;if(e.repeat&&lit.get(id)?.isConnected)return;
  off(id);const b=keyFor(e);if(!b||b.disabled)return;
  lit.set(id,b);b._pressedAt=performance.now();b.classList.add('pressed');
  if(e.ctrlKey||e.metaKey)off(id);// a Mac sends no keyup while ⌘ is down: only a flash
 },true);
 window.addEventListener('keyup',e=>off(e.code||e.key),true);
 window.addEventListener('blur',allOff);
 document.addEventListener('visibilitychange',()=>{if(document.hidden)allOff()});
}
// iOS: a fast double tap or a long press starts selecting text and shows the magnifier bubble. Only a field you can type
// in may be selected: not a key's hidden switch (key-tick), not a read-only tool field (phones), nothing else.
const SELECTABLE='textarea,select,input:not([readonly]):not([type=checkbox]):not([type=radio]):not([type=color]):not([type=range])';
document.addEventListener('selectstart',e=>{const el=e.target.nodeType===1?e.target:e.target.parentElement;if(!el?.closest?.(SELECTABLE)||el.closest('.key-tick'))e.preventDefault()});
function setupHoldKeys(){
 const pad=$('#keypad');let timer=0,fired=null,key=null;// fired: what the last hold did
 const holdKey=t=>{for(const h of HOLD_KEYS){const b=t?.closest?.(h.sel);if(b&&pad.contains(b)&&(!h.when||h.when()))return{b,h}}return null};
 const cancel=()=>{clearTimeout(timer);timer=0;key?.classList.remove('holding');key=null};
 pad.addEventListener('pointerdown',e=>{
  const k=holdKey(e.target);if(!k||e.button>0)return;
  cancel();fired=null;key=k.b;k.b.classList.add('holding');
  timer=setTimeout(()=>{timer=0;fired=k.h;k.b.classList.remove('holding');k.h.run();if(e.pointerType!=='mouse')keyTick(KEY_TICK_MS*2);
   const now=holdKey(document.elementFromPoint(e.clientX,e.clientY))?.b||k.b;now.classList.add('held');setTimeout(()=>now.classList.remove('held'),300)},500);
 });
 pad.addEventListener('pointerup',cancel);pad.addEventListener('pointercancel',cancel);
 pad.addEventListener('pointerleave',e=>{if(key&&e.target===key)cancel()},true);
 // the click that ends a long press must not also do the key's normal action
 pad.addEventListener('click',e=>{if(fired&&e.target.closest?.(fired.sel)){fired=null;e.stopImmediatePropagation();e.preventDefault()}},true);
 pad.addEventListener('contextmenu',e=>{if(holdKey(e.target))e.preventDefault()});
}
// Holding − on a keyboard does what holding the − key on screen does: after half a second it changes the sign (±).
// So a press of − waits for the key to come up (or for the next key, when typing fast) before it types a minus. + the same,
// only when there is a minus to take off.
const keyMinus={timer:0,fired:false,run:null,sign:'-'};
function keyMinusKey(){return $('#keypad .key[data-value="'+keyMinus.sign+'"]')}
function keyMinusEnd(type){// type: true types the waiting minus, false only stops waiting
 if(!keyMinus.run)return;const run=keyMinus.run,minus=type&&!keyMinus.fired;
 clearTimeout(keyMinus.timer);keyMinus.timer=0;keyMinus.run=null;keyMinusKey()?.classList.remove('holding');
 if(minus)run();
}
function keyMinusDown(e,minus){// minus: what a plain − (or +) does in this mode
 e.preventDefault();if(e.repeat||keyMinus.run)return;keyMinus.sign=e.key;keyMinus.code=e.code;
 keyMinus.fired=false;keyMinus.run=minus;keyMinusKey()?.classList.add('holding');
 keyMinus.timer=setTimeout(()=>{keyMinus.timer=0;keyMinus.fired=true;const b=keyMinusKey();b?.classList.remove('holding');
  if(e.key==='+'){if(mode==='calc')makePositive();else toolKeyInput('positive')}else if(mode==='calc')negate();else toolKeyInput('negate');if(b){b.classList.add('held');setTimeout(()=>b.classList.remove('held'),300)}},500);
}
window.addEventListener('keyup',e=>{if(e.key===keyMinus.sign||e.code&&e.code===keyMinus.code)keyMinusEnd(true)});// the same key, also when Shift was let go first
window.addEventListener('blur',()=>keyMinusEnd(true));
// A button pressed with a mouse or finger lets go of the focus, so typing on a keyboard afterwards doesn't light up its
// keyboard ring (the browser shows the ring once keys are typed while a button has the focus). Tabs keep it: ← → move along them.
document.addEventListener('pointerup',e=>{const b=e.target.closest?.('button:not(.mode-tab)');if(b&&document.activeElement===b)b.blur()},true);
// Install on a phone's home screen. Android browsers give us their install dialog (beforeinstallprompt);
// iPhones have no such API, so there (and in Android browsers without it) the button shows a short guide.
let installPrompt=null;
const isStandalone=()=>matchMedia('(display-mode: standalone)').matches||matchMedia('(display-mode: fullscreen)').matches||navigator.standalone===true;
const isIOS=()=>/iPhone|iPad|iPod/.test(navigator.userAgent)||(/Macintosh/.test(navigator.userAgent)&&navigator.maxTouchPoints>1);
function syncInstallButton(){
 const b=$('#installButton');if(!b)return;
 const installed=store.get('uc-installed')==='1'&&!installPrompt;
 b.classList.toggle('hidden',isStandalone()||!isMobileDevice()||installed);
 b.setAttribute('aria-label',t('install'));b.title=t('install');
 if(typeof fitBrand==='function')fitBrand();
}
const SHARE_ICON='<svg class="share-icon" viewBox="0 0 24 24" width="17" height="17" aria-hidden="true"><path d="M12 3v12M8 7l4-4 4 4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M8 10H6.5A1.5 1.5 0 0 0 5 11.5v8A1.5 1.5 0 0 0 6.5 21h11a1.5 1.5 0 0 0 1.5-1.5v-8A1.5 1.5 0 0 0 17.5 10H16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
function showInstallGuide(){
 const keys=isIOS()?['iosShare','iosAdd','iosDone']:['andMenu','andAdd','andDone'];
 $('#howTitle').textContent=t('installTitle');
 $('#howContent').innerHTML='<div class="install-guide"><p class="chart-note">'+esc(t('installIntro'))+'</p><div class="how-steps">'+keys.map((k,i)=>'<div class="how-line"><span>'+(i+1)+'</span><div class="how-line-body"><strong>'+esc(t(k+'T'))+'</strong><div>'+esc(t(k)).replace('{share}',SHARE_ICON)+'</div></div></div>').join('')+'</div></div>';
 openHow();
}
async function installApp(){
 if(installPrompt){
  const p=installPrompt;installPrompt=null;
  try{await p.prompt();const choice=await p.userChoice;if(choice?.outcome==='accepted')store.set('uc-installed','1')}catch{}
  syncInstallButton();return;
 }
 showInstallGuide();
}
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();installPrompt=e;store.del('uc-installed');syncInstallButton()});
window.addEventListener('appinstalled',()=>{installPrompt=null;store.set('uc-installed','1');syncInstallButton()});
try{matchMedia('(display-mode: standalone)').addEventListener('change',syncInstallButton)}catch{}

// Mode tabs
$('#modeTabs').addEventListener('click',e=>{const b=e.target.closest('.mode-tab');if(b)switchMode(b.dataset.mode)});
$('#modeTabs .mode-tabs-track').addEventListener('scroll',()=>{syncTabEdges();flashTabsBar()},{passive:true});
// ‹ › on the edges (devices with a mouse): a page of tabs at a time
$$('#modeTabs .tabs-arrow').forEach(b=>b.addEventListener('click',()=>{const t=$('#modeTabs .mode-tabs-track');t.scrollBy({left:(b.classList.contains('tabs-prev')?-1:1)*t.clientWidth*.7,behavior:reducedMotion()?'auto':'smooth'})}));
addEventListener('load',()=>setTimeout(()=>{syncTabEdges();flashTabsBar(1800)},400));
addEventListener('resize',()=>syncTabEdges());
setupTabsBar();setupPillDrag();
// a mouse wheel over the tabs scrolls them sideways (when they don't all fit)
$('#modeTabs').addEventListener('wheel',e=>{const t=$('#modeTabs .mode-tabs-track');if(t.scrollWidth<=t.clientWidth)return;e.preventDefault();t.scrollLeft+=Math.abs(e.deltaY)>Math.abs(e.deltaX)?e.deltaY:e.deltaX},{passive:false});
// arrow keys move between tabs when one has keyboard focus
$('#modeTabs').addEventListener('keydown',e=>{if(e.key!=='ArrowLeft'&&e.key!=='ArrowRight')return;e.preventDefault();e.stopPropagation();const list=stripModes(),i=list.indexOf(currentTab()),n=list[Math.max(0,Math.min(list.length-1,i+(e.key==='ArrowRight'?1:-1)))];switchMode(n);requestAnimationFrame(()=>$('#modeTabs .mode-tab.active')?.focus())});
// (not before modes.js has loaded: a resize can come while the scripts are still loading)
window.addEventListener('resize',()=>{if(window.stripModes)syncModeTabs(true)});
// The strip's own width: when it changes (the phone turned; iOS reports the new size late, after 'resize'), the bar
// under the tabs is measured again, so it never keeps its old width and position.
if(window.ResizeObserver){let w=0;new ResizeObserver(([e])=>{const nw=Math.round(e.contentRect.width);if(nw!==w){const first=!w;w=nw;if(!first&&window.stripModes)syncModeTabs(true)}}).observe($('#modeTabs'))}
