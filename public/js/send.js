// Send a number to another mode: the menu over a held number (clip.js) lists, under Copy and Paste, the modes it can go to,
// with what it becomes there (with VAT 24%, EUR to USD). The number is typed into the mode's main field.
const SEND_TO=['calc','vat','currency','pct','units'];
// modes whose results and fields are plain numbers or money (not times, dates, addresses, hex or roots)
const SEND_FROM=['calc','units','vat','pct','loan','fuel','energy','numbers','stats'];
// Percent: the field the number goes to in each kind, and the one highlighted next
const SEND_PCT={of:['pctOfNum','pctOfRate'],discount:['pctPrice','pctOff'],change:['pctFrom','pctTo'],tip:['tipBill','tipRate']};
// The held number as an exact fraction; null when there is none (a complex number, a percentage, "3 years") or it is 0.
// text: what Copy would take
function sendValue(text,whole){
 if(!SEND_FROM.includes(mode))return null;
 let r=null;
 if(whole&&mode==='calc'){const s=calcNumberForUnits();r=s===null?null:ratFromString(s)}
 else{
  const s=String(text??'').trim();if(!/^[-−]?[\d.]+(,\d+)?\s*€?$/.test(s))return null;
  const n=readPastedNumber(s);r=n&&ratFromString((n.neg?'-':'')+n.int+(n.frac?'.'+n.frac:''));
 }
 return r&&r.n!==0n?r:null;
}
// One of Units' two values: exact, in Currency as shown (cents)
function sendUnitValue(side){
 if(unitView==='currency')return sendValue(unitValueEl(side).value.replace(/^−/,'-'));
 const r=unitEvaluate(unitSoFar(unitExpressions[side]));return r&&r.n!==0n?r:null;
}
// As a field takes it: up to 10 decimals, 15 digits in all; '' when it doesn't fit
function sendText(r){
 const whole=ratToRoundedDecimal(r,0).replace('-','').length;if(whole>MAX_DIGITS)return '';
 const s=ratToRoundedDecimal(r,Math.min(10,MAX_DIGITS-whole));
 return /[1-9]/.test(s)?s.replace('.',','):'';
}
// The rows of the menu: [mode, its name there, what the number becomes]
function sendRows(r){
 if(!r)return [];
 const text=sendText(r),neg=r.n<0n,rows=[];
 for(const m of SEND_TO){
  if(m===currentTab())continue;
  if(m==='units'||m==='currency'){
   if(m==='units'){rows.push([m,modeText(m),'']);continue}
   const p=unitPick.currency,[a,b]=unitSource==='to'?[p.to,p.from]:[p.from,p.to];
   rows.push([m,t('sendPair').replace('{a}',a).replace('{b}',b),formatMoneyValue(unitConvertValue('currency',r,a,b))+' '+b]);continue;
  }
  if(!text||m==='pct'&&neg&&noSignField(SEND_PCT[toolKind.pct][0]))continue;
  if(m==='vat'){
   const rate=TOOL_DEFAULTS.vat.vatRate,R=ratFromString(rate),A=ratFromString(text.replace(',','.')),H=rat(100n),add=vatAction==='add';
   const to=add?ratAdd(A,ratCents(ratDiv(ratMul(A,R),H))):ratCents(ratDiv(A,ratAdd(rat(1n),ratDiv(R,H))));
   rows.push([m,t(add?'sendWithVat':'sendNoVat').replace('{r}',rate),money(ratToNumber(to))]);
  }else if(m==='pct')rows.push([m,modeText(m),t(KIND_LABELS.pct[Object.keys(KIND_FIELDS.pct).indexOf(toolKind.pct)])]);
  else rows.push([m,modeText(m),'']);
 }
 return rows;
}
function sendTo(m,r){
 const text=sendText(r),long=ratToDecimal(r,24);
 if(mode==='calc')clearAll();// moved, not left behind (switchMode would carry it to Units itself)
 switchMode(m);
 if(m==='calc'){pasteCalc(text);return}
 if(m==='units'||m==='currency'){
  // whole precision, as a finished value: the next digit starts a new number
  const side=unitSource==='to'?'to':'from';
  unitExpressions={from:'',to:''};unitExpressions[side]=long;unitSource=unitActiveInput=side;unitSourceTyped=false;unitReplaceOnNextKey=true;convertUnitExpression(side);return;
 }
 const [id,next]=m==='vat'?['amount']:SEND_PCT[toolKind.pct];
 pasteIntoField($('#'+id),text);
 if(next)setActiveToolInput($('#'+next));
}
const sendMenuHtml=(r,rows)=>!rows.length?'':'<div class="send-list" role="group" aria-label="'+esc(t('sendTo'))+'"><p>'+esc(t('sendTo'))+'</p>'+rows.map(([m,name,to])=>
 '<button type="button" role="menuitem" data-send="'+m+'"><i aria-hidden="true">'+modeIcon(m)+'</i><span>'+esc(name)+'</span><em>'+esc(to)+'</em></button>').join('')+'</div>';
