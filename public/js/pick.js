// The menus that pick a unit, a currency or a category (Units, Currency, Transfer, Compare): the app's own, so they look the
// same on every device and in every theme, own themes too. On phones a sheet from the bottom (sheet.js), elsewhere a small
// window at the unit pressed. A <select> still holds the choices and the value and sends 'change' when one is picked (it can't
// be pressed or reached with Tab); the button pickButton() draws over it opens the menu.
const pickButton=(name='')=>'<button class="pick" type="button" aria-label="'+esc(name)+'" aria-haspopup="listbox" aria-expanded="false"></button>';
// The select's attributes: its label is on the button
const PICK_SELECT='class="pick-select" tabindex="-1" aria-hidden="true"';
// The button's name for screen readers: what it picks and what is picked (after a change of either)
function syncPick(sel){const b=sel?.nextElementSibling;if(b?.matches('.pick'))b.setAttribute('aria-label',sel.dataset.label+': '+(sel.selectedOptions[0]?.textContent||''))}
let pickCard=null,pickFor=null;// the sheet (sheet.js), and the <select> whose menu is open
const pickOpen=()=>!!pickFor;
// € $ £ kr zł …, from the browser's own data; the code itself when there is no symbol (CHF)
const currencySign=c=>{try{return new Intl.NumberFormat('en',{style:'currency',currency:c,currencyDisplay:'narrowSymbol'}).formatToParts(1).find(p=>p.type==='currency').value}catch{return c}};
// One choice: its name and, at the right, its symbol or code; a currency also has its sign in a circle, like the icons in All modes
function pickOptionHtml(sel,o){
 const unit=/^unit(From|To)$/.test(sel.id),cat=unit?$('#unitCategory').value:'',cur=cat==='currency',name=cur?o.textContent.replace(/^[A-Z]{3} · /,''):o.textContent;
 const code=!unit||UNIT_WORDS.has(o.value)||o.value.toLowerCase()===name.toLowerCase()?'':o.value,sign=cur?currencySign(o.value):'';
 return '<button class="pick-option" type="button" role="option" aria-selected="'+o.selected+'" data-value="'+esc(o.value)+'">'+
  (cur?'<span class="pick-sign'+(sign.length>2?' long':'')+'" aria-hidden="true">'+esc(sign)+'</span>':'')+'<span class="pick-name">'+esc(name)+'</span>'+(code?'<span class="pick-code">'+esc(code)+'</span>':'')+
  '<svg class="pick-check" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8.6 6.4 12 13 4.6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>';
}
function openPick(sel){
 const box=$('#pickModal'),list=$('#pickList');if(!sel||!box)return;
 pickFor=sel;clearTimeout(closePick.t);box.classList.remove('hidden','closing');
 $('#pickTitle').textContent=sel.dataset.label;$('#closePick').setAttribute('aria-label',t('close'));
 list.innerHTML=[...sel.children].map(x=>x.tagName==='OPTGROUP'?'<div class="pick-group" role="group" aria-label="'+esc(x.label)+'"><div class="pick-group-name" aria-hidden="true">'+esc(x.label)+'</div>'+[...x.children].map(o=>pickOptionHtml(sel,o)).join('')+'</div>':pickOptionHtml(sel,x)).join('');
 sel.nextElementSibling.setAttribute('aria-expanded','true');
 const show=()=>box.classList.add('open');
 if(modesSheet())pickCard.open(show);else{pickCard.fit();placePick(sel);show()}
 const now=list.querySelector('[aria-selected="true"]');
 if(now){list.scrollTop=now.offsetTop-(list.clientHeight-now.offsetHeight)/2;now.focus({preventScroll:true})}
}
// The window: under the unit pressed, over it when there is more room there; from its left edge, or up to its right edge
// when it is in the right half of the app (CSS pixels: the app is zoomed on big screens)
function placePick(sel){
 const Z=window.__uiZoom||1,a=sel.parentElement.getBoundingClientRect(),app=$('.app-shell').getBoundingClientRect(),card=$('#pickModal .pick-card'),W=innerWidth/Z,H=innerHeight/Z;
 const top=a.top/Z,bottom=a.bottom/Z,below=H-bottom-18,above=top-18;
 card.style.left='0';card.style.top='0';card.style.maxHeight='';
 const want=Math.min(card.scrollHeight+2,440),up=below<want&&above>below,h=Math.min(want,up?above:below),w=card.offsetWidth;
 const right=(a.left+a.right)/2>(app.left+app.right)/2,x=right?a.right/Z-w:a.left/Z;
 card.style.maxHeight=h+'px';card.style.left=Math.max(8,Math.min(W-w-8,x))+'px';card.style.top=(up?top-h-6:bottom+6)+'px';card.classList.toggle('up',up);
}
// It slides down (the sheet) or fades (the window); closed at once as far as pickOpen() and the keys are concerned
function closePick(focusBack){
 if(!pickFor)return;
 const box=$('#pickModal'),b=pickFor.nextElementSibling;
 pickCard.leave();pickFor=null;b?.setAttribute('aria-expanded','false');if(box.contains(document.activeElement))document.activeElement.blur();
 box.classList.remove('open');box.classList.add('closing');
 closePick.t=setTimeout(()=>{box.classList.add('hidden');box.classList.remove('closing');const c=box.querySelector('.pick-card').style;c.left=c.top=c.maxHeight=''},modesSheet()?430:150);
 if(focusBack&&hasKeyboard())b?.focus({preventScroll:true});
}
function pickValue(v){
 const sel=pickFor;closePick();if(!sel?.isConnected||sel.value===v)return;
 sel.value=v;sel.dispatchEvent(new Event('change',{bubbles:true}));syncPick(sel);
}
// Keys (main.js asks first). On the button Enter, Space and ↑ ↓ open the menu; while it is open every key stays in it:
// ↑ ↓ Home End move, Enter and Space pick (the buttons do that), Esc and Tab close it, letters jump to a name or a code.
let pickTyped='',pickTypedAt=0;
function pickKeydown(e){
 if(!pickFor){
  const b=document.activeElement;if(!b?.matches?.('.pick')||e.ctrlKey||e.metaKey||e.altKey||!['Enter',' ','ArrowUp','ArrowDown'].includes(e.key))return false;
  e.preventDefault();if(!e.repeat)openPick(b.previousElementSibling);return true;
 }
 if(e.ctrlKey||e.metaKey||e.altKey)return true;
 const all=[...$('#pickList').querySelectorAll('.pick-option')],i=all.indexOf(document.activeElement);
 const go=n=>{const x=all[n];if(x){x.focus({preventScroll:true});x.scrollIntoView({block:'nearest'})}};
 if(e.key==='Escape'||e.key==='Tab'){e.preventDefault();closePick(true)}
 else if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();go(Math.max(0,Math.min(all.length-1,i+(e.key==='ArrowDown'?1:-1))))}
 else if(e.key==='Home'||e.key==='End'){e.preventDefault();go(e.key==='Home'?0:all.length-1)}
 else if(e.key.length===1&&e.key!==' '){
  e.preventDefault();const same=e.timeStamp-pickTypedAt<900;pickTyped=same&&pickTyped!==plainText(e.key)?pickTyped+plainText(e.key):plainText(e.key);pickTypedAt=e.timeStamp;
  // the next one that starts so (one letter again goes on to the next), else one with a later word that does
  const from=pickTyped.length>1?i:i+1,order=[...all.keys()].map(k=>(k+from+all.length)%all.length),names=all.map(b=>[...b.querySelectorAll('.pick-name,.pick-code')].map(x=>plainText(x.textContent)));
  const to=order.find(k=>names[k].some(n=>n.startsWith(pickTyped)))??order.find(k=>names[k].some(n=>n.includes(' '+pickTyped)));
  if(to===undefined)pickTyped='';else go(to);// nothing starts so: the next letter begins anew
 }
 return true;
}
document.addEventListener('click',e=>{const b=e.target.closest?.('.pick');if(b)openPick(b.previousElementSibling)});
$('#pickModal').addEventListener('click',e=>{
 const o=e.target.closest('.pick-option');
 if(o)pickValue(o.dataset.value);else if(e.target.id==='pickModal'||e.target.closest('#closePick'))closePick(true);
});
pickCard=makeSheet($('#pickModal .pick-card'),{list:$('#pickList'),head:'.modes-handle,.pick-title',on:()=>modesSheet()&&pickOpen(),part:h=>h<500?h:h*.6,close:()=>closePick()});
// a phone turned keeps its sheet; the window goes, as what it hung from has moved
addEventListener('resize',()=>{if(pickOpen()&&!modesSheet())closePick();else pickCard.fit()});
