// The VAT, Percent (discount, % change, tip), Interest (loan, savings), Fuel and Energy tools: their fields, saved values, calculations and keypad input.
// (Their charts are in charts.js.)
// What was typed in a tool is forgotten when the mode changes (resetModeInput in ui.js) and isn't kept across visits;
// only the choices are saved: VAT add/remove, the kind in Percent and Interest, the unit category and units picked, the Units side.
const TOOLS_KEY='uc-tools';
let unitPick={};// last chosen from/to units per unit category
function saveTools(){
 const cat=$('#unitCategory')?.value,from=$('#unitFrom')?.value,to=$('#unitTo')?.value;
 if(cat&&units[cat]&&units[cat][from]!==undefined&&units[cat][to]!==undefined)unitPick[cat]={from,to};
 store.set(TOOLS_KEY,JSON.stringify({vatAction,kinds:toolKind,dateCount,xf:xfUnit,units:{category:window._unitCategory||'length',pick:unitPick,source:unitSource}}));
}
function loadTools(){
 try{
  const s=JSON.parse(store.get(TOOLS_KEY)||'null');if(!s||typeof s!=='object')return;
  if(TOGGLES.vat.options.includes(s.vatAction))vatAction=s.vatAction;
  const kinds=s.kinds||{pct:s.pctAction};// pctAction: saved by 0.7.x
  Object.keys(KIND_FIELDS).forEach(m=>{if(KIND_FIELDS[m][kinds?.[m]])toolKind[m]=kinds[m]});
  if(s.dateCount==='work')dateCount='work';
  xfSetUnits(s.xf);// Transfer's units (transfer.js)
  const u=s.units;if(!u||typeof u!=='object')return;
  if(units[u.category])window._unitCategory=u.category;
  if(u.pick&&typeof u.pick==='object')Object.entries(u.pick).forEach(([c,p])=>{if(units[c]&&units[c][p?.from]!==undefined&&units[c][p?.to]!==undefined)unitPick[c]={from:p.from,to:p.to}});
  if(u.source==='from'||u.source==='to')unitSource=unitActiveInput=u.source;
 }catch{}
}

function renderToolDisplay(){refreshSide();
 const d=$('#calculatorDisplay');
 d.classList.add('tool-display');
 d.classList.remove('calculated');
 $('#howButton').classList.toggle('hidden',!toolResult?.how);
 $('#chartButton')?.classList.toggle('hidden',!toolChartAvailable());
 $('#chartButton')?.setAttribute('aria-label',t('chart'));
 renderDateBar();syncUndo();
 $('#result').textContent=toolResult?.main||'0';
 $('#result').classList.toggle('long-value',String(toolResult?.main??'').length>18);
 d.classList.toggle('tool-empty',!toolResult);
 renderSplit();
 fitDisplayText($('#result'),24);
}
// The line above the result, and the bar under it showing what the result is made of (net + VAT, loan + interest). The kinds
// in SPLITS have the bar, empty until there is a result, so nothing moves while typing; where it would make the keys small
// fitLayout leaves it out (.fit-no-split) and the line says it in words. A result's split: {title, parts: [[name, number], …]}.
const SPLITS={vat:['noVat','vatWord'],'pct:discount':['youPay','youSave'],'pct:tip':['bill','tipAmount'],'loan:loan':['loanWord','interestTotal'],'loan:payoff':['loanWord','interestTotal'],'loan:savings':['deposits','interestTotal']};
const splitNames=()=>SPLITS[mode]||SPLITS[mode+':'+toolKind[mode]];
function renderSplit(){
 const d=$('#calculatorDisplay'),names=splitNames(),shown=!!names&&!$('#calculatorCard').classList.contains('fit-no-split'),split=shown?toolResult?.split:null;
 $('#expression').textContent=split?split.title:toolResult?.detail??'';
 let box=d.querySelector('.split');
 if(!box){if(!names)return;$('#result').insertAdjacentHTML('afterend','<div class="split"><div class="split-bar" aria-hidden="true"><i></i><i></i></div><div class="split-key"></div></div>');box=d.querySelector('.split')}
 box.classList.toggle('hidden',!names);box.classList.toggle('empty',!split);if(!names)return;
 const parts=split?split.parts:names.map(k=>[t(k)]),sum=parts.reduce((a,p)=>a+Math.abs(p[1]||0),0);
 box.querySelectorAll('.split-bar i').forEach((el,i)=>{el.style.flexGrow=sum?Math.abs(parts[i][1])/sum:1;el.style.display=sum&&!parts[i][1]?'none':''});// a part of 0 has no bar
 box.querySelector('.split-key').innerHTML=parts.map(p=>'<span>'+esc(p[0])+(p.length>1?' <b>'+esc(money(p[1]))+'</b>':'')+'</span>').join('');
 fitSplit(box);
}
// Long amounts: a smaller font, then each amount under its name
function fitSplit(box){
 const key=box.querySelector('.split-key'),cut=()=>key.scrollWidth>key.clientWidth;
 key.style.fontSize='';box.classList.remove('two');if(!key.clientWidth)return;
 for(let px=12.5;px>=11.5&&cut();px-=.5)key.style.fontSize=px+'px';
 if(cut()){key.style.fontSize='';box.classList.add('two')}
}
const FIELD_EXAMPLES={fuelD:'250',fuelC:'7,2',fuelP:'1,85',energyP:'100',energyH:'8',energyD:'30',energyR:'0,20',energyK:'250',amount:'100',vatRate:'24%',pctOfRate:'12%',pctOfNum:'540',pctPrice:'80',pctOff:'25%',pctFrom:'80',pctTo:'100',tipBill:'60',tipRate:'10%',tipPeople:'1',loanAmount:'10.000',payAmount:'10.000',payRate:'4%',payMonthly:'300',loanRate:'4%',loanYears:'5',saveStart:'1.000',saveMonthly:'100',saveRate:'3%',saveYears:'10',dateDays:'30',netIp:'192.168.1.10',netPrefix:'24',netHosts:'50',value:'10',
 numA:'48',numB:'18',numC:'',numN:'360',eqA:'1',eqB:'-3',eqC:'2',sxA1:'2',sxB1:'1',sxC1:'5',sxA2:'1',sxB2:'-1',sxC2:'1',statX:'12,5',progDec:'255',progHex:'FF',progBin:'1111 1111',progOct:'377',
 hrFrom:'08:45',hrTo:'17:20',hrBreak:'30',hrPay:'8,50',hrMon:'8:00',hrTue:'7:30',hrWed:'',hrThu:'',hrFri:'',hrSat:'',hrSun:'',
 cmpP1:'2,49',cmpP2:'3,89',cmpP3:'',cmpW1:()=>xfExample('cmpW1'),cmpW2:()=>xfExample('cmpW2'),cmpW3:'',cmpV1:()=>xfExample('cmpV1'),cmpV2:()=>xfExample('cmpV2'),cmpV3:'',cmpN1:'6',cmpN2:'10',cmpN3:'',
 xfSize:()=>xfExample('xfSize'),xfSpeed:()=>xfExample('xfSpeed'),xfTime:()=>xfExample('xfTime'),xfLoss:'0%'};// Transfer's follow the unit picked (transfer.js)
let vatAction='add';
const liveToolNumber=id=>{const raw=normalizeNumericInput(fieldValue(id));if(raw==='')return null;const n=Number(raw);return Number.isFinite(n)?n:null};
// On phones the fields are filled only from the app's own keypad, so the native keyboard never opens.
const field=(id,label)=>{const value=toolState[mode]?.inputs?.[id]??'';
 if(FIELD_TYPE[id]==='date'&&ownCalendar())return datePickHtml(id,label,value);// a computer: the app's calendar (dates.js)
 if(FIELD_TYPE[id]==='date')return '<label class="tool-field"><span>'+esc(label)+'</span><input id="'+id+'" type="date" min="1000-01-01" max="9999-12-31" value="'+esc(value)+'" data-date-input="true"></label>';const touch=isMobileDevice();return '<label class="tool-field"><span'+(FIELD_SHORT[id]?' data-short="'+esc(FIELD_SHORT[id][lang==='el'?0:1])+'"':'')+'>'+esc(label)+'</span><input id="'+id+'" type="text" inputmode="'+(touch?'none':'decimal')+'"'+(touch?' readonly':'')+' autocomplete="off" spellcheck="false" value="'+esc(value)+'" placeholder="'+esc(String(typeof FIELD_EXAMPLES[id]==='function'?FIELD_EXAMPLES[id]():FIELD_EXAMPLES[id]??''))+'" data-tool-input="true"></label>'};
function setActiveToolInput(input){toolActiveInput=input||null;$$('#toolPanel input[data-tool-input]').forEach(i=>i.classList.toggle('tool-active',i===toolActiveInput));
 // the , key is ± for a whole number that may be negative (Dates' days), dimmed for other fields without decimals (People)
 const k=$('#keypad .tool-key[data-value=","]'),type=toolActiveInput&&FIELD_TYPE[toolActiveInput.id];
 if(mode==='prog')progDimKeys(toolActiveInput);// Programmer: the digits this base hasn't got
 if(k){k.textContent=type==='int'?'±':type==='time'?':':type==='ip'||type==='mask'?'.':',';k.classList.toggle('key-off',!!type&&!['int','ip','mask','time'].includes(type))}}
function setToolResult(main,detail='',how=null,split=null){toolResult={main,detail,how,split};if(toolState[mode])toolState[mode].result=toolResult;howData=how;renderToolDisplay();}
// Tools with kinds on a switch above their fields (Percent, Interest): each kind has its own fields.
// Tip has defaults like the VAT rate. People is a whole number. The tip's three short fields share one row.
const KIND_FIELDS={pct:{of:['pctOfRate','pctOfNum'],discount:['pctPrice','pctOff'],change:['pctFrom','pctTo'],tip:['tipBill','tipRate','tipPeople']},
 loan:{loan:['loanAmount','loanRate','loanYears'],payoff:['payAmount','payRate','payMonthly'],savings:['saveStart','saveMonthly','saveRate','saveYears']},
 dates:{between:['dateFrom','dateTo'],add:['dateStart','dateDays']},
 net:{subnet:['netIp','netPrefix'],hosts:['netHosts']},
 numbers:{gcd:['numA','numB','numC'],factors:['numN']},
 equation:{quad:['eqA','eqB','eqC'],sys2:['sxA1','sxB1','sxC1','sxA2','sxB2','sxC2']},
 energy:{device:['energyP','energyH','energyD','energyR'],kwh:['energyK','energyR']},// Energy: a device's use, or kWh you already know (from the bill or a meter)
 hours:{shift:['hrFrom','hrTo','hrBreak','hrPay'],sum:['hrMon','hrTue','hrWed','hrThu','hrFri','hrSat','hrSun','hrPay']},
 compare:{weight:['cmpP1','cmpW1','cmpP2','cmpW2','cmpP3','cmpW3'],volume:['cmpP1','cmpV1','cmpP2','cmpV2','cmpP3','cmpV3'],pieces:['cmpP1','cmpN1','cmpP2','cmpN2','cmpP3','cmpN3']},// a product to a column
 transfer:{time:['xfSize','xfSpeed','xfLoss'],size:['xfSpeed','xfTime','xfLoss'],speed:['xfSize','xfTime','xfLoss']}};// Transfer: the one of the three that is missing is worked out
const KIND_LABELS={pct:['pctOf','pctDiscount','pctChange','pctTip'],loan:['loanLoan','loanPayoff','loanSavings'],dates:['dateBetween','dateAdd'],net:['netKindSubnet','netKindHosts'],numbers:['numKindGcd','numKindFactors'],equation:['eqKindQuad','eqKindSys'],energy:['energyKindDevice','energyKindKwh'],transfer:['xfKindTime','xfKindSize','xfKindSpeed'],hours:['hrKindShift','hrKindSum'],compare:['cmpKindWeight','cmpKindVolume','cmpKindPieces']};
const ONE_ROW_KINDS=new Set(['tip','gcd','quad','sys2']);// three fields to a row (sys2: two rows of a₁ b₁ c₁ / a₂ b₂ c₂)
const KIND_COLS={sum:4,weight:3,volume:3,pieces:3};// fields to a row sideways, when not all of them (sys2 has all six in one row)
let toolKind={pct:'of',loan:'loan',dates:'between',net:'subnet',numbers:'gcd',equation:'quad',energy:'device',transfer:'time',hours:'shift',compare:'weight'};
let dateCount='all';// Dates: count all days, or working days only
const kindFields=(m=mode)=>KIND_FIELDS[m]?.[toolKind[m]]||[];
const TOOL_DEFAULTS={net:{netPrefix:'24'},vat:{vatRate:'24'},dates:{dateFrom:()=>isoDate(todayNumber()),dateStart:()=>isoDate(todayNumber())}};
// Fields that aren't plain numbers: 'count' (People: digits only), 'int' (whole, may be negative: Dates' days; the
// , key becomes ±), 'date' (the device's own date picker, <input type="date">, value YYYY-MM-DD; not typed on the keypad).
// 'time' (Hours: 08:45; the , key types the colon, which mostly comes by itself, hours.js).
// 'ip' and 'mask' (Subnet: digits and dots, 1.2.3.4; a mask field also takes a prefix like 24; the , key types a dot).
const FIELD_TYPE={progDec:'base',progHex:'base',progBin:'base',progOct:'base',numA:'count',numB:'count',numC:'count',numN:'count',tipPeople:'count',dateDays:'int',dateFrom:'date',dateTo:'date',dateStart:'date',netIp:'ip',netPrefix:'mask',netHosts:'count',hrBreak:'count',hrFrom:'time',hrTo:'time',hrMon:'time',hrTue:'time',hrWed:'time',hrThu:'time',hrFri:'time',hrSat:'time',hrSun:'time',cmpN1:'count',cmpN2:'count',cmpN3:'count'};
const timeField=id=>FIELD_TYPE[id]==='time';
const dottedField=id=>FIELD_TYPE[id]==='ip'||FIELD_TYPE[id]==='mask';
// A shorter label for when the long one doesn't fit on its line (sideways, the fields share one row): fitShortLabels.
const FIELD_SHORT={saveStart:['Αρχικά','Start'],saveRate:['Τόκος %','Rate %'],loanRate:['Τόκος %','Rate %'],payRate:['Τόκος %','Rate %'],xfLoss:['Απώλ. %','Loss %'],progDec:['DEC','DEC'],progHex:['HEX','HEX'],progBin:['BIN','BIN'],progOct:['OCT','OCT'],fuelD:['Απόσταση','Distance'],fuelC:['L/100 km','L/100 km'],fuelP:['Τιμή / L','Price / L'],energyP:['Ισχύς (W)','Power (W)'],
 energyH:['Ώρες/ημ.','Hours/day'],energyD:['Ημέρες','Days'],energyR:['€/kWh','€/kWh'],energyK:['kWh','kWh'],payMonthly:['Δόση/μήνα','Per month'],
 pctPrice:['Τιμή','Price'],tipRate:['Φιλοδ. %','Tip %'],saveMonthly:['Τον μήνα','Monthly'],loanAmount:['Δάνειο','Loan'],payAmount:['Δάνειο','Loan'],hrBreak:['Διάλειμμα','Break'],hrPay:['€/ώρα','€/hour'],
 cmpW1:['Ποσ. Α','Amt A'],cmpW2:['Ποσ. Β','Amt B'],cmpW3:['Ποσ. Γ','Amt C'],cmpV1:['Ποσ. Α','Amt A'],cmpV2:['Ποσ. Β','Amt B'],cmpV3:['Ποσ. Γ','Amt C']};
// Each label shows its long text, or its short one if the long one is cut (only one-line labels can be cut: sideways).
function fitShortLabels(){
 for(const s of document.querySelectorAll('#toolPanel .tool-field span,#toolPanel .seg-toggle button')){
  if(s.dataset.label!=null||s.classList.contains('limit-hint'))continue;// showing "Up to 50%" (refuseLimit)
  if(s.dataset.short!=null){const long=s.dataset.long??t(s.closest('.tool-field').querySelector('input')?.id);if(s.textContent!==long)s.textContent=long}
  s.style.fontSize='';
  if(!s.offsetParent||!labelCut(s))continue;
  if(s.dataset.short!=null&&!s.matches('button'))s.textContent=s.dataset.short;
  // still too long (a wider font than expected, a narrow phone): a little smaller, never cut
  for(let px=11.5;px>=9.5&&labelCut(s);px-=.5)s.style.fontSize=px+'px';
  if(s.matches('button')&&s.dataset.short!=null&&labelCut(s)){s.textContent=s.dataset.short;s.style.fontSize='';for(let px=11.5;px>=9.5&&labelCut(s);px-=.5)s.style.fontSize=px+'px'}// a switch: smaller first, the short text only if that isn't enough
 }
}
// is the label's (or switch button's) text wider than its box? (measured exactly: scrollWidth rounds, so a text cut by under a pixel looked whole)
function labelCut(s){const r=document.createRange();r.selectNodeContents(s);const cs=getComputedStyle(s),pad=(parseFloat(cs.paddingLeft)+parseFloat(cs.paddingRight))*(window.__uiZoom||1);return r.getBoundingClientRect().width>s.getBoundingClientRect().width-pad+.5}
// Besides the 15 digits, these fields have a sensible top: a key that would go past it is refused, and for a moment
// the field's label says how far it goes (refuseLimit). [max, unit]
const FIELD_MAX={vatRate:[50,'%'],pctOff:[100,'%'],tipRate:[100,'%'],loanRate:[50,'%'],payRate:[50,'%'],saveRate:[50,'%'],
 loanYears:[100,''],saveYears:[100,''],energyH:[24,''],energyD:[36500,''],fuelC:[100,''],xfLoss:[99,'%'],hrBreak:[1440,' min']};
// Fields where a negative number makes no sense: − is refused there (VAT's amount and % change's values may be negative).
const POSITIVE_FIELDS=new Set(['fuelD','fuelC','fuelP','energyP','energyH','energyD','energyR','energyK','vatRate','pctPrice','pctOff','tipBill','tipRate',
 'loanAmount','loanRate','loanYears','payAmount','payRate','payMonthly','saveStart','saveMonthly','saveRate','saveYears','xfSize','xfSpeed','xfTime','xfLoss',
 'hrPay','cmpP1','cmpP2','cmpP3','cmpW1','cmpW2','cmpW3','cmpV1','cmpV2','cmpV3']);
const noDecimalField=id=>!!FIELD_TYPE[id]&&!dottedField(id),noSignField=id=>(!!FIELD_TYPE[id]&&FIELD_TYPE[id]!=='int')||POSITIVE_FIELDS.has(id);
// Number fields show thousands as they are typed, like the rest of the app: 10000 -> 10.000. In them a dot is always a
// thousands dot and the comma the decimal; fieldValue is the text without the dots, for reading the number.
const groupedField=id=>!dottedField(id)&&!timeField(id)&&FIELD_TYPE[id]!=='date';
const fieldValue=id=>{const v=$('#'+id)?.value??'';return groupedField(id)?v.replace(/\./g,''):v};
function groupDigits(s){const m=/^(-?)(\d*)(,\d*)?$/.exec(s);return m?m[1]+m[2].replace(/\B(?=(\d{3})+(?!\d))/g,'.')+(m[3]??''):s}
// Pasted: "1.234,5" and "1.234.567" have thousands dots; "12.5" (one dot, not three digits after it) is a decimal point.
// A number readPastedNumber understands comes back in the fields' own form (-1234,5); anything else as before.
function pastedNumber(s){const n=readPastedNumber(s);if(n)return (n.neg?'-':'')+n.int+(n.frac?','+n.frac:'');s=s.replace(/\s/g,'');if(s.includes(','))return s.replace(/\./g,'');const p=s.split('.');return p.length===2&&!/^\d{3}$/.test(p[1])?p.join(','):s.replace(/\./g,'')}
// A key past a field's top: the usual shake, and the label says "Up to 50%" for a moment.
function refuseLimit(input,[max,unit]){
 refuseKey(input);
 const s=input.closest('.tool-field')?.querySelector('span');if(!s)return;
 if(s.dataset.label==null)s.dataset.label=s.textContent;
 s.textContent=t('upTo').replace('{v}',groupDigits(String(max))+unit);s.classList.add('limit-hint');
 // screen readers hear it too (a shake alone says nothing)
 let say=$('#srNote');if(!say){say=document.createElement('div');say.id='srNote';say.className='sr-only';say.setAttribute('aria-live','polite');document.body.appendChild(say)}
 say.textContent='';requestAnimationFrame(()=>say.textContent=s.textContent);
 clearTimeout(s._limit);s._limit=setTimeout(()=>{s.textContent=s.dataset.label;delete s.dataset.label;s.classList.remove('limit-hint')},1800);
}
function fillToolDefaults(m){const d=TOOL_DEFAULTS[m];if(d&&toolState[m])Object.entries(d).forEach(([id,v])=>{if(!toolState[m].inputs[id])toolState[m].inputs[id]=typeof v==='function'?v():v})}
// Segmented switches (VAT add/remove, Percent discount/change/tip) work like iOS: tap a side, drag the thumb, or swipe.
const TOGGLES={vat:{options:['add','remove'],labels:['addVat','removeVat'],get:()=>vatAction,set:v=>setVatAction(v)}};
Object.keys(KIND_FIELDS).forEach(m=>{TOGGLES[m]={options:Object.keys(KIND_FIELDS[m]),labels:KIND_LABELS[m],get:()=>toolKind[m],set:v=>setToolKind(m,v)}});
// A switch button's shorter text, for when the long one doesn't fit even at 9,5px (Percent's four kinds on a 320px phone in Greek)
const SWITCH_SHORT={pctTip:['Φιλοδ.','Tip'],pctChange:['Μεταβ.','Change'],pctDiscount:['Έκπτ.','Discount']};
function toggleHtml(name,top){
 const c=TOGGLES[name];
 return '<div class="seg-toggle'+(top?' seg-top':'')+'" role="radiogroup" data-toggle="'+name+'" style="--n:'+c.options.length+'"><span class="seg-thumb" aria-hidden="true"></span>'+c.options.map((v,i)=>{const k=c.labels[i],sh=SWITCH_SHORT[k]?.[lang==='el'?0:1],long=esc(t(k));return '<button type="button" role="radio" data-choice="'+v+'"'+(sh?' data-short="'+esc(sh)+'" data-long="'+long+'" aria-label="'+long+'"':'')+'>'+long+'</button>'}).join('')+'</div>';
}
function renderToggles(){
 $$('#toolPanel .seg-toggle').forEach(tg=>{
  const c=TOGGLES[tg.dataset.toggle];if(!c)return;const cur=c.get();
  tg.style.setProperty('--i',String(Math.max(0,c.options.indexOf(cur))));tg.dataset.active=cur;
  tg.querySelectorAll('[data-choice]').forEach(b=>{const on=b.dataset.choice===cur;b.classList.toggle('active',on);b.setAttribute('aria-checked',String(on))});
 });
}
function setVatAction(next){if(!TOGGLES.vat.options.includes(next))return;vatAction=next;renderToggles();window._runVat?.(vatAction==='add');saveTools()}
function setToolKind(m,next){
 if(!KIND_FIELDS[m]?.[next]||next===toolKind[m])return;
 if(mode===m)recordModeHistory();
 // like changing mode: the kind you leave starts over
 kindFields(m).forEach(id=>delete toolState[m].inputs[id]);
 toolKind[m]=next;renderToggles();
 if(mode===m){fillToolDefaults(m);renderKindFields();if(m==='net'){renderNetDetails(null);fitLayout()}if(m==='dates'){renderToolKeypad();setActiveToolInput(toolActiveInput);fitLayout()}runActiveTool()}
 saveTools();
}
// The switch and the fields of a tool with kinds. Changing kind replaces only the fields, so the switch keeps its slide animation.
// In landscape a kind's fields share one row (--f fields), so the switch above them still fits beside the keypad.
const kindGridClass=()=>'tool-grid kind-grid'+(ONE_ROW_KINDS.has(toolKind[mode])?' cols-3':'')+(mode==='transfer'?' xf-grid':mode==='compare'?' cmp-grid':toolKind[mode]==='sum'?' cols-4':'');
// Equations: the form being solved, above its fields
const EQ_FORMS={quad:'ax² + bx + c = 0',sys2:'a₁x + b₁y = c₁  ·  a₂x + b₂y = c₂'};
const eqFormHtml=()=>mode==='equation'?'<p class="eq-form" id="eqForm">'+EQ_FORMS[toolKind.equation]+'</p>':'';
const kindCols=()=>KIND_COLS[toolKind[mode]]||kindFields().length;
function kindPanelHtml(){return toggleHtml(mode,true)+eqFormHtml()+'<div class="'+kindGridClass()+'" style="--f:'+kindCols()+'">'+kindFieldsHtml()+'</div>'+(mode==='net'?'<div id="netDetails" class="net-details"></div>':mode==='compare'?'<div id="cmpDetails" class="cmp-details"></div>':'')}
function kindFieldsHtml(){return kindFields().map(id=>XF_KIND[id]?xfFieldHtml(id):field(id,t(id))).join('')}// Transfer, Compare: a number with its unit (transfer.js)
function renderKindFields(){
 const grid=$('#toolPanel .tool-grid');if(!grid||!KIND_FIELDS[mode])return;
 grid.innerHTML=kindFieldsHtml();grid.className=kindGridClass();grid.style.setProperty('--f',String(kindCols()));
 const form=$('#eqForm');if(form)form.textContent=EQ_FORMS[toolKind.equation];
 $$('#toolPanel input[data-tool-input]').forEach(i=>fitDisplayText(i,11));
 setActiveToolInput($('#toolPanel input[data-tool-input]'));
 fitLayout();
}
function setupToggleSlide(){
 const panel=$('#toolPanel');let drag=null,suppressClick=false;
 const Z=()=>window.__uiZoom||1;
 const stepOf=tg=>{const b=tg.querySelectorAll('[data-choice]');return b.length>1?b[1].offsetLeft-b[0].offsetLeft:0};
 panel.addEventListener('pointerdown',e=>{
   const tg=e.target.closest('.seg-toggle');if(!tg||e.button>0)return;
   const c=TOGGLES[tg.dataset.toggle];if(!c)return;
   const step=stepOf(tg),index=Math.max(0,c.options.indexOf(c.get()));
   drag={tg,c,id:e.pointerId,x0:e.clientX/Z(),lastX:e.clientX/Z(),lastT:performance.now(),v:0,step,range:step*(c.options.length-1),index,start:step*index,moved:false};
   // Capture only once a drag starts: capturing on pointerdown sends the click to the toggle instead of the button, so a plain click did nothing.
 });
 panel.addEventListener('pointermove',e=>{
   if(!drag||e.pointerId!==drag.id)return;
   const cx=e.clientX/Z(),dx=cx-drag.x0;
   if(!drag.moved&&Math.abs(dx)<6)return;
   if(!drag.moved)drag.tg.setPointerCapture?.(e.pointerId);
   drag.moved=true;drag.tg.classList.add('sliding');
   const now=performance.now();drag.v=(cx-drag.lastX)/Math.max(1,now-drag.lastT);drag.lastX=cx;drag.lastT=now;
   const pos=Math.max(0,Math.min(drag.range,drag.start+dx));
   drag.tg.style.setProperty('--seg-x',pos+'px');
   e.preventDefault();
 });
 const finish=e=>{
   if(!drag||e.pointerId!==drag.id)return;
   const d=drag;drag=null;d.tg.classList.remove('sliding');
   if(!d.moved||!d.step)return; // a plain tap: the click handler picks the side
   // Use the last tracked position: pointerup coordinates are not reliable on every touch device.
   const dx=d.lastX-d.x0,pos=Math.max(0,Math.min(d.range,d.start+dx)),recent=performance.now()-d.lastT<100;
   // A quick flick or a clear swipe (>30px) moves at least one place that way; otherwise the place the thumb is closest to.
   let i=Math.round(pos/d.step);
   if(recent&&Math.abs(d.v)>0.5)i=d.v>0?Math.max(i,d.index+1):Math.min(i,d.index-1);
   else if(Math.abs(dx)>30&&i===d.index)i=d.index+Math.sign(dx);
   i=Math.max(0,Math.min(d.c.options.length-1,i));
   d.tg.style.removeProperty('--seg-x');
   suppressClick=true;setTimeout(()=>{suppressClick=false},0);
   d.c.set(d.c.options[i]);renderToggles();
 };
 panel.addEventListener('pointerup',finish);
 panel.addEventListener('pointercancel',finish);
 panel.addEventListener('click',e=>{if(suppressClick&&e.target.closest('.seg-toggle')){e.stopImmediatePropagation();e.preventDefault()}},true);
 panel.addEventListener('keydown',e=>{
   const tg=e.target.closest('.seg-toggle');if(!tg||(e.key!=='ArrowLeft'&&e.key!=='ArrowRight'))return;
   const c=TOGGLES[tg.dataset.toggle];if(!c)return;e.preventDefault();
   const i=Math.max(0,Math.min(c.options.length-1,c.options.indexOf(c.get())+(e.key==='ArrowRight'?1:-1)));
   c.set(c.options[i]);tg.querySelector('[data-choice="'+c.options[i]+'"]')?.focus();
 });
}
// A field as an exact fraction (null if empty or not a number yet).
function ratField(id){
 const r=normalizeNumericInput(fieldValue(id));
 if(!/^-?\d*\.?\d+$/.test(r)&&!/^-?\d+\.?$/.test(r))return null;
 return ratFromString(r.replace(/\.$/,''));
}
// numbers multiplied exactly and rounded to the cent (a float's 20,474999 would round down)
const centsOf=(...v)=>ratToNumber(ratCents(v.map(ratFromFloat).reduce(ratMul)));
const ratCents=x=>ratFromString(ratToRoundedDecimal(x,2));
// Rounded up to the cent, so the shares always cover the bill.
const ratCentsUp=x=>{const n=x.n*100n;let q=n/x.d;if(n%x.d!==0n&&n>0n)q++;return rat(q,100n)};
// VAT the way invoices do it: the VAT amount is rounded to cents and the total is net + VAT, so the numbers always add up.
// Exact fractions, so no floating-point rounding surprises. Used by the VAT tool and its chart. null if a field is empty.
// R: the rate typed, or another one (the chart shows the amount at every Greek rate)
function vatNumbers(add=vatAction==='add',R=ratField('vatRate'),A=ratField('amount')){
 const hundred=rat(100n);
 if(!A||!R)return null;
 const factor=ratAdd(rat(1n),ratDiv(R,hundred));if(factor.n===0n)return null;
 const cents=ratCents;
 let net,tax,total;
 if(add){net=A;tax=cents(ratDiv(ratMul(A,R),hundred));total=ratAdd(net,tax)}
 else{total=A;net=cents(ratDiv(A,factor));tax=ratSub(total,net)}
 const n=ratToNumber;
 return{amount:n(A),rate:n(R),net:n(net),tax:n(tax),total:n(total)};
}
// Interest's numbers, for its result and its chart; null until the fields make sense.
// Loan: equal monthly payments (rounded to cents) over Years × 12 months. Savings: interest added every month,
// deposits at the end of each month; an empty starting amount or monthly deposit counts as 0.
function loanNumbers(){
 const n=liveToolNumber,kind=toolKind.loan;
 if(kind==='payoff')return payoffNumbers();
 const R=n(kind==='loan'?'loanRate':'saveRate'),Y=n(kind==='loan'?'loanYears':'saveYears');
 if(R===null||Y===null||R<0)return null;
 const months=Math.round(Y*12),i=R/100/12;
 if(months<1||months>1200)return null;
 const cents=x=>Math.round(x*100)/100;
 if(kind==='loan'){
  const P=n('loanAmount');if(P===null||P<=0)return null;
  const pay=cents(i?P*i/(1-Math.pow(1+i,-months)):P/months),total=i?Math.max(P,cents(pay*months)):P;// at 0% nothing is added
  return {kind,P,R,Y,months,i,pay,total,interest:cents(total-P)};
 }
 const S=n('saveStart')??0,D=n('saveMonthly')??0;
 if(S===0&&D===0)return null;
 const grow=m=>{const g=Math.pow(1+i,m);return S*g+(i?D*(g-1)/i:D*m)};
 const fromStart=cents(S*Math.pow(1+i,months)),final=cents(grow(months)),fromDeposits=cents(final-fromStart),deposited=cents(S+D*months);
 return {kind,S,D,R,Y,months,i,fromStart,fromDeposits,final,deposited,interest:cents(final-deposited),grow};
}
// Payoff time: how many monthly payments of a given amount pay a loan off. The last one is smaller.
// {never:true} when the payment doesn't even cover the first month's interest (or it would take over 100 years).
function payoffNumbers(){
 const n=liveToolNumber,P=n('payAmount'),R=n('payRate'),M=n('payMonthly');
 if(P===null||R===null||M===null||P<=0||M<=0||R<0)return null;
 const i=R/100/12,cents=x=>Math.round(x*100)/100;
 if(i&&M<=P*i)return {kind:'payoff',never:true,P,R,M,i};
 const exact=i?-Math.log(1-P*i/M)/Math.log(1+i):P/M,months=Math.max(1,Math.ceil(exact-1e-9));
 if(months>1200)return {kind:'payoff',never:true,long:true,P,R,M,i};
 const g=Math.pow(1+i,months-1),left=i?P*g-M*(g-1)/i:P-M*(months-1),last=cents(left*(1+i));
 const total=cents(M*(months-1)+last);
 return {kind:'payoff',P,R,M,i,exact,months,last,total,interest:cents(total-P)};
}
// 38 months -> "3 years, 2 months"
function monthsText(m){
 const el=lang==='el',y=Math.floor(m/12),r=m%12,w=(k,v)=>fmt(v)+' '+(el?{y:['χρόνος','χρόνια'],m:['μήνας','μήνες']}:{y:['year','years'],m:['month','months']})[k][v===1?0:1];
 return [y&&w('y',y),(r||!y)&&w('m',r)].filter(Boolean).join(', ');
}
function bindTools(){
 // Money is shown in cents; litres, kWh and per-km prices with a few decimals.
 // (from 10¹⁵ up, the power-of-ten form, as in the calculator)
 const num=d=>v=>Math.abs(v)>=1e15||!Number.isFinite(v)?numScientific(v):new Intl.NumberFormat(NUMBER_LOCALE,{maximumFractionDigits:d}).format(v);
 const L=num(2),kWh=num(3),perKm=num(3);
 const fuelCalculate=()=>{
  const d=liveToolNumber('fuelD'),c=liveToolNumber('fuelC'),p=liveToolNumber('fuelP');
  if(d===null||c===null||p===null||d===0){setToolResult('','',null);return}
  const used=d*c/100,cost=centsOf(d,c,p,.01);
  const how={formula:fmt(d)+' km × '+fmt(c)+' L/100 km × '+fmt(p)+' €/L',steps:[
   {title:lang==='el'?'Υπολόγισε τα λίτρα':'Calculate fuel used',text:fmt(d)+' × '+fmt(c)+' ÷ 100 = '+L(used)+' L'},
   {title:lang==='el'?'Υπολόγισε το κόστος':'Calculate cost',text:L(used)+' L × '+fmt(p)+' €/L = '+money(cost)},
   {title:lang==='el'?'Κόστος ανά km':'Cost per km',text:money(cost)+' ÷ '+fmt(d)+' km = '+perKm(cost/d)+' €/km'}],result:money(cost)};
  setToolResult(money(cost),t('fuelResult')+': '+L(used)+' L · '+t('costKm')+': '+perKm(cost/d)+' €/km',how)
 };
 window._runFuel=fuelCalculate;
 const energyCalculate=()=>{
  if(toolKind.energy==='kwh'){
   // kWh you already know × the price, exact like Percent; money in cents
   const K=ratField('energyK'),R=ratField('energyR');
   if(!K||!R){setToolResult('','',null);return}
   const cost=ratToNumber(ratCents(ratMul(K,R))),line=fmt(K)+' kWh × '+fmt(R)+' €/kWh';
   const how={formula:line,steps:[{title:lang==='el'?'Υπολόγισε το κόστος':'Calculate cost',text:line+' = '+money(cost)}],result:money(cost)};
   setToolResult(money(cost),line,how);return;
  }
  const p=liveToolNumber('energyP'),hh=liveToolNumber('energyH'),d=liveToolNumber('energyD'),r=liveToolNumber('energyR');
  if([p,hh,d,r].some(x=>x===null)){setToolResult('','',null);return}
  const kwh=p/1000*hh*d,cost=centsOf(p,hh,d,r,.001);
  const how={formula:fmt(p)+' W ÷ 1000 × '+fmt(hh)+(lang==='el'?' ώρες/ημέρα × ':' h/day × ')+fmt(d)+(lang==='el'?' ημέρες':' days'),steps:[
   {title:lang==='el'?'Μετέτρεψε W σε kW':'Convert W to kW',text:fmt(p)+' W ÷ 1000 = '+fmt(p/1000)+' kW'},
   {title:lang==='el'?'Υπολόγισε την ενέργεια':'Calculate energy',text:fmt(p/1000)+' kW × '+fmt(hh)+' × '+fmt(d)+' = '+kWh(kwh)+' kWh'},
   {title:lang==='el'?'Υπολόγισε το κόστος':'Calculate cost',text:kWh(kwh)+' kWh × '+fmt(r)+' €/kWh = '+money(cost)}],result:money(cost)};
  setToolResult(money(cost),t('energyResult')+': '+kWh(kwh)+' kWh',how)
 };
 window._runEnergy=energyCalculate;
 const vat=add=>{
  const v=vatNumbers(add);
  if(!v){setToolResult('','',null);return}
  const {amount:aa,rate:r,net,tax,total}=v;
  const vatWord=lang==='el'?'ΦΠΑ':'VAT';
  const how={formula:add?money(aa)+' + '+fmt(r)+'% '+vatWord:money(aa)+(lang==='el'?' με ':' with ')+fmt(r)+'% '+vatWord,steps:add?[
   {title:lang==='el'?'Υπολόγισε τον ΦΠΑ':'Calculate VAT',text:fmt(aa)+' × '+fmt(r)+' ÷ 100 = '+money(tax)},
   {title:lang==='el'?'Πρόσθεσε τον ΦΠΑ':'Add VAT',text:money(aa)+' + '+money(tax)+' = '+money(total)}]:[
   {title:lang==='el'?'Αφαίρεσε τον ΦΠΑ':'Remove VAT',text:fmt(aa)+' ÷ (1 + '+fmt(r)+' ÷ 100) = '+money(net)},
   {title:lang==='el'?'Ποσό ΦΠΑ':'VAT amount',text:money(aa)+' − '+(net<0?'('+money(net)+')':money(net))+' = '+money(tax)}],result:money(add?total:net)};
  setToolResult(money(add?total:net),t('vatAmount')+': '+money(Math.abs(tax)),how,
   {title:t(add?'finalAmount':'noVat'),parts:[[t('noVat'),net],[t('vatWord')+' '+fmt(r)+'%',tax]]})
 };
 window._runVat=vat;
 // Percent: % of a number, discount, % change and tip, in exact fractions; money is rounded to cents as in VAT.
 const pct2=num(2),signed=(s,v)=>(v>0?'+':'')+s;
 const pct=()=>{
  const H=rat(100n),n=ratToNumber,el=lang==='el';
  if(toolKind.pct==='of'){// 12% of 540 = 64,8, a plain number (not money); also 540 ± 12% and "540 is 12% of what?"
   const R=ratField('pctOfRate'),X=ratField('pctOfNum');
   if(!R||!X){setToolResult('','',null);return}
   const part=ratDiv(ratMul(X,R),H),up=ratAdd(X,part),down=ratSub(X,part),r=fmt(R)+'%';
   const steps=[
    {title:el?'Το '+r+' του '+fmt(X):r+' of '+fmt(X),text:fmt(X)+' × '+fmt(R)+' ÷ 100 = '+fmt(part)},
    {title:el?'Συν '+r:'Plus '+r,text:fmt(X)+' + '+fmt(part)+' = '+fmt(up)},
    {title:el?'Μείον '+r:'Minus '+r,text:fmt(X)+' − '+fmt(part)+' = '+fmt(down)}];
   if(R.n!==0n)steps.push({title:el?'Το '+fmt(X)+' είναι το '+r+' ποιου αριθμού;':fmt(X)+' is '+r+' of what?',text:fmt(X)+' ÷ '+fmt(R)+' × 100 = '+fmt(ratDiv(ratMul(X,H),R))});
   setToolResult(fmt(part),'+'+r+' = '+fmt(up)+' · −'+r+' = '+fmt(down),{formula:r+' × '+fmt(X),steps,result:fmt(part)});return;
  }
  if(toolKind.pct==='discount'){
   const P=ratField('pctPrice'),D=ratField('pctOff');
   if(!P||!D){setToolResult('','',null);return}
   const off=ratCents(ratDiv(ratMul(P,D),H)),final=ratSub(P,off);
   const how={formula:money(n(P))+' − '+fmt(D)+'%',steps:[
    {title:el?'Υπολόγισε την έκπτωση':'Calculate the discount',text:fmt(P)+' × '+fmt(D)+' ÷ 100 = '+money(n(off))},
    {title:el?'Αφαίρεσέ την από την τιμή':'Take it off the price',text:money(n(P))+' − '+money(n(off))+' = '+money(n(final))}],result:money(n(final))};
   setToolResult(money(n(final)),t('youSave')+': '+money(n(off)),how,{title:t('finalPrice'),parts:[[t('youPay'),n(final)],[t('youSave'),n(off)]]});return;
  }
  if(toolKind.pct==='change'){
   const A=ratField('pctFrom'),B=ratField('pctTo');
   if(!A||!B||A.n===0n){setToolResult('','',null);return}
   const diff=ratSub(B,A),change=n(ratDiv(ratMul(diff,H),A.n<0n?rat(-A.n,A.d):A)),small=change&&pct2(change).replace('-','')==='0',shown=signed(small?fmt(ratFromFloat(change)):pct2(change),change)+'%',absA=fmt(A.n<0n?rat(-A.n,A.d):A);
   const how={formula:'('+fmt(B)+' − '+fmt(A)+') ÷ '+absA+' × 100',steps:[
    {title:el?'Η διαφορά':'The difference',text:fmt(B)+' − '+fmt(A)+' = '+fmt(diff)},
    {title:el?'Σε ποσοστό του αρχικού':'As a percentage of the first',text:fmt(diff)+' ÷ '+absA+' × 100 = '+shown}],result:shown};
   setToolResult(shown,t('difference')+': '+signed(fmt(diff),diff.n>0n?1:0),how);return;
  }
  // nothing is filled in: People left empty means one person (its grey hint says 1)
  const B=ratField('tipBill'),R=ratField('tipRate'),N=($('#tipPeople')?.value??'').trim()===''?rat(1n,1n):ratField('tipPeople');
  if(!B||!R||!N||N.d!==1n||N.n<1n){setToolResult('','',null);return}
  const tip=ratCents(ratDiv(ratMul(B,R),H)),total=ratAdd(B,tip),people=Number(N.n),each=people>1?ratCentsUp(ratDiv(total,N)):total;
  const steps=[
   {title:el?'Υπολόγισε το φιλοδώρημα':'Calculate the tip',text:fmt(B)+' × '+fmt(R)+' ÷ 100 = '+money(n(tip))},
   {title:el?'Πρόσθεσέ το στον λογαριασμό':'Add it to the bill',text:money(n(B))+' + '+money(n(tip))+' = '+money(n(total))}];
  if(people>1)steps.push({title:el?'Μοίρασέ το':'Split it',text:money(n(total))+' ÷ '+people+' = '+money(n(each))+(ratSub(ratMul(each,N),total).n!==0n?(el?' (στρογγυλεμένο προς τα πάνω, για να καλυφθεί ο λογαριασμός)':' (rounded up, so the bill is covered)'):'')});
  const how={formula:money(n(B))+' + '+fmt(R)+'%'+(people>1?' ÷ '+people:''),steps,result:money(n(each))};
  // Split: each person's share, with the total and the tip in it kept short so it fits one line on a phone.
  const detail=people>1?t('perPerson')+' · '+t('tipTotal')+': '+money(n(total))+' (+'+money(n(tip))+')':t('tipAmount')+': '+money(n(tip));
  setToolResult(money(n(each)),detail,how,{title:people>1?t('perPerson')+' · '+t('tipTotal')+': '+money(n(total)):t('tipTotal'),parts:[[t('bill'),n(B)],[t('tipAmount'),n(tip)]]});
 };
 window._runPct=pct;
 // Interest: a loan's monthly payment, or what savings grow to (interest added monthly).
 const loan=()=>{
  const v=loanNumbers(),el=lang==='el',pc=num(6);
  if(!v){setToolResult('','',null);return}
  const rateStep={title:el?'Μηνιαίο επιτόκιο (i)':'Monthly rate (i)',text:fmt(v.R)+'% ÷ 12 = '+pc(v.R/12)+'% →\uFE0E i = '+num(8)(v.i)};
  if(v.kind==='payoff'){
   if(v.never){setToolResult('—',v.long?(el?'Πάνω από 100 χρόνια':'More than 100 years'):t('payTooLow')+' ('+money(v.P*v.i)+')',null);return}
   const how={formula:money(v.P)+(el?' με ':' at ')+fmt(v.R)+'%, '+money(v.M)+(el?' τον μήνα':' a month'),steps:[rateStep,
    {title:el?'Μήνες':'Months',text:(v.i?'−ln(1 − '+money(v.P)+' × i ÷ '+money(v.M)+') ÷ ln(1 + i)':money(v.P)+' ÷ '+money(v.M))+' = '+pc(v.exact)+' →\uFE0E '+v.months},
    {title:el?'Η τελευταία δόση':'The last payment',text:money(v.last)},
    {title:el?'Σύνολο που πληρώνεις':'Total you pay',text:money(v.M)+' × '+(v.months-1)+' + '+money(v.last)+' = '+money(v.total)},
    {title:el?'Τόκοι':'Interest',text:money(v.total)+' − '+money(v.P)+' = '+money(v.interest)}],result:monthsText(v.months)};
   setToolResult(monthsText(v.months),(v.months===1?(el?'1 δόση':'1 payment'):t('paymentsN').replace('{n}',fmt(v.months)))+' · '+t('interestTotal')+': '+money(v.interest),how,
    {title:v.months===1?(el?'1 δόση':'1 payment'):t('paymentsN').replace('{n}',fmt(v.months)),parts:[[t('loanWord'),v.P],[t('interestTotal'),v.interest]]});return;
  }
  const monthsStep={title:el?'Μήνες':'Months',text:fmt(v.Y)+' × 12 = '+v.months};
  if(v.kind==='loan'){
   const how={formula:money(v.P)+(el?' με ':' at ')+fmt(v.R)+'% '+(el?'για ':'for ')+fmt(v.Y)+(el?' χρόνια':' years'),steps:[rateStep,monthsStep,
    {title:el?'Μηνιαία δόση':'Monthly payment',text:money(v.P)+(v.i?' × i ÷ (1 − (1 + i)'+supText('-'+v.months)+')':' ÷ '+v.months)+' = '+money(v.pay)},
    {title:el?'Σύνολο που πληρώνεις':'Total you pay',text:(v.i?money(v.pay)+' × '+v.months+' = ':'')+money(v.total)},
    {title:el?'Τόκοι':'Interest',text:money(v.total)+' − '+money(v.P)+' = '+money(v.interest)}],result:money(v.pay)};
   setToolResult(money(v.pay),t('perMonth')+' · '+t('interestTotal')+': '+money(v.interest),how,{title:t('perMonth'),parts:[[t('loanWord'),v.P],[t('interestTotal'),v.interest]]});return;
  }
  const how={formula:money(v.S)+' + '+money(v.D)+(el?' τον μήνα, ':' a month, ')+fmt(v.R)+'%, '+fmt(v.Y)+(el?' χρόνια':' years'),steps:[rateStep,monthsStep,
   {title:el?'Το αρχικό ποσό με τους τόκους':'The starting amount with interest',text:money(v.S)+' × (1 + i)'+supText(v.months)+' = '+money(v.fromStart)},
   {title:el?'Οι μηνιαίες καταθέσεις με τους τόκους':'The monthly deposits with interest',text:money(v.D)+(v.i?' × ((1 + i)'+supText(v.months)+' − 1) ÷ i':' × '+v.months)+' = '+money(v.fromDeposits)},
   {title:el?'Σύνολο':'Total',text:money(v.fromStart)+' + '+money(v.fromDeposits)+' = '+money(v.final)},
   {title:el?'Από αυτά, τόκοι':'Of which interest',text:money(v.final)+' − '+money(v.deposited)+' = '+money(v.interest)}],result:money(v.final)};
  setToolResult(money(v.final),t('ofWhichInterest')+': '+money(v.interest),how,{title:t('finalAmount'),parts:[[t('deposits'),v.deposited],[t('interestTotal'),v.interest]]});// deposits: in ? and the chart (one line on a phone)
 };
 window._runLoan=loan;
 populateUnits();
}
function renderToolKeypad(){
 // Dates "between" has only date pickers: the space of the keypad shows the details instead (dates.js)
 if(mode==='dates'&&toolKind.dates==='between'){$('#keypad').className='date-details';$('#keypad').innerHTML='';window._runDates?.();return}
 $('#keypad').className='tool-keypad';
 if(mode==='prog'){$('#keypad').classList.add('prog-keypad');$('#keypad').innerHTML=progKeypadHtml();return}// A–F, no C (prog.js)
 $('#keypad').innerHTML=
   '<button class="tool-key tool-utility" data-action="backspace" type="button" aria-label="'+esc(t('deleteKey'))+'">'+BACK_ICON+'</button><button class="tool-key tool-utility" data-action="clear-all" type="button">AC</button><button class="tool-key tool-utility" data-action="clear" type="button">C</button>'+
   '<button class="tool-key" data-value="7" type="button">7</button><button class="tool-key" data-value="8" type="button">8</button><button class="tool-key" data-value="9" type="button">9</button>'+
   '<button class="tool-key" data-value="4" type="button">4</button><button class="tool-key" data-value="5" type="button">5</button><button class="tool-key" data-value="6" type="button">6</button>'+
   '<button class="tool-key" data-value="1" type="button">1</button><button class="tool-key" data-value="2" type="button">2</button><button class="tool-key" data-value="3" type="button">3</button>'+
   // Equations need negative numbers: ± takes half of the 0 key's place
   (mode==='equation'?'<button class="tool-key" data-value="-" type="button" aria-label="'+esc(lang==='el'?'Αλλαγή προσήμου':'Change sign')+'">±</button><button class="tool-key" data-value="0" type="button">0</button>':'<button class="tool-key tool-key-wide" data-value="0" type="button">0</button>')+'<button class="tool-key" data-value="," type="button">,</button>';
 // Statistics: a fourth column like a numeric keypad, ± at the top and a tall Add key (Enter) beside the digits
 if(mode==='stats'){$('#keypad').classList.add('stat-keypad');
  $('#keypad').insertAdjacentHTML('beforeend','<button class="tool-key" data-value="-" type="button" aria-label="'+esc(lang==='el'?'Αλλαγή προσήμου':'Change sign')+'">±</button><button class="tool-key stat-add" data-action="stat-add" type="button">'+esc(t('statAdd'))+'</button>');fitDisplayText($('#keypad .stat-add'),9)}// Προσθήκη on a narrow phone: a little smaller
}
function clearToolFields(){
 const was=undoState();recordModeHistory();// AC / Esc: what was on screen goes to History first
 if(mode==='units'){
   unitError='';unitExpressions={from:'0',to:'0'};unitSourceTyped=false;
   unitSource=unitActiveInput==='to'?'to':'from';
   unitReplaceOnNextKey=true;
   updateUnitsDisplay();
   return;
 }
 if(!toolState[mode])return;
 // AC starts the tool over: every field empty, except the VAT rate and the tip's rate and people, which go back to their defaults.
 // In Percent and Interest only the fields of the kind on screen are cleared.
 if(KIND_FIELDS[mode]){const inp=toolState[mode].inputs;kindFields().forEach(id=>delete inp[id])}else toolState[mode].inputs={};
 fillToolDefaults(mode);
 $$('#toolPanel input[data-tool-input]').forEach(input=>input.value=toolState[mode].inputs[input.id]??'');
 if(mode==='dates')renderKindFields();// the dates picked too, back to today or empty
 setActiveToolInput($('#toolPanel input[data-tool-input]'));
 toolResult=null;
 howData=null;
 saveTools();
 if(TOOL_DEFAULTS[mode]||mode==='stats')runActiveTool();else renderToolDisplay();
 offerUndo(was);
}
function toolKeyInput(key){
 if(mode==='units')return unitKeyInput(key);
 const input=toolActiveInput&&toolActiveInput.matches('#toolPanel input[data-tool-input]')?toolActiveInput:$('#toolPanel input[data-tool-input]');
 if(!input)return false;
 if(!isMobileDevice())input.focus();
 setActiveToolInput(input);
 let value=input.value;
 if(key==='clear')value='';
 else if(key==='backspace'){if(mode==='stats'&&value===''){statTakeBack();return true}value=timeField(input.id)&&value.endsWith(':')?value.slice(0,-2):value.slice(0,-1)}// (8: loses its 8 too) Statistics: the last number comes back
 else if(progBase(input.id)){const c=String(key).toUpperCase(),d=PROG_DIGITS.indexOf(c);if(d<0||d>=progBase(input.id)||c.length!==1){refuseKey(input);return false}value=value+c}// Programmer: progInput checks and groups it
 else if(dottedField(input.id)){const v=dottedKey(value,key);if(v===null){refuseKey(input);return false}value=v}// 192.168.1.10 (net.js)
 else if(timeField(input.id)){const v=timeKey(value,key);if(v===null){refuseKey(input);return false}value=v}// 08:45 (hours.js)
 else if(FIELD_TYPE[input.id]==='int'&&(key==='.'||key===','))value=value.startsWith('-')?value.slice(1):'-'+value;// the ± key
 else if((noDecimalField(input.id)&&(key==='.'||key===','))||(noSignField(input.id)&&key==='-')){refuseKey(input);return false}
 else if(key==='.'||key===','){if(!value.includes(','))value+=(value===''||value==='-')?'0,':','}
 else if(key==='-')value=value.startsWith('-')?value.slice(1):'-'+value;
 else if(/^\d$/.test(key)){if(value!=='0'&&digitCount(value)>=MAX_DIGITS){refuseKey(input);return false}value=value==='0'?key:value+key}// 15 digits, as everywhere
 else return false;
 input.value=value;
 input.dispatchEvent(new Event('input',{bubbles:true}));
 return true;
}
function runActiveTool(){
 if(mode==='fuel'){window._runFuel?.();return}
 if(mode==='energy'){window._runEnergy?.();return}
 if(mode==='vat'){window._runVat?.(vatAction==='add');return}
 if(mode==='pct'){window._runPct?.();return}
 if(mode==='loan'){window._runLoan?.();return}
 if(mode==='dates'){window._runDates?.();return}
 if(mode==='net'){window._runNet?.();return}
 if(mode==='transfer'){window._runTransfer?.();return}
 if(mode==='hours'){hoursCalculate();return}
 if(mode==='compare'){compareCalculate();return}
 if(mode==='numbers'){window._runNumbers?.();return}
 if(mode==='equation'){window._runEquation?.();return}
 if(mode==='stats'){window._runStats?.();return}
 if(mode==='prog'){window._runProg?.();return}
 if(mode==='units'){window._runUnits?.();return}
}

// Typing into the tool fields (the keypad goes through toolKeyInput)
$('#toolPanel').addEventListener('click',e=>{
 const button=e.target.closest('[data-choice]'),c=TOGGLES[button?.closest('.seg-toggle')?.dataset.toggle];
 if(button&&c)c.set(button.dataset.choice);
});
$('#toolPanel').addEventListener('focusin',e=>{if(e.target.matches('input[data-tool-input]'))setActiveToolInput(e.target)});
$('#toolPanel').addEventListener('click',e=>{const input=e.target.closest('.tool-field')?.querySelector('input[data-tool-input]');if(input)setActiveToolInput(input)});
// Ctrl+V of anything but plain digits ("€ 1.234,50", "200 GB", a cell copied with its line break): read like the app's own
// Paste (clip.js), so it fills the field or is refused with a shake, never ignored.
$('#toolPanel').addEventListener('paste',e=>{
 const i=e.target,text=e.clipboardData?.getData('text');
 if(!text||!i.matches?.('input[data-tool-input]')||i.id==='statX'||i.readOnly)return;// Statistics takes several numbers (stats.js)
 if((progBase(i.id)?/^[0-9A-F]+$/i:dottedField(i.id)?/^[0-9.]+$/:timeField(i.id)?/^\d{1,2}:\d{2}$/:/^-?[0-9.,]+$/).test(text))return;
 e.preventDefault();pasteIntoField(i,text);
});
$('#toolPanel').addEventListener('beforeinput',e=>{
 if(!e.target.matches('input[data-tool-input]'))return;
 // Backspace or Delete next to a thousands dot removes the digit beyond it (the dots come back by themselves)
 const i=e.target,a=i.selectionStart,back=e.inputType==='deleteContentBackward';
 if((groupedField(i.id)||progBase(i.id))&&(back||e.inputType==='deleteContentForward')&&a!=null&&a===i.selectionEnd&&/[. ]/.test(i.value[back?a-1:a]||'')){// (a space in Programmer's groups)
  e.preventDefault();const d=back?a-2:a+1;if(d<0||d>=i.value.length)return;
  i.setRangeText('',d,d+1,'start');i.dispatchEvent(new Event('input',{bubbles:true}));return;
 }
 if(e.inputType?.startsWith('delete'))return;
 if(e.data&&progBase(e.target.id)){if(!progValid(progRaw(e.data,progBase(e.target.id)),progBase(e.target.id)))e.preventDefault();return}// Programmer: the digits of the field's base
 if(e.data&&dottedField(e.target.id)){if(!/^[0-9.\/]+$/.test(e.data))e.preventDefault();return}
 if(e.data&&timeField(e.target.id)){if(!/^[0-9:]+$/.test(e.data))e.preventDefault();return}
 if(e.data&&!new RegExp('^[0-9'+(noDecimalField(e.target.id)?'':'.,')+(noSignField(e.target.id)?'':'-')+']+$').test(e.data))e.preventDefault();
});
$('#toolPanel').addEventListener('keydown',e=>{
 if(!e.target.matches('input[data-tool-input]'))return;// date pickers keep all their keys
 if(e.ctrlKey||e.metaKey||e.altKey)return;
 if(progBase(e.target.id)){if(e.key.length===1&&!progValid(e.key.toUpperCase(),progBase(e.target.id))){e.preventDefault();refuseKey(e.target)}return}// Programmer: its base's digits, A–F in hex
 if(dottedField(e.target.id)&&/^[.,]$/.test(e.key)){
  // a dot where the cursor is, if one fits there (the window's handler would type a comma)
  e.preventDefault();e.stopPropagation();const i=e.target,a=i.selectionStart??i.value.length,b=i.selectionEnd??a;
  const before=i.value.slice(0,a);if(before.endsWith('.')&&a===b)return;// one was already there
  if(dottedKey(before,'.')===null){refuseKey(i);return}
  i.setRangeText('.',a,b,'end');i.dispatchEvent(new Event('input',{bubbles:true}));return;
 }
 if(dottedField(e.target.id)&&/^\d$/.test(e.key)){
  // a digit typed at the end goes through dottedKey, so the dots come by themselves here too
  const i=e.target;if(i.selectionStart===i.value.length&&i.selectionEnd===i.value.length){e.preventDefault();setActiveToolInput(i);toolKeyInput(e.key);return}
 }
 if(timeField(e.target.id)&&/^[\d.,:]$/.test(e.key)){
  // at the end a digit or a colon goes through timeKey, as on the keypad; elsewhere the text is checked as it changes
  const i=e.target,end=i.value.length;
  e.stopPropagation();
  if(i.selectionStart===0&&i.selectionEnd===end&&end){i.value='';e.preventDefault();setActiveToolInput(i);toolKeyInput(e.key);return}
  if(i.selectionStart===end&&i.selectionEnd===end){e.preventDefault();setActiveToolInput(i);toolKeyInput(e.key);return}
  if(!/\d/.test(e.key)){e.preventDefault();if(!i.value.includes(':')){i.setRangeText(':',i.selectionStart,i.selectionEnd,'end');i.dispatchEvent(new Event('input',{bubbles:true}))}else refuseKey(i)}
  return;
 }
 if(e.target.id==='statX'&&e.key==='Backspace'&&e.target.value===''){e.preventDefault();statTakeBack();return}// Statistics: the last number back to edit
 if(e.key==='/'&&e.target.id==='netIp'){e.preventDefault();const n=$('#netPrefix');if(n){n.focus();n.select();setActiveToolInput(n)}return}// 192.168.1.10/24
 if((noDecimalField(e.target.id)&&/^[.,]$/.test(e.key))||(noSignField(e.target.id)&&e.key==='-')){e.preventDefault();refuseKey(e.target);return}
 // − changes the sign, as on the keypad (typed into the middle it would make the number unreadable)
 if(e.key==='-'){
  e.preventDefault();const i=e.target,all=i.value&&i.selectionStart===0&&i.selectionEnd===i.value.length,fromEnd=i.value.length-(i.selectionEnd??i.value.length);
  if(all)i.value='';// everything selected: a new negative number
  setActiveToolInput(i);toolKeyInput('-');const k=Math.max(0,i.value.length-fromEnd);i.setSelectionRange(k,k);return}
 if(!/^[0-9.,-]$/.test(e.key)&&!['Backspace','Delete','ArrowLeft','ArrowRight','Home','End','Tab','Enter','Escape'].includes(e.key))e.preventDefault();
});
$('#toolPanel').addEventListener('input',e=>{
 if(e.target.matches('[data-date-input]')){toolState[mode].inputs[e.target.id]=e.target.value;runActiveTool();return}// a date picked
 if(!e.target.matches('input'))return;
 if(mode==='units')return;
 const input=e.target;
 const key=input.id;
 if(!key)return;
 let raw=input.value;
 if(progBase(key)){progInput(input);return}// Programmer (prog.js)
 if(dottedField(key)){
   // typed or pasted on a keyboard: "192.168.1.10/24" fills both fields; anything that isn't an address is refused
   if(key==='netIp'&&raw.includes('/')){const [a,b]=raw.split('/');raw=a;const n=$('#netPrefix');if(parseIp(a)===null&&/\/\S/.test(input.value)){input.value=toolState[mode]?.inputs?.[key]??'';refuseKey(input);return}
    const pre=b.trim();if(n&&parsePrefix(pre)!==null){n.value=pre;toolState[mode].inputs.netPrefix=n.value;fitDisplayText(n,11,true)}else if(pre)refuseKey(n)}
   const ok=/^(\d{1,3}(\.\d{0,3}){0,3})?$/.test(raw)&&raw.split('.').every(p=>p===''||(+p<=255&&!(p.length>1&&p[0]==='0')));
   if(!ok){input.value=toolState[mode]?.inputs?.[key]??'';refuseKey(input);return}
   input.value=raw;toolState[mode].inputs[key]=raw;fitDisplayText(input,11,true);runActiveTool();return;
 }
 if(timeField(key)){
   if(!timeTyped(raw)){input.value=toolState[mode]?.inputs?.[key]??'';refuseKey(input);return}
   toolState[mode].inputs[key]=raw;fitDisplayText(input,12,true);runActiveTool();return;
 }
  const prev=toolState[mode]?.inputs?.[key]??'';
 // the text without thousands dots (a paste may use dots either way); where the cursor is, counted without the dots
 const caret=document.activeElement===input&&input.selectionStart!=null?input.value.slice(0,input.selectionStart).replace(/\./g,'').length:null;
 const pasted=e.inputType==='insertFromPaste'||e.inputType==='insertFromDrop',withUnit=pasted&&XF_KIND[key]?e.pastedText??raw:'';// the text as it was pasted (the app's own Paste hands it over, clip.js)
 if(groupedField(key))raw=pasted?pastedNumber(raw):raw.replace(/\./g,'');
 if(digitCount(raw)>MAX_DIGITS){input.value=prev;refuseKey(input);return}// typed or pasted on a keyboard: 15 digits at most
 if(/.-/.test(raw)){input.value=prev;refuseKey(input);return}// a minus only in front
 raw=raw.replace(/^(-?)0+(?=\d)/,'$1');
 if(FIELD_MAX[key]&&Number(normalizeNumericInput(raw))>FIELD_MAX[key][0]){input.value=prev;refuseLimit(input,FIELD_MAX[key]);return}
 if(groupedField(key))raw=groupDigits(raw);
 if(raw!==input.value){
  input.value=raw;
  if(caret!=null){let k=0,n=0;while(k<raw.length&&n<caret){if(raw[k]!=='.')n++;k++}input.setSelectionRange(k,k)}
 }
 toolState[mode]??={inputs:{},result:null};
 toolState[mode].inputs[key]=raw;
 if(withUnit)xfPastedUnit(key,withUnit);// Transfer: "200 GB" picks the unit too (transfer.js)
 fitDisplayText(input,11,true);
 saveTools();
 runActiveTool();
});
