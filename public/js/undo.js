// Undo after everything was cleared (AC, C with no number left, a held ⌫ or C, Esc): an Undo button at the bottom left of the
// display brings back what was there, in every mode. It stays until something new is typed or the mode changes; Ctrl+Z does
// the same. A lone number typed by itself isn't worth it: it is as quick to type again.
let undo=null;// {tab, back()} while it can be undone
// What is on screen now, as a function that puts it back; null when there is nothing worth keeping.
const UNDO_ICON='<svg viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5.6 2.8 2.4 6l3.2 3.2M2.8 6h6.4a4 4 0 0 1 0 8H6.4"/></svg>';
function undoState(){
 const tab=currentTab();
 if(mode==='calc'){
  if(!expression&&!caretTail&&!justCalculated&&!calcError)return null;
  const s=[caretTail,caretOn,carry,carryCx,resultNegated,expression,current,currentIsPercent,justCalculated,lastExpression,lastShown,lastResult,lastOperation,howData,calcHowData,calcError,numberClosed];
  return {tab,back(){[caretTail,caretOn,carry,carryCx,resultNegated,expression,current,currentIsPercent,justCalculated,lastExpression,lastShown,lastResult,lastOperation,howData,calcHowData,calcError,numberClosed]=s;render()}};
 }
 if(mode==='units'){
  const e=String(unitExpressions[unitSource]??'');
  if(['','0'].includes(e)||unitSourceTyped&&!unitReplaceOnNextKey&&/^[-−]?[\d.]*$/.test(e))return null;
  const x={...unitExpressions},s=[unitSource,unitActiveInput,unitSourceTyped,unitReplaceOnNextKey,unitError,unitNumberClosed];
  return {tab,back(){unitExpressions={...x};[unitSource,unitActiveInput,unitSourceTyped,unitReplaceOnNextKey,unitError,unitNumberClosed]=s;updateUnitsDisplay()}};
 }
 if(mode==='graph'){
  const fns=graph.fns.slice(),active=graph.active;
  return (fns[active]||'').length>1||fns.filter(Boolean).length>1?{tab,back(){graph.fns=fns;graph.active=active;graphChanged()}}:null;
 }
 const m=mode,inputs={...toolState[m]?.inputs},kind=toolKind[m];
 if(!toolResult?.main&&toolFilled().length<2)return null;
 return {tab,kind,back(){toolState[m]={inputs,result:null};renderTool();runActiveTool();saveTools();fitLayout()}};
}
// the fields on screen with something of the user's in them (not the VAT rate, /24 or today, which are there from the start)
function toolFilled(){
 const v=toolState[mode]?.inputs||{},d=TOOL_DEFAULTS[mode]||{},start=id=>typeof d[id]==='function'?d[id]():d[id]??'';
 return (KIND_FIELDS[mode]?kindFields():Object.keys(v)).filter(id=>String(v[id]??'')!==''&&v[id]!==start(id));
}
// is the mode on screen empty, as the clearing left it?
function undoStillEmpty(){
 if(mode==='calc')return !typedText()&&!justCalculated&&!calcError;
 if(mode==='units')return ['','0'].includes(String(unitExpressions[unitSource]??''));
 if(mode==='graph')return !graph.fns[graph.active];
 return !toolFilled().length;
}
// state: undoState() from just before the clearing
function offerUndo(state){
 // clearing an already empty screen again keeps the offer
 if(state)undo=state;
 syncUndo();
}
// Called whenever a mode draws its display: the offer goes as soon as there is something new, or another mode or kind.
function syncUndo(){
 if(undo&&(undo.tab!==currentTab()||undo.kind&&undo.kind!==toolKind[mode]||!undoStillEmpty()))undo=null;
 let b=$('#undoButton');
 if(!undo){b?.remove();return}
 const place=mode==='graph'?$('#calculatorDisplay .graph-box'):$('#calculatorDisplay');if(!place)return;
 if(!b){
  b=document.createElement('button');b.id='undoButton';b.type='button';b.className='undo-button';
  b.innerHTML=UNDO_ICON+'<span></span>';
  b.addEventListener('click',e=>{e.stopPropagation();runUndo()});
 }
 if(b.parentElement!==place)place.append(b);
 b.lastElementChild.textContent=t('undo');b.title=hasKeyboard()?t('undo')+' (Ctrl+Z)':'';
}
function runUndo(){
 if(!undo)return false;
 const u=undo;undo=null;$('#undoButton')?.remove();u.back();return true;
}
