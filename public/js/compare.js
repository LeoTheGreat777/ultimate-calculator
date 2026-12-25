// The Compare tool: which of two or three products is cheaper by the kilo, the litre or the piece. A product is a column:
// its price over its amount, with the unit in the box as in Transfer (xfFieldHtml; the units picked are kept with
// Transfer's in xfUnit). Under the fields each product's own price per kg/L/piece (#cmpDetails), the cheapest marked.
// The maths is exact (rat); prices show 2 decimals, or more when fewer would make two different ones look the same.
const CMP_IDS=[1,2,3],CMP_AMOUNT={weight:'cmpW',volume:'cmpV',pieces:'cmpN'};
const CMP_PER={weight:['kg',1000n],volume:['L',1000n],pieces:['',1n]};// the price is per this many grams, mL, pieces
const cmpName=i=>(lang==='el'?'ΑΒΓ':'ABC')[i-1];
const cmpPer=()=>CMP_PER[toolKind.compare][0]||(lang==='el'?'τεμ.':'pc');
// the grey example in an empty amount follows its unit; the third product is optional and has none
function cmpExample(id){
 const second=id.endsWith('2');
 return id.endsWith('3')?'':{g:['500','850'],kg:['0,5','1'],mL:['750','1.500'],cL:['33','50'],L:['1','1,5']}[xfUnit[id]][+second];
}
// A unit picked for one product goes to the ones with no amount yet.
function cmpSameUnit(id){
 for(const other of kindFields())if(other!==id&&XF_KIND[other]&&fieldValue(other)==='')xfPickUnit(other,xfUnit[id]);
}
function renderCmpDetails(list,best,show){
 const box=$('#cmpDetails');if(!box)return;
 box.innerHTML=CMP_IDS.map(i=>{const p=list.find(x=>x.i===i),win=!!p&&best.includes(p);
  return '<div'+(win?' class="best"':'')+'><strong>'+(p?esc(show(p.per)):'–')+'</strong></div>'}).join('');
 box.querySelectorAll('strong').forEach(s=>fitDisplayText(s,9));
}
function compareCalculate(){
 const el=lang==='el',kind=toolKind.compare,[,per]=CMP_PER[kind],list=[];
 for(const i of CMP_IDS){
  const id=CMP_AMOUNT[kind]+i,P=ratField('cmpP'+i),Q=ratField(id);
  if(!P||!Q||P.n<=0n||Q.n<=0n)continue;
  const unit=XF_KIND[id]?xfUnit[id]:'',one=XF_KIND[id]?XF_UNITS[XF_KIND[id]][unit]:1n,base=ratMul(Q,rat(one));
  list.push({i,P,Q,unit,one,base,per:ratDiv(ratMul(P,rat(per)),base)});
 }
 if(!list.length){setToolResult('','',null);renderCmpDetails([],[],null);return}
 const order=[...list].sort((a,b)=>ratCmp(a.per,b.per)),same=(a,b)=>ratCmp(a,b)===0,best=order.filter(x=>same(x.per,order[0].per));
 // enough decimals to tell different prices apart, and never 0,00
 let d=2;while(d<8&&order.some((x,k)=>{const s=ratToRoundedDecimal(x.per,d);return Number(s)===0||k&&!same(x.per,order[k-1].per)&&s===ratToRoundedDecimal(order[k-1].per,d)}))d++;
 const show=v=>(d===2?money(ratToNumber(v)):formatRat(v,d)+' €')+'/'+cmpPer();
 const amount=x=>x.unit?fmt(x.Q)+' '+x.unit:fmt(x.Q)+(el?' τεμ.':' pcs'),price=x=>money(ratToNumber(x.P));
 const steps=list.map(x=>{
  const k=rat(per,x.one),into=same(k,rat(1n))?'':' × '+fmt(k);
  return {title:(el?'Προϊόν ':'Product ')+cmpName(x.i)+': '+(el?'τιμή ανά ':'price per ')+cmpPer(),text:price(x)+' ÷ '+amount(x)+into+' = '+show(x.per)};
 });
 const formula=list.map(x=>cmpName(x.i)+': '+price(x)+' / '+amount(x)).join(' · ');
 let detail;
 const next=order[best.length],names=best.map(x=>cmpName(x.i));
 if(list.length===1)detail=(el?'Προϊόν ':'Product ')+names[0];
 else if(best.length>1){detail=(el?'Ίδια τιμή: ':'Same price: ')+(names.length>2?names.slice(0,-1).join(', '):names[0])+(el?' και ':' and ')+names[names.length-1]}
 else{
  const off=ratDiv(ratMul(ratSub(next.per,best[0].per),rat(100n)),next.per),pc=ratCmp(off,rat(1n,20n))<0?'< 0,1%':formatRat(off,1)+'%';
  detail=el?'Το '+names[0]+' είναι '+pc+' φθηνότερο από το '+cmpName(next.i):names[0]+' is '+pc+' cheaper than '+cmpName(next.i);
  steps.push({title:el?'Πόσο φθηνότερο είναι το '+names[0]+' από το '+cmpName(next.i):'How much cheaper '+names[0]+' is than '+cmpName(next.i),
   text:'('+show(next.per)+' − '+show(best[0].per)+') ÷ '+show(next.per)+' × 100 = '+pc});
 }
 setToolResult(show(best[0].per),detail,{formula,steps,result:(list.length>1?names.join(', ')+': ':'')+show(best[0].per)});
 renderCmpDetails(list,list.length>1?best:[],show);
}
