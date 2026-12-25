// The Hours tool: "From – to" gives the hours of a shift less its break (one that ends earlier than it starts ends the
// next day), "Add hours" adds up the hours of a week, a field a day. With € per hour both give the pay too, exact and
// rounded to the cent. Times are text like 8:45 or 08:45 (FIELD_TYPE 'time' in tools.js): the colon comes by itself, or
// from the , key. All the maths is in whole minutes.

// What a key does to a time: the new text, or null to refuse it. The colon comes after two digits, or before a digit
// that can't belong to the hour (8 is 8:, 2 then 5 is 2:5). A colon pressed right after one is ignored.
function timeKey(value,key){
 const [h,m]=value.split(':');
 if(key===','||key==='.'||key===':')return value===''?'0:':m===undefined?value+':':m===''?value:null;
 if(!/^\d$/.test(key))return null;
 if(m!==undefined)return m.length===2||m===''&&key>'5'?null:value+key;
 if(h==='')return key>'2'?key+':':key;
 if(h.length===1&&+(h+key)<24)return h+key+':';
 return key>'5'?null:value+':'+key;
}
// may this text stay in the field while it is typed?
const timeTyped=s=>{const m=/^(\d{0,2})(?::(\d{0,2}))?$/.exec(s);return !!m&&!(m[1]===''&&m[2]!==undefined)&&+m[1]<24&&+(m[2]||0)<60&&!(m[2]?.length===1&&m[2]>'5')};
// The minutes of a field; null while it is empty or half typed (8:4). 8 and 8: are eight o'clock.
function timeMinutes(id){
 const m=/^(\d{1,2})(?::(\d\d)?)?$/.exec($('#'+id)?.value??'');
 return m?+m[1]*60+ +(m[2]||0):null;
}
// A copied time in the field's own form: 8:45, 08.45, 8h45, 5:20 pm, 8:45:00; '' if it isn't one.
function pastedTime(text){
 const m=/^\s*(\d{1,2})(?:\s*[:.h]\s*(\d{2})?(?::\d{2})?)?\s*(?:([ap])\.?m\.?|([πμ])\.?μ\.?)?\s*$/i.exec(String(text??''));if(!m)return '';
 let h=+m[1];const half=(m[3]||m[4]||'').toLowerCase();
 if(half){if(h<1||h>12)return '';h=h%12+(half==='p'||half==='μ'?12:0)}
 const s=h+':'+(m[2]||'00');return timeTyped(s)?s:'';
}
const clockText=m=>String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0');
const spanText=m=>{const h=Math.floor(m/60),r=m%60;return [h&&fmt(h)+' h',(r||!h)&&r+' min'].filter(Boolean).join(' ')};// 485 -> 8 h 5 min
function hoursCalculate(){
 const el=lang==='el',sum=toolKind.hours==='sum',steps=[],pay=ratField('hrPay');
 const none=()=>setToolResult('','',null);
 let mins,formula;
 if(sum){
  const list=kindFields().filter(id=>id!=='hrPay').map(id=>[id,timeMinutes(id)]).filter(([,v])=>v);
  if(!list.length)return none();
  mins=list.reduce((a,[,v])=>a+v,0);
  formula=list.map(([id,v])=>t(id)+' '+Math.floor(v/60)+':'+String(v%60).padStart(2,'0')).join(' + ');
  const H=list.reduce((a,[,v])=>a+Math.floor(v/60),0),M=list.reduce((a,[,v])=>a+v%60,0),join=(f,u)=>list.length>1?list.map(([,v])=>f(v)).join(' + ')+' = '+f0(f,u):f0(f,u),f0=(f,u)=>(f===hourOf?H:M)+u;
  steps.push({title:el?'Πρόσθεσε τις ώρες':'Add the hours',text:join(hourOf,' h')},{title:el?'Πρόσθεσε τα λεπτά':'Add the minutes',text:join(minOf,' min')});
  if(M>=60)steps.push({title:el?'60 λεπτά είναι 1 ώρα':'60 minutes are 1 hour',text:M+' min = '+spanText(M)+(H?', '+H+' h + '+spanText(M)+' = '+spanText(mins):'')});
 }else{
  const a=timeMinutes('hrFrom'),b=timeMinutes('hrTo'),raw=fieldValue('hrBreak'),rest=raw===''?0:Number(raw);
  const next=a!==null&&b!==null&&b<=a,label=$('#hrTo')?.closest('.tool-field')?.querySelector('span');
  if(label&&(label.dataset.long!=null)!==next){// "To (next day)", where that fits; else "To (+1)"
   if(next){label.dataset.long=t('hrTo')+' ('+t('hrNext')+')';label.dataset.short=t('hrTo')+' (+1)'}else{delete label.dataset.long;delete label.dataset.short}
   label.textContent=label.dataset.long??t('hrTo');fitShortLabels();
  }
  if(a===null||b===null)return none();
  const span=b-a+(next?1440:0);mins=span-rest;
  formula=clockText(a)+' – '+clockText(b)+(rest?' − '+spanText(rest):'');
  if(next)steps.push({title:el?'Τελειώνει την επόμενη μέρα':'It ends the next day',text:'(24:00 − '+clockText(a)+') + '+clockText(b)+' = '+spanText(1440-a)+(b?' + '+spanText(b)+' = '+spanText(span):'')});
  else steps.push({title:el?'Από την αρχή ως το τέλος':'From start to end',text:clockText(b)+' − '+clockText(a)+' = '+spanText(span)});
  if(mins<=0){setToolResult('—',el?'Το διάλειμμα είναι όσο όλη η βάρδια':'The break takes up the whole shift',null);return}
  if(rest)steps.push({title:el?'Βγάλε το διάλειμμα':'Take off the break',text:spanText(span)+' − '+spanText(rest)+' = '+spanText(mins)});
 }
 // the hours as a decimal number, for timesheets and for the pay
 const dec=rat(BigInt(mins),60n),long=formatRatLong(dec,HOW_DECIMALS),word=dec.n===dec.d?(el?'ώρα':'hour'):(el?'ώρες':'hours');
 if(mins%60)steps.push({title:el?'Σε δεκαδικές ώρες':'In decimal hours',text:(mins>60?Math.floor(mins/60)+' + ':'')+mins%60+' ÷ 60 = '+long+' '+word});
 let detail=formatRat(dec,2)+' '+word;
 if(pay&&pay.n>0n){
  const total=money(ratToNumber(ratCents(ratMul(dec,pay))));
  steps.push({title:el?'Αμοιβή':'Pay',text:long+' × '+fmt(pay)+' € = '+total});
  detail+=' · '+(el?'Αμοιβή':'Pay')+': '+total;formula+=' · '+fmt(pay)+' €/h';
 }
 setToolResult(spanText(mins),detail,{formula,steps,result:spanText(mins)+(pay&&pay.n>0n?' · '+detail.split(': ')[1]:'')});
}
const hourOf=v=>Math.floor(v/60),minOf=v=>v%60;
