// Fitting the app to the screen: key and display sizes (fitLayout), long results, and zoom on big screens.
// Text too long for its line (a result, a calculation, a Units value, a tool field): first a smaller font, down to
// minSize; if it still does not fit, it scrolls sideways (swipe) and shows its start, or with showEnd its end –
// what was typed last. The side that is cut off fades out (fade-start / fade-end).
// Each fitted element remembers how it was fitted and is watched: when its width changes (the phone turned, the layout
// re-fitted) it is fitted again, so a number sized for one width is never cut off at another.
const fitWatch=window.ResizeObserver?new ResizeObserver(entries=>{for(const {target:el,contentRect} of entries){
 if(!el.isConnected||el.dataset.fit!=='1'){fitWatch.unobserve(el);continue}
 const w=Math.round(contentRect.width);if(w&&String(w)!==el.dataset.fitW)fitDisplayText(el,+el.dataset.fitMin||12,el.dataset.fitEnd==='1',true);
}}):null;
// The text is fitted at once and again on the next frame (the layout may still be settling). Each pass resets the size
// and sets the new one in one go: a frame drawn between the two showed the whole text at full size for a moment, so a long
// calculation jumped at every tap or key. later: only on the next frame (from fitWatch, which must not resize in its own call).
function fitDisplayText(el,minSize,showEnd=false,later=false){
 if(!el)return;
 el.dataset.fitMin=minSize;el.dataset.fitEnd=showEnd?'1':'';
 el.dataset.fit='1';
 if(!later)fitText(el,minSize,showEnd);
 requestAnimationFrame(()=>{if(el.isConnected)fitText(el,minSize,showEnd)});
}
function fitText(el,minSize,showEnd){
 el.classList.remove('near-limit');
 el.style.removeProperty('font-size');
 el.style.removeProperty('letter-spacing');
 // A result with a longer form (more decimals, data-long) shows it when it fits at 70% of the normal size or more,
 // else its usual form (data-short); only while the text is still one of the two (a new text clears it)
 const twoForms=el.dataset.short!=null&&el.dataset.long!=null&&(el.textContent===el.dataset.short||el.textContent===el.dataset.long);
 if(twoForms)el.textContent=el.dataset.long;
 const width=el.clientWidth;let contentWidth=el.scrollWidth;
 const cs=getComputedStyle(el);el.dataset.fitW=Math.round(width-parseFloat(cs.paddingLeft)-parseFloat(cs.paddingRight));fitWatch?.observe(el);// the same width the watcher sees
 if(twoForms&&width&&contentWidth>width+1&&width/contentWidth*0.97<0.7){el.textContent=el.dataset.short;contentWidth=el.scrollWidth}
 if(width&&contentWidth>width+1){// even 2px more cuts the last digit
   const base=parseFloat(cs.fontSize),pad=parseFloat(cs.paddingLeft)+parseFloat(cs.paddingRight);// the padding (a tool field's) doesn't shrink with the text
   el.style.setProperty('font-size',Math.max(minSize,base*((width-pad)/(contentWidth-pad))*0.97)+'px','important');// beats the !important sizes of .unit-value
   el.style.setProperty('letter-spacing','-0.04em','important');
 }
 el.scrollLeft=showEnd?el.scrollWidth:0;
 const caret=el.querySelector('.caret');// the Calculator's cursor stays in view, with a little room on its sides
 if(caret){const z=window.__uiZoom||1,x=(caret.getBoundingClientRect().left-el.getBoundingClientRect().left)/z+el.scrollLeft,room=Math.min(40,el.clientWidth/4);
  if(x<el.scrollLeft+room||x>el.scrollLeft+el.clientWidth-room)el.scrollLeft=x-el.clientWidth/2}
 fitFade(el);
}
function fitFade(el){
 const max=el.scrollWidth-el.clientWidth;
 el.classList.toggle('fade-start',max>1&&el.scrollLeft>1);
 el.classList.toggle('fade-end',max>1&&el.scrollLeft<max-1);
}
document.addEventListener('scroll',e=>{if(e.target?.dataset?.fit)fitFade(e.target)},true);
// A page that fits doesn't scroll, but iPhone can still move it (a swipe running past a sheet or list): put it back, or the top
// of the app ends up under the blur beneath the status bar
addEventListener('scroll',()=>{if(!document.documentElement.classList.contains('page-scroll')&&(scrollX||scrollY))scrollTo(0,0)},{passive:true});
// A key that cannot do anything more (the number or the calculation is as long as it can be): a small shake, and on
// phones that support it a short vibration. el: what shakes (the result line by default).
function refuseKey(el=$('#result')){
 if(el){el.classList.remove('refused');void el.offsetWidth;el.classList.add('refused')}
 try{navigator.vibrate?.(10)}catch{}
}
// Fit the app to the screen, the same way in every mode and on every device. Step by step, only as far as needed:
// a shorter display, smaller keys, the most compact display, the tools' compact layout (the one phones use).
// Only if even that does not fit (a phone held sideways)
// does the page scroll; nothing is ever cut off.
// k = key height [max,min], d = display height [max,min], roomy = smallest display that keeps the ? above the result,
// comfy = key height kept as long as the display can still give way.
const SPLIT_H=44,SPLIT_KEYS=50;// the height of the bar under a tool's result (.split), and how tall the keys must stay for it
const unitRowH=d=>Math.min(84,Math.floor((d-61)/2));// a Units tile in a display that tall: what its row of pills (44) and the gaps leave
const FIT={
 calc:{k:[68,40],d:[205,128],roomy:172,comfy:48},
 units:{k:[68,40],d:[205,165],comfy:48},
 sci:{k:[62,31],d:[180,116],roomy:150,comfy:42},// Scientific: 10 rows of keys (memory, 4 scientific, 5 basic)
 tool:{k:[56,36],d:[205,128],roomy:172,comfy:44},
 mobileTool:{k:[56,36],d:[108,98],comfy:44},
 // small phones (320×568, 360×640): when even the sizes above don't fit, tighter limits before the page scrolls
 tight:{calc:{k:[68,36],d:[205,110],comfy:48,compact:172},units:{k:[68,32],d:[205,160],comfy:48},sci:{k:[62,28],d:[180,94],comfy:42,compact:150},
  tool:{k:[56,30],d:[108,76],comfy:44}}
};
// On phones the browser bars slide in and out while scrolling, changing the height; fitting to the smallest
// height seen (per width, i.e. per orientation) keeps the layout from jumping back and forth.
const fitHeights={};
function fitAvailHeight(){const h=window.innerHeight;if(!isMobileDevice())return h;const w=window.innerWidth;fitHeights[w]=Math.min(fitHeights[w]??h,h);return fitHeights[w]}
// Big desktop screens (e.g. a 4K monitor at 100% scaling): the whole app scales up like browser zoom, so it
// fills about the same share of the screen as on a 1080p monitor. Laptops, tablets and phones stay at 1.
// CSS zoom does not scale viewport units, so the CSS divides them by --z, and code that turns screen
// pixels into CSS pixels divides by window.__uiZoom (charts, History sheet, VAT switch, fitLayout).
const ZOOM={baseH:1050,baseW:1500,min:1.1,max:2.2};
window.__uiZoom=1;
const zoomSupported=(()=>{
 try{
  if(/^((?!chrome|android|crios|fxios|edg).)*safari/i.test(navigator.userAgent))return false;// Safari's zoom differs; it keeps the normal size
  const o=document.createElement('div'),i=document.createElement('div');o.style.cssText='zoom:2;position:absolute;visibility:hidden';i.style.width='100px';
  o.appendChild(i);document.body.appendChild(o);const ok=Math.round(i.getBoundingClientRect().width)===200&&i.offsetWidth===100;o.remove();return ok;
 }catch{return false}
})();
function applyUiZoom(){
 let z=1;
 if(zoomSupported&&matchMedia('(hover:hover) and (pointer:fine)').matches){const raw=Math.min(innerHeight/ZOOM.baseH,innerWidth/ZOOM.baseW,ZOOM.max);if(raw>=ZOOM.min)z=Math.floor(raw*20)/20}
 if(z===window.__uiZoom)return false;
 window.__uiZoom=z;const root=document.documentElement;
 root.style.zoom=z===1?'':String(z);root.style.setProperty('--z',String(z));
 return true;
}
// A phone held sideways (or any short, wide window): the keypad goes on the right and everything else on the left
// (styles.css, html.landscape). The keys get the height there is, and the display takes what is left beside them.
// Also a touch screen that is clearly wider than tall and not tall enough for the upright layout's tools: a foldable
// opened up and held sideways (the iPhone Duo's or a Galaxy Fold's inner screen in a browser), a small tablet sideways.
// With a mouse only from 640px wide: a small window has no room for two columns.
const LANDSCAPE='(orientation: landscape) and (max-height: 500px) and (pointer: coarse), (orientation: landscape) and (max-height: 500px) and (min-width: 640px), (pointer: coarse) and (min-aspect-ratio: 6/5) and (max-height: 720px)';
function fitLandscape(card,root,avail,need,tool,setToolLayout,sideKeys){
 if(tool)setToolLayout(true);
 const graph=mode==='graph',v=graph?'--gk':'--k',tall=avail>520,tab=root.classList.contains('land-tablet');
 // taller: a foldable's inner screen; a tablet: up to 130px, but no taller than a key is wide (round keys stay circles or wider)
 let [kMax,kMin]=graph?[tall?72:56,28]:tool?[tall?96:84,32]:[tall?96:68,34];
 if((tab||sideKeys)&&!graph){const kw=Math.min(...[...$('#keypad').querySelectorAll('button')].map(b=>b.getBoundingClientRect().width/(window.__uiZoom||1)).filter(x=>x>0));if(kw>0)kMax=Math.min(130,Math.floor(kw))}
 const rows=new Set([...$('#keypad').querySelectorAll('button')].map(b=>b.getBoundingClientRect().top|0)).size||5;
 root.classList.remove('land-fill');// measured at its natural height; filled to the bottom at the end
 card.style.setProperty('--disp','auto');// the display fills the height beside the keys
 if(mode==='units')card.style.setProperty('--urow','44px');// the unit rows grow afterwards, into the room beside the keys
 let k;
 const grow=()=>{
  // the biggest keys that still fit (a halving search): the keypad then fills its column even when the left side is the
  // taller one and sets the height, so Subnet's keys are as big as the other tabs'
  const fits=x=>{card.style.setProperty(v,x+'px');return need()<=avail};
  let lo=kMin,hi=kMax;
  if(fits(lo)){while(lo<hi){const mid=Math.ceil((lo+hi)/2);if(fits(mid))lo=mid;else hi=mid-1}}
  k=lo;card.style.setProperty(v,k+'px');
  return need()-avail;
 };
 let over=grow();
 if(tool&&splitNames()){// the bar under the result only where it costs the keys nothing
  const k1=k,o1=over;card.classList.add('fit-no-split');over=grow();
  if(o1<=0&&k1>=k){card.classList.remove('fit-no-split');over=grow()}
 }
 if(over>0&&tool){card.classList.add('fit-tight');over=grow()}
 if(over>0&&$('#eqForm')){card.classList.add('fit-no-form');over=grow()}// Equations: the form line goes (the switch still names the kind)
 if(over>0&&$('#netDetails,#statDetails,#cmpDetails')){card.classList.add('fit-no-details');over=grow()}// Subnet, Statistics on a very short screen: the details stay under ?
 if(over>0&&$('#toolPanel :is(.cols-4,.cmp-grid)')){card.classList.add('fit-flat');over=grow()}// Hours' week and Compare: two rows of fields, lower
 if(mode==='units'){const h=$('#calculatorDisplay').getBoundingClientRect().height/window.__uiZoom;card.style.setProperty('--urow',Math.max(44,unitRowH(h))+'px')}
 over=need()-avail;
 if(graph){// the same steps as upright (fitGraph): a lower graph, then the page scrolls
  const shell=$('.app-shell');card.style.removeProperty('--gmin');shell.classList.add('graph-natural');over=need()-avail;
  if(over>0){card.style.setProperty('--gmin',Math.max(64,120-over)+'px');over=need()-avail}
  const total=need();shell.classList.remove('graph-natural');if(over>0)shell.style.height=total+'px';
 }
 if(over>0)root.classList.add('page-scroll');else root.classList.add('land-fill');// the card reaches the bottom (Dates' list has no keys to grow)
 root.dataset.fitOver=Math.max(0,over);
}
// Graph upright: the graph takes the height left over. With two or three functions on a short screen first the keys get smaller,
// then the graph's smallest height (--gmin); if even that doesn't fit, the page scrolls.
function fitGraph(card,root,shell,avail,need){
 const set=(k,v)=>card.style.setProperty(k,v+'px');card.style.removeProperty('--gmin');
 shell.classList.add('graph-natural');// measured at its smallest height, not stretched to the screen
 let over=need()-avail;
 if(over>0){const k=parseFloat($('#keypad .key').getBoundingClientRect().height)/(window.__uiZoom||1),to=Math.max(30,Math.floor(k-over/6));set('--gk',to);over=need()-avail}
 if(over>0){set('--gmin',Math.max(84,120-over));over=need()-avail}
 const total=need();shell.classList.remove('graph-natural');
 if(over>0){root.classList.add('page-scroll');shell.style.height=total+'px'}
 root.dataset.fitOver=Math.max(0,over);
}
let fitRaf=0;
function fitLayoutSoon(){if(!fitRaf)fitRaf=requestAnimationFrame(()=>{fitRaf=0;fitLayout()})}
// The app's name beside the buttons at the top: smaller rather than cut (on a phone with Install, All modes, EN and theme)
// The title beside the top buttons: a smaller font down to 14px; if it still doesn't fit (the narrowest phones, a wide
// font), the logo goes (.no-mark) and the font may go down to 10px. Never "…".
function fitBrand(){const n=$('.brand-name'),h=n&&n.parentElement;if(!h)return;h.style.fontSize='';h.classList.remove('no-mark');
 const r=document.createRange();r.selectNodeContents(n);// the text's own width: scrollWidth is a whole number, and half a pixel more is already "…"
 const cut=()=>r.getBoundingClientRect().width>n.getBoundingClientRect().width+.05,base=parseFloat(getComputedStyle(h).fontSize);
 let s=base;while(cut()&&s>14){s-=.5;h.style.fontSize=s+'px'}
 if(!cut())return;
 h.classList.add('no-mark');h.style.fontSize='';s=base;while(cut()&&s>10){s-=.5;h.style.fontSize=s+'px'}}
// The footer on one line (phones, tablets, computers, sideways: fit-small, landscape): when it still takes two (Greek on an iPhone SE),
// the app's name in it goes (.fit-footer; the title at the top has it), so the version, Tips and the author stay.
function fitFooter(){const f=$('.app-footer'),r=document.documentElement;if(!f)return;r.classList.remove('fit-footer');
 if(!r.classList.contains('fit-small')&&!r.classList.contains('landscape'))return;
 const a=f.firstElementChild,b=f.lastElementChild;if(a&&b&&b.getBoundingClientRect().top>=a.getBoundingClientRect().bottom-2)r.classList.add('fit-footer')}// b below a, not only a little lower (a is taller)
// Phones held upright and tablets: the keys grow into the room the screen leaves (html.big-keys), up to 100px tall (on a
// tablet 124; Scientific stays 62, on a tablet 80; a tablet held sideways has the sideways layout). Every keypad's keys may grow as tall as the Calculator's
// (a quarter of the keypad's width), and no key is taller than it is wide, so the round keys are circles where they can be
// (a phone) and pills where they are wider (a tablet, the tools' three columns): the keypads look the same in every mode.
function bigSpec(spec,big,tablet,desk){if(!big&&!desk)return spec;
 const kp=$('#keypad'),Z=window.__uiZoom||1,widths=[...(kp?.querySelectorAll('button')||[])].map(b=>b.getBoundingClientRect().width/Z).filter(x=>x>0);
 const calcW=kp?(kp.clientWidth-3*(tablet?18:14))/4:86,w=Math.min(calcW,...widths)||86;// the column gap of the Calculator's round keys (styles.css)
 const top=desk?deskKey():tablet?124:100,max=spec===FIT.sci?(desk?spec.k[0]:tablet?80:62):Math.min(top,Math.floor(w));
 return {...spec,k:[Math.max(spec.k[1],max),spec.k[1]],roomy:spec.roomy&&(desk?spec.roomy:Math.min(spec.roomy,150)),dispFirst:desk}}
// A tablet (a touch screen wider than a phone, not in the sideways layout): the app takes the whole width (html.tablet), up to
// the width where the side panels fit (TABLET_MAX_W; an iPad Pro 13" held sideways keeps the column with History and the working)
const TABLET_MAX_W=1264;
// A computer (mouse, not touch, html.desk): one key height for the window, the same in every mode (deskKey: what a tool with one
// or two rows of fields, like Interest, has room for; Subnet, with more above the keys, gets a little less, Scientific keeps its
// own). The tools' display gives way to its smallest before their keys do (dispFirst), and the display takes the height left
// over, so the keys sit at the bottom of the window as on phones and tablets. The column is as wide as keys about 1.2 times
// as wide as tall (--desk-w, 520-652px for the keys' card), so tall windows get near-round keys. No card frame (html.frameless);
// with the side panels the three parts share the window, split by thin lines (styles.css).
const DESK={reserve:570,min:56,ratio:1.2,gap:8,minW:548,maxW:680,pad:28};
let deskAvail=0;
function deskKey(){return Math.max(DESK.min,Math.floor((deskAvail-DESK.reserve)/5))}
// Every fitted text again at the end: the layout may have given it a bigger font or another width (a taller window)
function fitLayout(){fitLayoutSizes();if(TOOL_MODES.includes(mode)&&$('#result'))renderSplit();$$('[data-fit="1"]').forEach(el=>{if(el.offsetParent)fitText(el,+el.dataset.fitMin||12,el.dataset.fitEnd==='1')})}
// sideKeys: Scientific in a wide, short window of a computer (its ten rows of keys don't fit): the sideways layout
function fitLayoutSizes(sideKeys=false){refreshSide();fitBrand();fitUnitPills();fitUnitNames();
 const card=$('#calculatorCard'),shell=$('.app-shell'),footer=$('.app-footer'),root=document.documentElement;if(!card||!shell||!footer)return;
 document.body.classList.add('fit');
 if(applyUiZoom())requestAnimationFrame(redrawCharts);
 const Z=window.__uiZoom;
 // everything below is in CSS pixels (screen pixels / zoom)
 const avail=fitAvailHeight()/Z;
 const need=()=>Math.ceil((footer.getBoundingClientRect().bottom+window.scrollY)/Z+(parseFloat(getComputedStyle(shell).paddingBottom)||0));
 root.classList.remove('page-scroll','fit-small','fit-footer');shell.style.height='';card.classList.remove('compact-display','fit-no-details','fit-tight','fit-no-form','fit-row','fit-flat','fit-list');$('#keypad')?.style.removeProperty('max-height');$('#keypad')?.style.removeProperty('min-height');
 const tool=TOOL_MODES.includes(mode),touchTool=tool&&isMobileDevice();
 card.classList.toggle('fit-no-split',!tool||!splitNames());if(tool)renderSplit();// the bar there to be measured, or gone
 const setToolLayout=compact=>{card.classList.toggle('mobile-tool',compact);document.body.classList.toggle('mobile-tool-on',compact)};
 if(tool)setToolLayout(touchTool);
 // A foldable half open like a book (or a dual-screen phone spanned) reports two screen segments side by side: the
 // sideways layout then puts the display on one side of the fold and the keypad on the other, the gap over the fold.
 const segs=window.viewport?.segments,hinge=segs&&segs.length===2&&Math.abs(segs[0].top-segs[1].top)<1?Math.max(0,(segs[1].left-segs[0].right)/Z):null;
 root.classList.toggle('hinge-v',hinge!==null);if(hinge!==null)root.style.setProperty('--hinge-w',hinge+'px');
 // a tablet held sideways (touch, at least 6:5 wide, narrower than where the side panels fit) gets the phones' sideways layout too
 const landTab=isMobileDevice()&&innerWidth>=innerHeight*1.2&&innerWidth/Z<TABLET_MAX_W&&innerHeight/Z>500;
 const land=matchMedia(LANDSCAPE).matches||hinge!==null||landTab||sideKeys;root.classList.toggle('landscape',land);root.classList.toggle('land-tablet',land&&landTab);if(!land)root.classList.remove('land-fill');
 if(tool)fitShortLabels();
 const touch=isMobileDevice(),wide=innerWidth/Z,tablet=!land&&touch&&wide>500&&wide<TABLET_MAX_W;root.classList.toggle('tablet',tablet);
 const upright=!land&&touch&&(wide<=500||tablet),big=upright&&mode!=='graph';root.classList.toggle('big-keys',big);root.classList.add('keys-round');
 // no card frame (styles.css, html.frameless): on a computer, and on a touch screen upright and sideways, phone and tablet, Graph too
 root.classList.toggle('sci-side',land||(tablet&&innerWidth>innerHeight));// Scientific's keys beside the basic ones (styles.css)
 const deskCol=(!touch||wide>=TABLET_MAX_W)&&!land,desk=deskCol&&mode!=='graph';root.classList.toggle('desk',deskCol);
 if(deskCol){deskAvail=avail;const K=deskKey();root.style.setProperty('--desk-w',Math.max(DESK.minW,Math.min(DESK.maxW,4*Math.round(K*DESK.ratio)+3*DESK.gap+DESK.pad))+'px')}
 root.classList.toggle('frameless',touch?upright||land||deskCol:true);// every mode, Graph too
 if(upright||deskCol){root.classList.add('fit-small');fitFooter()}// the footer on one line: phone, tablet or computer, every mode
 if(land){fitFooter();fitLandscape(card,root,avail,need,tool,setToolLayout,sideKeys);if(tool)fitShortLabels();return}
 card.style.removeProperty('--gk');// back in portrait, Graph keys size themselves again (styles.css)
 if(mode==='graph'){fitGraph(card,root,shell,avail,need);return}
 const attempt=spec=>{
  let [k,kMin]=spec.k,[d,dMin]=spec.d;
  const apply=()=>{
   card.style.setProperty('--k',k+'px');card.style.setProperty('--disp',d+'px');
   if(mode==='units')card.style.setProperty('--urow',unitRowH(d)+'px');
   const roomy=spec.roomy||spec.compact;card.classList.toggle('compact-display',!!roomy&&d<roomy);// compact: the smaller display sizes below that height, without shrinking the display first
  };
  apply();
  let over=need()-avail;if(over<=0)return 0;
  const rows=new Set([...$('#keypad').querySelectorAll('button')].map(b=>b.getBoundingClientRect().top|0)).size||5;
  const shrinkDisplay=to=>{const step=Math.min(over,Math.max(0,d-to));d-=step;over-=step};
  const shrinkKeys=to=>{const dk=Math.min(Math.max(0,k-to),Math.ceil(over/rows));k-=dk;over-=dk*rows};
  if(spec.roomy)shrinkDisplay(spec.roomy);
  if(over>0&&spec.dispFirst&&tool)shrinkDisplay(dMin);// a computer: the tools' keys stay as big as the Calculator's
  if(over>0)shrinkKeys(spec.comfy);
  if(over>0)shrinkDisplay(dMin);
  if(over>0)shrinkKeys(kMin);
  apply();
  return need()-avail;
 };
 let over=attempt(bigSpec(mode==='calc'?(sciMode?FIT.sci:FIT.calc):mode==='units'?FIT.units:touchTool?FIT.mobileTool:FIT.tool,big,tablet,desk));
 if(over>0&&tool&&!touchTool){setToolLayout(true);over=attempt(bigSpec(FIT.mobileTool,big,tablet,desk))}
 // The bar under a tool's result (renderSplit): it needs SPLIT_H more, and stays out where the keys would get small for it
 // (on a computer: smaller at all, as its keys are the same size in every mode)
 if(tool&&splitNames()){
  card.classList.add('fit-no-split');
  if(over<=0){
   const base=bigSpec(card.classList.contains('mobile-tool')?FIT.mobileTool:FIT.tool,big,tablet,desk),k0=parseFloat(card.style.getPropertyValue('--k'));
   const o=attempt({...base,d:base.d.map(x=>x+SPLIT_H),roomy:base.roomy&&base.roomy+SPLIT_H}),k1=parseFloat(card.style.getPropertyValue('--k'));
   if(o<=0&&k1>=(desk?k0:Math.min(k0,SPLIT_KEYS)))card.classList.remove('fit-no-split');else over=attempt(base);
  }
 }
 const spec=mode==='calc'?(sciMode?FIT.sci:FIT.calc):mode==='units'?FIT.units:FIT.tool;
 // still too tall (a small phone): the tools get less padding (fit-tight) and the display and keys may get smaller, then
 // a kind's fields share one row (fit-row, short labels), last Equations' form line and the details (Subnet, Statistics; Dates' note) go (? shows them)
 if(over>0){
  const tight=FIT.tight[mode==='calc'?(sciMode?'sci':'calc'):mode==='units'?'units':'tool'];
  if(tool)card.classList.add('fit-tight');
  root.classList.add('fit-small');fitFooter();// the footer on one line, as sideways
  over=attempt(tight);
  if(over>0&&tool&&$('#toolPanel .kind-grid')){card.classList.add('fit-row');fitShortLabels();over=attempt(tight)}// the fields in one row, as sideways
  if(over>0&&tool&&$('#eqForm')){card.classList.add('fit-no-form');over=attempt(tight)}
  if(over>0&&tool&&$('#netDetails,#statDetails,#cmpDetails,#keypad .date-rows')){card.classList.add('fit-no-details');over=attempt(tight)}// Dates: its note under the list
  if(over>0&&$('#toolPanel :is(.cols-4,.cmp-grid)')){card.classList.add('fit-flat');over=attempt(tight)}// two rows of fields (Hours' week, Compare), lower
  // Dates' list (in the keypad's space) scrolls in its own space, at least four rows of it showing
  const list=$('#keypad.date-details');
  if(over>0&&list&&$('#keypad .date-rows')){const h=Math.floor(list.getBoundingClientRect().height-over);if(h>=150){list.style.maxHeight=h+'px';card.classList.add('fit-list');over=need()-avail}}
  // Scientific on a computer whose window is short but wide: its keys beside the basic ones, as sideways
  if(over>0&&!touch&&!sideKeys&&mode==='calc'&&sciMode&&wide>=760){fitLayoutSizes(true);return}
  // even that doesn't fit (Scientific on the smallest phones): back to the normal sizes, and the page scrolls
  if(over>0){card.classList.remove('fit-tight','fit-row','fit-no-form','fit-no-details','fit-flat','fit-list');$('#keypad')?.style.removeProperty('max-height');if(!deskCol)root.classList.remove('fit-small','fit-footer');if(tool)fitShortLabels();over=attempt(card.classList.contains('mobile-tool')?FIT.mobileTool:spec)}
 }
 if(tool)fitShortLabels();// the fields' final widths
 // a phone upright, a tablet or a computer: the display takes the height left over, so the keys sit at the bottom of the screen in every
 // mode, like the iPhone's and the iPad's calculator; Dates (a list, no keys) keeps its display and its list reaches the bottom,
 // so the date fields don't move when the list appears
 if((big||desk)&&over<=0){const free=Math.floor(avail-need());if(free>0){
  const list=$('#keypad.date-details'),d=parseFloat(card.style.getPropertyValue('--disp'))||0;
  if(list){list.style.minHeight=Math.floor(list.getBoundingClientRect().height/Z+free)+'px';over=need()-avail}
  else if(d){card.style.setProperty('--disp',(d+free)+'px');if(mode==='units')card.style.setProperty('--urow',unitRowH(d+free)+'px');over=need()-avail}}}
 if(over>0)root.classList.add('page-scroll');
 root.dataset.fitOver=Math.max(0,over);// how many px did not fit (used by tests)
}
window.addEventListener('resize',fitLayoutSoon);
// iOS reports a turned phone's new size only after its 'resize' event, so everything measured on 'resize' (the layout,
// the charts, the tabs) would keep the old size. When the page's width really changes, 'resize' runs once more.
if(window.ResizeObserver){let pageW=0;new ResizeObserver(()=>{const w=document.documentElement.clientWidth;if(w===pageW)return;const first=!pageW;pageW=w;if(!first)dispatchEvent(new Event('resize'))}).observe(document.documentElement)}
window.visualViewport?.addEventListener('resize',fitLayoutSoon);
window.addEventListener('orientationchange',()=>setTimeout(fitLayout,250));
document.fonts?.ready?.then(fitLayoutSoon);
