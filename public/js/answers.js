// The search in All modes answers too: "100 δολάρια σε ευρώ", "5 miles in km", "15% του 80", "100 με ΦΠΑ", "80 με έκπτωση 20%",
// "200 GB στα 100 Mbps", "8:45 - 17:20", "(5+3)*2". modeAnswer(text) gives {m: the mode, kind, q: what was understood,
// r: the result, note: the rates' date, open(): opens the mode with those values}, or null. Nothing on screen changes until open().
// Text is read without accents (foldText keeps capitals: MB and Mb are not the same).
const foldText=s=>String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/ς/g,'σ');
const ANSWER_NUM='([-−+]?\\d[\\d.,]*)';
// Units by the start of their name (longest first) or, with =, the whole word; symbols (km, kWh) are read from `units`.
const UNIT_WORDS_READ=Object.entries({
 length:{mm:'χιλιοστ millimet',cm:'εκατοστ ποντ centimet',m:'μετρ =metre =metres =meter =meters',km:'χιλιομετρ kilomet =χλμ',in:'ιντσ inch',ft:'ποδι =ποδων =foot =feet',yd:'γιαρδ yard',mi:'μιλι =mile =miles',nmi:'ναυτικ nautical'},
 mass:{mg:'χιλιοστογραμ milligram',g:'γραμμαρι gram =γρ =gr',kg:'κιλο =κιλα =κιλων χιλιογραμ kilogram =kilo =kilos',oz:'ουγγι ουγκι ounce',lb:'λιβρ pound =lbs',t:'τονο =τονων tonne =ton =tons'},
 volume:{ml:'χιλιοστολιτρ millilit =μλ',l:'λιτρ litre liter',tsp:'κουταλακι teaspoon',tbsp:'κουταλι tablespoon',cup:'κουπα κουπε φλιτζαν =cup =cups',gal:'γαλονι gallon',qt:'κουορτ quart',pt:'πιντ =pint =pints'},
 temperature:{'°C':'κελσιου celsius =c',  '°F':'φαρεναιτ fahrenheit =f',K:'κελβιν kelvin'},
 time:{s:'δευτερολεπτ second =sec =secs',min:'λεπτ minute =mins',h:'ωρα =ωρεσ =ωρων =hour =hours =hr =hrs',day:'ημερ μερ =days',week:'εβδομαδ =weeks'},
 area:{stremma:'στρεμμα stremma',acre:'εικρ acre',ha:'εκταρι hectare'},
 speed:{knot:'κομβ knot'},
 energy:{kWh:'κιλοβατωρ',Wh:'βατωρ',kcal:'θερμιδ calorie χιλιοθερμιδ',kJ:'κιλοτζαουλ kilojoule',J:'τζαουλ joule'},
 power:{kW:'κιλοβατ kilowatt',MW:'μεγαβατ megawatt',W:'βατ watt',hp:'ιππο αλογ horsepower'},
 pressure:{bar:'μπαρ',Pa:'πασκαλ pascal',atm:'ατμοσφαιρ atmosphere'},
 angle:{deg:'μοιρ degree',rad:'ακτινι radian'}
}).flatMap(([cat,list])=>Object.entries(list).flatMap(([u,words])=>words.split(' ').filter(Boolean).map(w=>({cat,u,w:w.replace('=',''),whole:w[0]==='='})))).sort((a,b)=>b.w.length-a.w.length);
const MONEY_WORDS=Object.entries({EUR:'€ ευρω euro',USD:'$ δολαρι dollar buck',GBP:'£ λιρ στερλιν pound sterling quid',CHF:'φραγκ franc',JPY:'¥ γιεν yen',TRY:'₺',INR:'₹',PLN:'ζλοτι'}).flatMap(([c,w])=>w.split(' ').map(x=>[c,x]));
// What a unit goes to when only one is given (5 μίλια)
const UNIT_OTHER={mm:'in',cm:'in',m:'ft',km:'mi',in:'cm',ft:'m',yd:'m',mi:'km',nmi:'km','m²':'ft²','ft²':'m²',stremma:'m²',acre:'stremma',ha:'stremma',g:'oz',kg:'lb',oz:'g',lb:'kg',l:'gal',gal:'l',cup:'ml',tbsp:'ml',tsp:'ml',pt:'ml',qt:'l',
 'm/s':'km/h','km/h':'mph',mph:'km/h',knot:'km/h',s:'min',min:'h',h:'min',day:'h',week:'day',GB:'GiB',TB:'TiB',GiB:'GB',TiB:'TB',kWh:'kJ',kcal:'kJ',kJ:'kcal',hp:'kW',kW:'hp',bar:'psi',psi:'bar',atm:'bar','°C':'°F','°F':'°C',K:'°C',deg:'rad',rad:'deg'};
// The units a text can mean: [[category, unit], …], the likeliest first; [] when it isn't one
function readUnit(text){
 let s=text.trim().replace(/\.$/,'');if(!s)return [];
 const out=[],add=(c,u)=>{if(units[c]?.[u]!==undefined&&!out.some(x=>x[0]===c&&x[1]===u))out.push([c,u])};
 const sq=/^(?:τετραγωνικ\S*|τετρ\.?|τ\.(?=\S)|sq\.?|square)\s*(\S.*)$/i.exec(s),cube=/^(?:κυβικ\S*|κυβ\.?|cubic)\s*(?:μετρ\S*|m|met\S*)$/i.test(s);
 if(cube){add('volume','m³');return out}
 if(/^τ\.?\s?μ\.?$/i.test(s)){add('area','m²');return out}
 if(sq){const u=readUnit(sq[1]).find(x=>x[0]==='length');if(u)add('area',u[1]+'²');return out}
 const speed=/^(.+?)\s*(?:\/|ανα |την |το |per )\s*(?:h|ωρα|hour|hr)$/i.exec(s);
 if(speed){const u=readUnit(speed[1]).find(x=>x[0]==='length');if(u)add('speed',{km:'km/h',mi:'mph'}[u[1]]);if(out.length)return out}
 if(/^(kmh|kph|χαω)$/i.test(s))s='km/h';
 s=s.replace(/^([a-z]+)([23])$/i,(x,a,n)=>a+(n==='2'?'²':'³'));
 const cats=Object.keys(units).filter(c=>c!=='currency'),low=s.toLowerCase();
 for(const c of cats)add(c,s);
 for(const c of cats)for(const u of Object.keys(units[c]))if(u.toLowerCase()===low)add(c,u);
 if(!out.length&&(!/\s/.test(low)||/^(?:ναυτικ|nautical)/.test(low))){const w=UNIT_WORDS_READ.find(x=>x.whole?x.w===low:low.startsWith(x.w));if(w)add(w.cat,w.u)}
 else for(const x of UNIT_WORDS_READ)if(x.whole&&x.w===low)add(x.cat,x.u);
 return out;
}
function readCurrency(text){
 const s=text.trim(),low=s.toLowerCase(),has=c=>units.currency?.[c]!==undefined?c:'';if(!s)return '';
 if(/^[a-z]{3}$/i.test(s)&&has(s.toUpperCase()))return s.toUpperCase();
 // a name with its country (λίρες Τουρκίας, swedish krona): each word close to one in the list, whatever its ending
 const near=(a,b)=>{let k=0;while(k<a.length&&a[k]===b[k])k++;return k>=Math.max(3,Math.min(a.length,b.length)-2)};
 const words=low.split(/\s+/);
 if(words.length>1||!MONEY_WORDS.some(([,w])=>low.startsWith(w)))for(const c of Object.keys(units.currency)){
  if((CURRENCY_NAMES[c]||[]).some(n=>{const list=foldText(n).toLowerCase().split(/\s+/);return words.every(w=>w.length>2&&list.some(x=>near(w,x)))}))return c;
 }
 return words.length===1?has(MONEY_WORDS.find(([,w])=>low.startsWith(w))?.[0]):'';
}
const answerRat=x=>{const n=readPastedNumber(x);return n?ratFromString((n.neg?'-':'')+n.int+(n.frac?'.'+n.frac:'')):null};
const answerField=r=>groupDigits(sendText(r));// as a tool's field takes it; '' when it doesn't fit
// opening a tool or Units with the values is what History does with an entry
const answerTool=(m,kind,inputs,choices)=>()=>restoreModeEntry({tab:m,kind,inputs,choices,text:{}});
function convertAnswer(num,a,b){
 const r=num===undefined?rat(1n):answerRat(num);if(!r)return null;
 const A=readUnit(a),B=b===undefined?A.map(([c,u])=>[c,UNIT_OTHER[u]]):readUnit(b);
 let hit=null;for(const [c,u] of A){const o=B.find(x=>x[0]===c&&x[1]&&(b===undefined?readUnitOther(c,u,x[1]):true));if(o){hit=[c,u,o[1]];break}}
 // 100 km/h in miles: miles an hour
 if(!hit&&A[0]?.[0]==='speed'){const o={km:'km/h',mi:'mph'}[B.find(x=>x[0]==='length')?.[1]];if(o)hit=[...A[0],o]}
 if(!hit){
  const from=readCurrency(a),to=b===undefined?(from==='EUR'?'USD':'EUR'):readCurrency(b);
  if(from&&to)hit=['currency',from,to];
 }
 if(!hit||r.n<0n&&hit[0]!=='temperature')return null;
 const [c,u,o]=hit,out=unitConvertValue(c,r,u,o),cur=c==='currency',N=cur?formatMoneyValue(out):formatUnitResult(ratToDecimal(out,30));
 return {m:cur?'currency':'units',note:cur?t('ratesOf').replace('{d}',rates.date.split('-').reverse().join('/')):'',q:fmt(r)+' '+unitSymbol(c,u)+' '+(lang==='el'?'σε':'to')+' '+unitSymbol(c,o),r:N+' '+unitSymbol(c,o),
  open:()=>restoreModeEntry({tab:cur?'currency':'units',cat:c,from:u,to:o,src:'from',expr:{from:ratToDecimal(r,24),to:''}})};
}
const readUnitOther=(c,u,o)=>UNIT_OTHER[u]===o&&units[c][o]!==undefined;
function modeAnswer(text){
 const el=lang==='el',H=rat(100n),show=r=>fmt(r);
 let s=foldText(text).replace(/\s+/g,' ').replace(/[?;=\s]+$/,'')
  .replace(/^\s*(?:(?:ποσο|ποσα|ποσοι|ποσεσ|τι)(?: (?:ειναι|κανει|κανουν|εχει|εχουν))?|what'?s|what is|how much (?:is|are)|how many|convert|calculate|μετατροπη|μετατρεψε|υπολογισε)(?: (?:το|τα|οι|η|the))? /i,'').trim();
 if(!s)return null;
 let m;
 // 8:45 - 17:20
 if(m=/^(?:(?:απο|from) )?(\d{1,2}:\d{2}) ?(?:-|–|εωσ|ωσ|μεχρι|to|until|till) ?(\d{1,2}:\d{2})$/i.exec(s)){
  if(!timeTyped(m[1])||!timeTyped(m[2]))return null;
  const at=x=>{const [h,n]=x.split(':');return +h*60+ +n},a=at(m[1]),b=at(m[2]);
  return {m:'hours',q:clockText(a)+' – '+clockText(b),r:spanText(b-a+(b<=a?1440:0)),open:answerTool('hours','shift',{hrFrom:m[1],hrTo:m[2]})};
 }
 // words that ask for something about one amount: VAT, a discount, a tip, each with an optional %
 const word=/(?:^|[\s+\-−])(φπα|vat)(?=$|\s)/i.test(s)?'vat':/εκπτωσ|discount|\boff\b/i.test(s)?'discount':/φιλοδωρ|πουρμπουαρ|\btip\b/i.test(s)?'tip':'';
 if(word){
  const pc=/(\d[\d.,]*) ?%/.exec(s),rest=pc?s.replace(pc[0],' '):s,nums=rest.match(/\d[\d.,]*/g)||[];
  if(nums.length!==1||!pc&&word!=='vat')return null;
  const A=answerRat(nums[0]),R=pc?answerRat(pc[1]):ratFromString(TOOL_DEFAULTS.vat.vatRate),max=FIELD_MAX[{vat:'vatRate',discount:'pctOff',tip:'tipRate'}[word]][0];
  if(!A||!R||A.n<=0n||ratCmp(R,rat(BigInt(max)))>0||!answerField(A))return null;
  const n=ratToNumber,a=money(n(A)),p=fmt(R)+'%';
  if(word==='vat'){
   const add=!/χωρισ|αφαιρ|μειον|without|\bexcl|\bex\b|minus|remove|[-−] ?(?:φπα|vat)/i.test(rest),v=vatNumbers(add,R,A);if(!v)return null;
   return {m:'vat',q:a+' · '+t(add?'sendWithVat':'sendNoVat').replace('{r}',fmt(R)),r:money(add?v.total:v.net),open:answerTool('vat',null,{amount:answerField(A),vatRate:answerField(R)},{vat:add?'add':'remove'})};
  }
  const part=ratCents(ratDiv(ratMul(A,R),H));
  if(word==='discount')return {m:'pct',q:a+' − '+p,r:money(n(ratSub(A,part))),open:answerTool('pct','discount',{pctPrice:answerField(A),pctOff:answerField(R)})};
  return {m:'pct',q:a+' + '+p,r:money(n(ratAdd(A,part))),open:answerTool('pct','tip',{tipBill:answerField(A),tipRate:answerField(R)})};
 }
 // 15% του 80
 if(m=new RegExp('^'+ANSWER_NUM+' ?(?:%|τοισ εκατο|percent|per cent)(?: (?:του|τησ|των|απο|στα|στο|στισ|of|on))? '+ANSWER_NUM+' ?(?:€|ευρω|euros?)?$','i').exec(s)){
  const R=answerRat(m[1]),X=answerRat(m[2]);if(!R||!X||!answerField(R)||!answerField(X))return null;
  return {m:'pct',q:fmt(R)+'% '+(el?'του ':'of ')+fmt(X),r:show(ratDiv(ratMul(X,R),H)),open:answerTool('pct','of',{pctOfRate:answerField(R),pctOfNum:answerField(X)})};
 }
 // 200 GB στα 100 Mbps
 if(m=new RegExp('^'+ANSWER_NUM+' ?([kmgt]i?b) (?:(?:στα|στο|με|σε|at|on|over|with|in) )?@? ?'+'(\\d[\\d.,]*)? ?([kmgt]i?b(?:ps|\\/s|it\\/s))$','i').exec(s)){
  const S=answerRat(m[1]),V=m[3]?answerRat(m[3]):rat(1n),uS=xfReadUnit('size',m[2]),uV=xfReadUnit('speed',m[4]);
  if(!S||!V||S.n<=0n||V.n<=0n||!uS||!uV||!answerField(S)||!answerField(V))return null;
  const secs=ratDiv(ratMul(S,rat(XF_UNITS.size[uS])),ratMul(V,rat(XF_UNITS.speed[uV])));
  return {m:'transfer',q:fmt(S)+' '+uS+' · '+fmt(V)+' '+uV,r:xfDuration(secs).text,open:answerTool('transfer','time',{xfSize:answerField(S),xfSpeed:answerField(V)},{xf:{xfSize:uS,xfSpeed:uV}})};
 }
 // 5 μίλια σε km, $100 in euros, δολάρια σε λίρες; without the second unit, its usual partner
 const money1=s.replace(/^([€$£¥₺₹]) ?(\d[\d.,]*)/,'$2 $1');
 const sep=/^(.*?\S) ?(?: (?:σε|στα|στο|to|in|into|as|προσ) |→|->|=)\s*(\S.*)$/i;
 for(let from=money1,cut=0;cut<money1.length;){
  const x=sep.exec(from.slice(cut));if(!x)break;
  const a=money1.slice(0,cut)+x[1],one=new RegExp('^(?:'+ANSWER_NUM+' ?)?(\\D.*)$').exec(a),got=one&&convertAnswer(one[1],one[2],x[2]);
  if(got)return got;
  cut+=x[1].length+1;// "5 in in cm": the next word that could be the "in"
 }
 // (πόσα) ευρώ είναι 100 δολάρια, (how many) km in 5 miles
 if(m=new RegExp('^(\\D+?) (?:ειναι|κανουν|κανει|εχουν|εχει|is|are|in) (?:τα |το |οι |the )?'+ANSWER_NUM+' ?(\\D.*)$','i').exec(money1)){const got=convertAnswer(m[2],m[3],m[1]);if(got)return got}
 if(m=new RegExp('^'+ANSWER_NUM+' ?([^\\d\\s].*)$').exec(money1)){const got=convertAnswer(m[1],m[2]);if(got)return got}
 return calcAnswer(s);
}
// A calculation as typed anywhere: 5*3, 5 x 3, (2+3)^2, √16, sin(30), 1.250,50 + 10%
function calcAnswer(s){
 let e=s.replace(/sqrt|ριζα(?: του)?/gi,'√').replace(/\bpi\b/gi,'π').replace(/\s+/g,'').replace(/\*\*/g,'^').replace(/[−–]/g,'-').replace(/\*|·/g,'×').replace(/[/:]/g,'÷').replace(/([\d)%π!])[xχ](?=[\d(√π-])/gi,'$1×');
 let bad=false,ops=e.replace(/[\d.,]+/g,x=>{const n=readPastedNumber(x);if(!n||digitCount(n.int+n.frac)>MAX_DIGITS)bad=true;return n?'\u0001':x});
 if(bad||!/^(?:\u0001|sin|cos|tan|ln|log|√|π|[-+×÷^%()!])+$/.test(ops)||!/\u0001[-+×÷^!]|√|sin|cos|tan|ln|log|\)[×÷^+-]/.test(ops)||/^\u0001%?$/.test(ops))return null;
 e=e.replace(/[\d.,]+/g,x=>{const n=readPastedNumber(x);return n.int+(n.frac?'.'+n.frac:'')});
 const kept=[carry,carryCx];let v;
 try{carry=carryCx=null;e=tidyParens(e+')'.repeat(Math.max(0,(e.match(/\(/g)||[]).length-(e.match(/\)/g)||[]).length)));v=evalExpr(e)}catch{return null}finally{[carry,carryCx]=kept}
 return {m:'calc',q:formatExpressionDisplay(e),r:minusSign(isCx(v)?fmt(v):formatRatLong(v)),open(){if(mode!=='calc')switchMode('calc');clearAll();expression=e;current='';equals()}};
}
