// Units mode: unit data and names, converting, the two values and their keypad input.
const units={length:{mm:'0.001',cm:'0.01',m:'1',km:'1000',in:'0.0254',ft:'0.3048',yd:'0.9144',mi:'1609.344',nmi:'1852'},area:{'mm²':'0.000001','cm²':'0.0001','m²':'1','km²':'1000000','in²':'0.00064516','ft²':'0.09290304',stremma:'1000',acre:'4046.8564224',ha:'10000'},mass:{mg:'0.000001',g:'0.001',kg:'1',oz:'0.028349523125',lb:'0.45359237',t:'1000'},volume:{ml:'0.001',l:'1','m³':'1000',tsp:'0.00492892159375',tbsp:'0.01478676478125',cup:'0.2365882365',gal:'3.785411784',qt:'0.946352946',pt:'0.473176473'},speed:{'m/s':'1','km/h':'0.27777777777777777778',mph:'0.44704',knot:'0.51444444444444444444'},time:{ms:'0.001',s:'1',min:'60',h:'3600',day:'86400',week:'604800'},data:{bit:'1',kbit:'1000',Mbit:'1000000',Gbit:'1000000000',Tbit:'1000000000000',B:'8',kB:'8000',MB:'8000000',GB:'8000000000',TB:'8000000000000',KiB:'8192',MiB:'8388608',GiB:'8589934592',TiB:'8796093022208'},energy:{J:'1',kJ:'1000',Wh:'3600',kWh:'3600000',cal:'4.184',kcal:'4184'},power:{W:'1',kW:'1000',MW:'1000000',hp:'745.69987158227022'},pressure:{Pa:'1',kPa:'1000',bar:'100000',psi:'6894.757293168',atm:'101325'},angle:{deg:'1',rad:'57.2957795130823208768',grad:'0.9'},temperature:{'°C':'1','°F':'1',K:'1'}};
function normalizeUnitExpression(expr){
 return String(expr??'').trim().replace(/−/g,'-').replace(/×/g,'*').replace(/÷/g,'/').replace(/-?\d[\d.,]*/g,m=>{
  const sign=m.startsWith('-')?'-':'';
  let token=sign?m.slice(1):m;
  if(token.includes(',')){
   const parts=token.split(',');
   token=parts.slice(0,-1).join('').replace(/\./g,'')+'.'+parts.at(-1);
  }
  const parts=token.split('.');
  parts[0]=(parts[0]||'0').replace(/^0+(?=\d)/,'');
  if(parts[0]==='')parts[0]='0';
  return sign+parts.join('.');
 });
}
// Why the value being typed cannot be converted (DIV0 …, see ERROR_TEXT); the other value shows it. '' = none.
let unitError='';
function unitEvaluate(expr){
 unitError='';
 let raw=normalizeUnitExpression(expr);
 if(!raw||/[-+*/.(]$/.test(raw)||!/^[0-9+*/().\s%-]+$/.test(raw))return null;
 const open=(raw.match(/\(/g)||[]).length-(raw.match(/\)/g)||[]).length;if(open>0)raw+=')'.repeat(open);// still typing: close them
 try{return evalExpr(raw)}catch(e){if(ERROR_TEXT[e.message])unitError=e.message;return null}
}
function unitFactor(value){
 return ratFromString(String(value));
}
function unitValueFormat(value){
 if(!value||typeof value!=='object'||!('n'in value&&'d'in value))return '';
 return ratToStoreDecimal(value);
}
function formatUnitDisplayValue(value){
 const s=String(value??'').trim();
 if(!s)return '0';
 // a number longer than can be typed is a finished value carried on (1 ÷ 3 =, then +): rounded, as it was shown
 const kept=[],text=s.replace(/[\d.]+/g,m=>digitCount(m)>MAX_DIGITS&&kept.push(formatUnitResult(m))?'\u0005':m);
 return formatInputDisplay(text).replace(/([×÷+\-])[-−]$/,'$1(−').replace(/^−$/,'(−').replace(/\u0005/g,()=>kept.shift());// a minus waiting for its number: 5×(−, as in the Calculator
}
// The categories as pills, the most used first; fitUnitPills keeps as many as fit, the one on screen always among them.
const UNIT_PILLS=['length','mass','volume','temperature','area','speed','time'];
const SWAP_ICON='<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 13V3M2.4 5.6 5 3l2.6 2.6M11 3v10M8.4 10.4 11 13l2.6-2.6"/></svg>';
function fitUnitPills(){
 const box=$('#calculatorDisplay .unit-cats');if(!box)return;
 const now=$('#unitCategory').value,pills=[...box.children];
 for(const b of pills){const on=b.dataset.cat===now;b.classList.toggle('active',on);b.setAttribute('aria-pressed',on);b.style.display=''}
 for(const b of pills.slice().reverse()){if(box.scrollWidth<=box.clientWidth)break;if(b.dataset.cat!==now)b.style.display='none'}
}
// The units' names in the tiles; one that would reach the swap button shows the unit's symbol or the currency's code.
function fitUnitNames(){
 for(const sel of document.querySelectorAll('.unit-unit select')){const b=sel.previousElementSibling;b.textContent=sel.selectedOptions[0]?.textContent||'';if(b.scrollWidth>b.clientWidth)b.textContent=sel.value}
}
function renderUnitsDisplay(){
 const d=$('#calculatorDisplay');
 d.className='display-wrap unit-display';
 // The Currency tab is this screen with the category fixed (no menu; the rate and its date instead, currency.js).
 const cur=unitView==='currency',cats=cur?['currency']:Object.keys(units).filter(x=>x!=='currency');
 // ? and the category (the ones there is room for as pills, all of them under All), then two tiles with the swap button between them
 const tile=(side,id)=>'<div class="unit-row" data-unit-row="'+side+'"><input id="unitValue'+id+'" class="unit-value" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" aria-label="'+esc(t(side))+'"><div class="unit-unit"><b aria-hidden="true"></b><select id="unit'+id+'" aria-label="'+esc(t(side))+'"></select></div></div>';
 d.innerHTML='<div class="unit-bar'+(cur?' currency':'')+'"><button id="unitHow" class="unit-chip unit-how" type="button" aria-label="'+esc(t('how'))+'" title="'+esc(t('how'))+'">?</button>'
  +(cur?'<button id="rateInfo" class="rate-info" type="button" aria-label="'+esc(t('ratesRefresh'))+'" title="'+esc(t('ratesRefresh'))+'"></button>'
   :'<div class="unit-cats" role="group" aria-label="'+esc(t('category'))+'">'+UNIT_PILLS.map(x=>'<button class="unit-chip" type="button" data-cat="'+x+'">'+esc(t(x))+'</button>').join('')+'</div>')
  +'<div class="unit-chip unit-all'+(cur?' hidden':'')+'"><span aria-hidden="true">'+esc(t('allUnits'))+'</span><select id="unitCategory" aria-label="'+esc(t('category'))+'">'+cats.map(x=>'<option value="'+x+'">'+esc(t(x))+'</option>').join('')+'</select></div></div>'
  +'<div class="unit-rows">'+tile('from','From')+'<button id="unitSwap" class="unit-swap" type="button" aria-label="'+esc(t('swap'))+'">'+SWAP_ICON+'</button>'+tile('to','To')+'</div>';
 const cat=$('#unitCategory');
 cat.value=cur?'currency':window._unitCategory||'length';
 $('#rateInfo')?.addEventListener('click',()=>refreshRates(true));
 $('#unitHow')?.addEventListener('click',showHow);// the working: the factor or rate (explain.js, unitsHow)
 populateUnits(true);

 const bindInput=input=>{
   const side=input.id==='unitValueFrom'?'from':'to';
   const row=input.closest('.unit-row');
   input.dataset.unitInput=side;
   input.readOnly=true;
   input.setAttribute('inputmode','none');
   input.setAttribute('aria-readonly','true');
   input.addEventListener('focus',()=>input.blur());
   const activate=()=>{
     unitActiveInput=side;
     unitSource=side;
     unitReplaceOnNextKey=true;
     updateUnitsDisplay();
   };
   input.addEventListener('click',activate);
   row?.addEventListener('click',e=>{
     if(e.target.closest('select'))return;
     activate();
   });
 };
 bindInput($('#unitValueFrom'));
 bindInput($('#unitValueTo'));

 $('#calculatorDisplay .unit-cats')?.addEventListener('click',e=>{const b=e.target.closest('[data-cat]');if(b&&b.dataset.cat!==cat.value){cat.value=b.dataset.cat;cat.dispatchEvent(new Event('change'))}});
 cat.addEventListener('change',()=>{
   window._unitCategory=cat.value||'length';fitUnitPills();
   // A new category keeps the number that was typed (or brought from the calculator) and converts it with the new units.
   const keep=unitExpressions[unitSource]||'0';
   unitExpressions={from:'0',to:'0'};unitExpressions[unitSource]=keep;
   unitActiveInput=unitSource;
   unitReplaceOnNextKey=true;
   populateUnits(true);
   convertUnitExpression(unitSource);
   setTimeout(()=>cat.blur(),0);
 });

 const handleUnitChange=select=>{
   const changed=select.id==='unitFrom'?'from':'to';
   const source=unitExpressions[unitSource]?.trim()?unitSource:unitExpressions[changed]?.trim()?changed:(unitExpressions.from?.trim()?'from':unitExpressions.to?.trim()?'to':changed);
   unitSource=source;
   unitActiveInput=source;
   unitReplaceOnNextKey=unitReplaceOnNextKey||!unitSourceTyped;// a finished value stays one: the next digit starts a new number
   convertUnitExpression(source);
 };
 // After picking from a menu, the keyboard goes straight back to typing numbers.
 // (blur after the menu has closed: closing a menu hands the focus back to it)
 const release=sel=>setTimeout(()=>sel.blur(),0);
 $('#unitFrom').addEventListener('change',()=>{handleUnitChange($('#unitFrom'));release($('#unitFrom'))});
 $('#unitTo').addEventListener('change',()=>{handleUnitChange($('#unitTo'));release($('#unitTo'))});

 $('#unitSwap').addEventListener('click',()=>{
   const a=$('#unitFrom'),b=$('#unitTo');
   [a.value,b.value]=[b.value,a.value];
   const from=unitExpressions.from,to=unitExpressions.to;
   unitExpressions={from:to,to:from};
   unitSource=unitSource==='from'?'to':'from';
   unitActiveInput=unitSource;
   unitReplaceOnNextKey=true;unitSourceTyped=false;
   convertUnitExpression(unitSource);
 });
 updateUnitsDisplay();
}
// A converted value: about 6 decimals, more for small values so that at least 6 significant digits show.
function formatUnitResult(s){
 const raw=String(s??'').trim();
 if(!/^-?\d+(?:\.\d+)?$/.test(raw))return formatUnitDisplayValue(raw);
 const r=ratFromString(raw);if(unitView==='currency'&&mode==='units')return formatMoneyValue(r);if(r.n===0n)return '0';
 // like the calculator's results: at most 16 significant digits, else the power-of-ten form (formatRat)
 const intDigits=raw.replace(/^-/,'').split('.')[0].replace(/^0+/,'').length;
 if(intDigits>MAX_SHOWN_DIGITS)return ratScientific(r);
 const abs=Math.abs(Number(raw)),dec=abs<1?Math.min(12,Math.max(6,Math.ceil(-Math.log10(abs))+5)):Math.min(6,MAX_SHOWN_DIGITS-intDigits);
 const rounded=ratToRoundedDecimal(r,dec);
 if(abs<1e-7&&!ratEq(ratFromString(rounded),r))return ratScientific(r);// too small for 6 digits in 12 decimals
 return rounded==='0'||rounded.replace(/^-/,'').split('.')[0].length>MAX_SHOWN_DIGITS?ratScientific(r):formatGroupedNumber(rounded);
}
// Only what you are typing shows exactly as typed; every other value (converted, finished with =, brought from
// the calculator, swapped) is shown rounded. unitSourceTyped says whether the source side was typed by hand.
let unitSourceTyped=false;
function unitSideText(side){
 const expr=unitExpressions[side]??'0';
 if(unitError&&side!==unitSource)return t(ERROR_TEXT[unitError]);
 return minusSign(side===unitSource&&unitSourceTyped&&!unitReplaceOnNextKey?formatUnitDisplayValue(expr):formatUnitResult(expr));// the long −, as in the Calculator
}
// The number being typed at the end of the Units value, which C clears (like the calculator's C); null when there is
// none (then C clears both values). The key shows C while anything is typed (5+ too), AC for a finished value, one
// brought from the calculator, or 0 (unitTyped).
const unitTyped=()=>unitSourceTyped&&!unitReplaceOnNextKey&&!['','0'].includes(unitExpressions[unitActiveInput==='to'?'to':'from']||'');
function unitEntry(){
 if(!unitSourceTyped||unitReplaceOnNextKey)return null;
 const v=unitExpressions[unitActiveInput==='to'?'to':'from']||'';
 if(v==='0')return null;
 if(unitLoneMinus.test(v))return v.slice(-1);
 const signed=v.match(SIGNED_NUMBER);if(signed)return signed[0];// (−5)
 const m=v.match(/([-−]?)([\d.]+%?)$/);if(!m)return null;
 const before=v.slice(0,-m[0].length);// the minus is the number's own at the start or after × ÷ (, otherwise it is subtraction
 return (m[1]&&(before===''||/[-+*/(]$/.test(before))?m[1]:'')+m[2];
}
// a minus waiting for its number, typed (after × ÷ or a bracket) or made with ± (− , after any operator)
const unitLoneMinus=/(?:^|[*/(])-$|(?:^|[-+*/(])−$/;
// what can be worked out so far: operators and brackets still waiting at the end left out (5+ is 5)
const unitSoFar=s=>String(s??'').trim().replace(/[-−+*/(.]+$/,'')||'0';
let unitNumberClosed=false;// (5): the brackets went, but a digit after them is multiplied
function updateUnitsDisplay(){refreshSide();if(mode==='units')syncUndo();
 const from=$('#unitValueFrom'),to=$('#unitValueTo');
 if(!from||!to)return;
 if(mode==='units'&&$('#clearButton'))$('#clearButton').textContent=unitTyped()?'C':'AC';
 from.value=unitSideText('from');
 if(unitView==='currency'){renderRateInfo()}
 to.value=unitSideText('to');
 fitUnitNames();
 const how=$('#unitHow');if(how)how.disabled=!unitsHow();
 saveTools();
 const active=unitActiveInput==='to'?'to':'from';
 // too long: smaller, then the side being typed shows its end
 const typing=unitSourceTyped&&!unitReplaceOnNextKey;
 fitDisplayText(from,20,typing&&unitSource==='from');fitDisplayText(to,20,typing&&unitSource==='to');
 unitActiveInput=active;
 from.closest('.unit-row')?.classList.toggle('active',active==='from');
 to.closest('.unit-row')?.classList.toggle('active',active==='to');
}
function unitConvertValue(category,value,from,to){
 if(category==='temperature'){
   const v=value;
   if(from==='°F'){
     const c=ratDiv(ratSub(v,ratFromString('32')),ratFromString('1.8'));
     return to==='°C'?c:to==='°F'?v:ratAdd(c,ratFromString('273.15'));
   }
   if(from==='K'){
     const c=ratSub(v,ratFromString('273.15'));
     return to==='°C'?c:to==='°F'?ratAdd(ratMul(c,ratFromString('1.8')),ratFromString('32')):v;
   }
   return to==='°C'?v:to==='°F'?ratAdd(ratMul(v,ratFromString('1.8')),ratFromString('32')):ratAdd(v,ratFromString('273.15'));
 }
 if(category==='currency')return ratMul(value,currencyRate(from,to));
 const factors=units[category]||{};
 return ratMul(value,ratDiv(unitFactor(factors[from]),unitFactor(factors[to])));
}
function convertUnitExpression(source='from'){
 const cc=$('#unitCategory')?.value,fu=$('#unitFrom')?.value,tu=$('#unitTo')?.value;
 if(!cc||!fu||!tu)return;
 const value=unitEvaluate(unitSoFar(unitExpressions[source]));
 if(!String(unitExpressions[source]??'').trim())unitExpressions[source]='0';
 if(value===null){
   updateUnitsDisplay();
   return;
 }
 const out=source==='from'?unitConvertValue(cc,value,fu,tu):unitConvertValue(cc,value,tu,fu);
 unitExpressions[source==='from'?'to':'from']=unitValueFormat(out);
 updateUnitsDisplay();
}
function equalsUnits(){
 setTimeout(recordModeHistory,0);
 const source=unitSource||unitActiveInput||'from';
 const other=source==='from'?'to':'from';
 const expr=tidyParens(String(unitExpressions[source]??'').trim().replace(/\.$/,''));// brackets left open at the end are dropped, as in the calculator
 const value=unitEvaluate(expr);
 if(value===null){if(!unitError)refuseKey(unitValueEl(source));return}
 const cc=$('#unitCategory')?.value,fu=$('#unitFrom')?.value,tu=$('#unitTo')?.value;
 if(!cc||!fu||!tu)return;
 unitExpressions[source]=unitValueFormat(value);unitSourceTyped=false;
 unitExpressions[other]=unitValueFormat(source==='from'?unitConvertValue(cc,value,fu,tu):unitConvertValue(cc,value,tu,fu));
 unitReplaceOnNextKey=true;
 updateUnitsDisplay();
}
window._runUnits=()=>convertUnitExpression(unitSource||unitActiveInput||'from');
window._equalsUnits=equalsUnits;
const UNIT_LABELS={length:{mm:['Χιλιοστό','Millimetre'],cm:['Εκατοστό','Centimetre'],m:['Μέτρο','Metre'],km:['Χιλιόμετρο','Kilometre'],in:['Ίντσα','Inch'],ft:['Πόδι','Foot'],yd:['Γιάρδα','Yard'],mi:['Μίλι','Statute mile'],nmi:['Ναυτικό μίλι','Nautical mile']},area:{'mm²':['Τετρ. χιλιοστό','Square millimetre'],'cm²':['Τετρ. εκατοστό','Square centimetre'],'m²':['Τετρ. μέτρο','Square metre'],'km²':['Τετρ. χιλιόμετρο','Square kilometre'],'in²':['Τετρ. ίντσα','Square inch'],'ft²':['Τετρ. πόδι','Square foot'],stremma:['Στρέμμα','Stremma'],acre:['Έικρ','Acre'],ha:['Εκτάριο','Hectare']},mass:{mg:['Χιλιοστόγραμμο','Milligram'],g:['Γραμμάριο','Gram'],kg:['Χιλιόγραμμο','Kilogram'],oz:['Ουγγιά','Ounce'],lb:['Λίβρα','Pound'],t:['Τόνος','Metric ton']},volume:{ml:['Χιλιοστόλιτρο','Millilitre'],l:['Λίτρο','Litre'],'m³':['Κυβικό μέτρο','Cubic metre'],tsp:['Κουταλάκι','Teaspoon'],tbsp:['Κουταλιά','Tablespoon'],cup:['Κούπα','Cup'],gal:['Γαλόνι','Gallon'],qt:['Κουόρτ','Quart'],pt:['Πίντα','Pint']},speed:{'m/s':['Μέτρα/δευτ.','Metres/second'],'km/h':['Χιλιόμετρα/ώρα','Kilometres/hour'],mph:['Μίλια/ώρα','Miles/hour'],knot:['Κόμβος','Knot']},time:{ms:['Χιλιοστό δευτ.','Millisecond'],s:['Δευτερόλεπτο','Second'],min:['Λεπτό','Minute'],h:['Ώρα','Hour'],day:['Ημέρα','Day'],week:['Εβδομάδα','Week']},data:{bit:['Bit','Bit'],b:['Bit','Bit'],kbit:['Κιλομπίτ','Kilobit'],Mbit:['Μεγαμπίτ','Megabit'],Gbit:['Γιγαμπίτ','Gigabit'],Tbit:['Τεραμπίτ','Terabit'],B:['Byte','Byte'],kB:['Κιλομπάιτ','Kilobyte'],MB:['Μεγαμπάιτ','Megabyte'],GB:['Γιγαμπάιτ','Gigabyte'],TB:['Τεραμπάιτ','Terabyte'],KiB:['Κιμπιμπάιτ','Kibibyte'],MiB:['Μεμπιμπάιτ','Mebibyte'],GiB:['Γκιμπιμπάιτ','Gibibyte'],TiB:['Τεμπιμπάιτ','Tebibyte']},energy:{J:['Τζάουλ','Joule'],kJ:['Κιλοτζάουλ','Kilojoule'],Wh:['Βατώρα','Watt-hour'],kWh:['Κιλοβατώρα','Kilowatt-hour'],cal:['Θερμίδα','Calorie'],kcal:['Χιλιοθερμίδα','Kilocalorie']},power:{W:['Βατ','Watt'],kW:['Κιλοβάτ','Kilowatt'],MW:['Μεγαβάτ','Megawatt'],hp:['Ιπποδύναμη','Horsepower']},pressure:{Pa:['Πασκάλ','Pascal'],kPa:['Κιλοπασκάλ','Kilopascal'],bar:['Μπαρ','Bar'],psi:['PSI','PSI'],atm:['Ατμόσφαιρα','Atmosphere']},angle:{deg:['Μοίρα','Degree'],rad:['Ακτίνιο','Radian'],grad:['Γκραντ','Grad']},temperature:{'°C':['Κελσίου','Celsius'],'°F':['Φαρενάιτ','Fahrenheit'],K:['Κέλβιν','Kelvin']}};
const unitOptions=(category,selected)=>Object.keys(units[category]||{}).map(x=>'<option value="'+x+'"'+(x===selected?' selected':'')+'>'+esc(UNIT_LABELS[category]?.[x]?.[lang==='el'?0:1]||x)+'</option>').join('');
function populateUnits(preserve=true){
 const cat=$('#unitCategory'),from=$('#unitFrom'),to=$('#unitTo');
 if(!cat||!from||!to)return;
 const category=cat.value||'length';
 const keys=Object.keys(units[category]||{});
 const previousFrom=from.value,previousTo=to.value,pick=unitPick[category];
 from.innerHTML=unitOptions(category,preserve&&keys.includes(previousFrom)?previousFrom:pick?.from??keys[0]);
 to.innerHTML=unitOptions(category,preserve&&keys.includes(previousTo)?previousTo:pick?.to??(keys[1]||keys[0]));
}
// Keys typed into the Units value (keypad and keyboard). Called through toolKeyInput. The keys do what they do in the
// Calculator (calculator.js: operator, negate, parenthesis, digit); a key that can't do anything shakes the value.
function unitKeyInput(key){
 const side=unitActiveInput||'from',ok=typeUnitKey(side,key);
 if(!ok)refuseKey(unitValueEl(side));
 return ok;
}
// is the value typed last (or the finished one) negative? Holding + makes it positive (as makePositive in the Calculator)
function unitIsNegative(side=unitActiveInput||'from'){
 const v=unitExpressions[side]||'';
 if(unitReplaceOnNextKey||!unitSourceTyped)return /^[-−]/.test(v);
 if(unitLoneMinus.test(v)||SIGNED_NUMBER.test(v)||/(?:^|[-+*/(])[-−][\d.]+%?$/.test(v))return true;
 let d=0,i=v.length-1;if(v[i]!==')')return false;for(;i>=0;i--){if(v[i]===')')d++;else if(v[i]==='('&&--d===0)break}
 return /^\([-−]\(.*\)\)$/.test(v.slice(i));
}
function typeUnitKey(side,key){
 if(key==='positive')return unitIsNegative(side)&&typeUnitKey(side,'negate');
 let value=unitExpressions[side]||'';
 if(key==='clear'){
   const was=undoState();recordModeHistory();// as AC in every tool: the result is kept
   unitError='';unitNumberClosed=false;unitExpressions={from:'0',to:'0'};unitSource=side;unitReplaceOnNextKey=true;unitSourceTyped=false;convertUnitExpression(side);offerUndo(was);return true}
 if(key==='clearEntry'){const e=unitEntry();if(!e)return typeUnitKey(side,'clear');value=value.slice(0,-e.length)||'0';unitNumberClosed=false;unitExpressions[side]=value;unitSource=side;convertUnitExpression(side);return true}
 const finished=unitReplaceOnNextKey||!unitSourceTyped,closed=unitNumberClosed&&!finished,afterValue=/[\d.%)]$/,lone=unitLoneMinus.test(value);
 if(value==='0'&&['paren','(','negate'].includes(key))value='';
 if(['+','-','*','/','%','paren',')'].includes(key))value=value.replace(/\.$/,'');// 5, and an operator: 5+
 if(key==='backspace'){
   if(finished||digitCount(value)>MAX_DIGITS&&/^-?[\d.]+$/.test(value)){// a finished value: its digits as shown
     const shown=formatUnitResult(value);value=shown.includes('×')?'0':shown.replace(/\./g,'').replace(',','.')}
   value=value.slice(0,-1)||'0';if(value==='-')value='0';
 }
 else if(key==='negate'){
   if(finished&&/\d/.test(value)){// a finished value just changes its sign, and the next digit still starts a new number
     unitExpressions[side]=/^[-−]/.test(value)?value.slice(1):'-'+value;unitSource=side;unitReplaceOnNextKey=true;unitSourceTyped=false;convertUnitExpression(side);return true}
   const signed=value.match(SIGNED_NUMBER),m=value.match(/([\d.]+%?)$/);
   if(lone)value=value.slice(0,-1);
   else if(signed)value=value.slice(0,-signed[0].length)+signed[1];
   else if(m){
     const before=value.slice(0,-m[0].length);
     if(/(?:^|[*/(])-$|(?:^|[-+*/(])−$/.test(before))value=before.slice(0,-1)+m[0];// it has a sign: off
     else value=before+(before.endsWith('(')?'−'+m[0]:'(−'+m[0]+')');
   }
   else if(/\)$/.test(value)){
     let d=0,i=value.length-1;for(;i>=0;i--){if(value[i]===')')d++;else if(value[i]==='('&&--d===0)break}
     const v=value.slice(i),head=value.slice(0,i);
     value=/^\([-−]\(.*\)\)$/.test(v)&&closeParen('('+v.slice(2,-1))===v.slice(2,-1)?head+v.slice(2,-1):head+'(−'+v+')';// (5+3) → (−(5+3)) and back
   }
   else value+='−';
 }
 else{
   if(unitReplaceOnNextKey&&!['+','-','*','/','%'].includes(key))value='';
   const open=(value.match(/\(/g)||[]).length-(value.match(/\)/g)||[]).length;
   if(key==='paren'||key==='('||key===')'){
     // the same smart ( ) as the calculator: closes when one is open after a number; after a calculation with none open, puts the brackets around it; otherwise opens (× first after a number)
     const close=key===')'||(key==='paren'&&open>0&&afterValue.test(value));
     if(open<=0&&afterValue.test(value)&&key!=='('&&topOperator(value))value='('+value+')';// nothing open: around everything, 5+5 → (5+5)
     else if(close){if(open<=0||!afterValue.test(value))return false;value=closeParen(value);unitNumberClosed=!/\)$/.test(value);unitExpressions[side]=value;unitReplaceOnNextKey=false;unitSource=side;unitSourceTyped=true;convertUnitExpression(side);return true}// (5) and ((…)) lose the brackets
     else value+=afterValue.test(value)?'*(':'(';
   }else if(key==='.'||key===','){
     if(closed||/[)%]$/.test(value))value+='*0.';
     else{const tail=value.split(/[-−+*/()]/).pop();if(tail.includes('.'))return false;value+=tail?'.':'0.'}
   }else if(key==='%'){
     const signed=value.match(SIGNED_NUMBER);
     if(signed&&!signed[0].includes('%'))value=value.slice(0,-1)+'%)';// (−5) → (−5%)
     else if(/[\d.]$/.test(value))value+='%';
     else return false;
   }else if(key==='-'){
     // like the calculator: − after × ÷ ( starts a negative number; after + or − it takes its place
     if(lone)return false;
     if(value==='0'||value==='')value='-';
     else if(/[+-]$/.test(value))value=value.slice(0,-1)+'-';
     else value+='-';
   }else if(/^[0-9]$/.test(key)){
     if(value==='0')value=key;
     else if(closed||/[)%]$/.test(value))value+='*'+key;// after a bracket or a percent: multiplied
     else if(/(?:^|[-−+*/(])0$/.test(value))value=value.slice(0,-1)+key;
     else if(numberFull(value))return false;// 15 digits a number
     else value+=key;
   }
   else if(['+','*','/'].includes(key)){
     if(lone)value=value.slice(0,-1)||'0';// the minus waiting for its number goes, and the operator takes its place
     if(lone&&(value==='0'||/\($/.test(value)));
     else if(!value||/\($/.test(value))return false;
     else if(/[-+*/]$/.test(value))value=value.slice(0,-1)+key;
     else value+=key;
   }else return false;
 }
 if(value.length>MAX_INPUT&&value.length>(unitExpressions[side]||'').length)return false;// 150 characters
 unitNumberClosed=false;unitReplaceOnNextKey=false;
 unitExpressions[side]=value||'0';unitSource=side;unitSourceTyped=true;convertUnitExpression(side);return true;
}
const unitValueEl=side=>$(side==='to'?'#unitValueTo':'#unitValueFrom');
