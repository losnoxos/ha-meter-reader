// Local Home Assistant panel. Only static markup is inserted as HTML.
class MeterReaderWizard extends HTMLElement {
  set hass(value) {
    this.api=value
    if(this.isConnected && !this.dispose) this.mount()
  }
  connectedCallback(){if(this.api&&!this.dispose)this.mount()}
  disconnectedCallback(){this.dispose?.();this.dispose=null}
  mount(){
const requested=new URLSearchParams(location.search).get('entry')
const setup=requested?.startsWith('setup_')
const root=this.shadowRoot||this.attachShadow({mode:'open'})
const en=!(this.api.language||this.api.locale?.language||'en').startsWith('de')
const t=(de,english)=>en?english:de
root.innerHTML=`<style>
.wrap{margin:2em auto;max-width:760px;padding:0 16px;background:#111719;color:#e2edef;font:16px/1.5 system-ui}
button{border:0;border-radius:20px;background:#67d3f6;color:#082330;padding:10px 16px;margin:6px;cursor:pointer}
button:disabled{opacity:.4}canvas{display:block;width:100%;height:auto;cursor:crosshair;background:#23343a;border-radius:14px}output{display:block;color:#70e1c4;font-weight:600;margin:14px 0}
small{display:block;color:#b1c8cc;margin:12px 0}
canvas{touch-action:none;outline-offset:3px;cursor:default}
canvas:focus-visible,button:focus-visible{outline:2px solid #67d3f6}
.actions,#slots{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.actions button,#slots button{margin:0;font:inherit;font-size:14px}
.actions{margin-top:12px}
.actions button:not(#save):not(#start),#slots button{background:#23343a;color:#daeff6}
#slots{margin:10px 0}
#slots button{flex:1;padding:6px 4px;min-width:32px;border:1px dashed #7b909a}
#slots .placed{border:1px solid currentColor;color:#53ffab}
#slots .placed:nth-child(n+6){color:#ffe572}
#slots button[aria-pressed=true]{background:#e2edef;color:#10212a!important;border:1px solid white}
#save{margin-left:auto}
#remove:not(:disabled){color:#ffb4a9}
#warning{color:#ffd590;margin:5px 0}
#selection{margin-left:auto;color:#d9e8ef;font-size:14px}
output{margin:6px 0}
button:disabled{cursor:default}

.wrap{max-width:1220px;margin:0 auto;padding:18px}
h1{font-size:25px;margin:0}#info{margin:8px 0 16px}
main{display:grid;grid-template-columns:1.26fr 1fr;gap:22px;align-items:start}
section,aside{min-width:0}aside{background:#192327;border:1px solid #334347;border-radius:16px;padding:18px}
#value{font-size:clamp(28px,3vw,42px);line-height:1.3;font-variant-numeric:tabular-nums;color:#8ce5ce}
#state{min-height:44px;margin:8px 0;color:#d9e8ef;font-size:15px}
#control{width:100%;display:block;border-radius:10px;max-height:46vh;object-fit:contain;background:#101718}
#control[hidden]{display:none}
#warning:empty{display:none}
#slots button{min-width:31px;white-space:nowrap}#slots button:nth-child(n+6){flex:1.6;min-width:48px}
#slots .next:not([aria-pressed=true]){border-color:#67d3f6;color:#67d3f6;background:#193a49}
#selection{font-variant-numeric:tabular-nums}
a{color:#67d3f6}input[type=file]{max-width:100%}
#flip{margin:6px 0}#retry{margin:6px 0}
@media(max-width:900px){main{grid-template-columns:1fr}.wrap{max-width:690px}#slots{gap:4px}#slots button{font-size:13px}#slots button:nth-child(n+6){min-width:52px}}
@media(max-width:530px){#slots{display:grid;grid-template-columns:repeat(20,1fr)}#slots button{grid-column:span 4}#slots button:nth-child(n+6){grid-column:span 5}.actions button{padding:9px}#save{margin:0}}

:host{display:block;height:100%;overflow:auto;background:#111719;color-scheme:dark}
.wrap{box-sizing:border-box}h2{font-size:18px;margin:0 0 10px}select{max-width:100%;padding:10px;border-radius:10px;background:#23343a;color:white;font:inherit}
#notice{color:#ffcb83}#second img{max-width:49%;border-radius:8px}#second{margin-top:16px;border-top:1px solid #536671;padding-top:16px}
#save,#check{width:100%;font-size:16px;font-weight:600;margin:12px 0}
#cancel{background:#32434b;color:white}label{display:flex;align-items:center;gap:8px}
input[type=checkbox]{width:21px;height:21px;accent-color:#67d3f6;flex-shrink:0}
[hidden]{display:none!important}#secondValue{font-size:24px;color:#8ce5ce}
</style>
<div class="wrap">
<h1><a href="/config/integrations/integration/meter_reader" aria-label="${t('Zur Integration','Back to integration')}">←</a> Meter Reader · ${t('Kalibrierung','Calibration')}</h1>
<div id="intro"><p><strong>${t('Lass zwischen den beiden Aufnahmen etwa einen Liter Wasser durch den Zähler laufen.','The second check requires water use between two photos.')}</strong>
${t('Nimm zuerst das Referenzbild auf. Fülle danach zum Beispiel eine Gießkanne und starte dann die Gegenprobe.','Capture the reference first. Then fill a watering can with a litre of water, for example. Only then take the second photo.')}</p>
<small>${t('Reguläre Ablesungen pausieren während der Kalibrierung. Der Wasserverbrauch für die Gegenprobe zählt bei der Ersteinrichtung noch nicht mit.','Normal readings pause during calibration. Water used for verification during initial setup is excluded.')}</small>
<div class="actions"><select id="entry" aria-label="Meter"></select>
<button id="start" disabled>1 · ${t('Referenzbild aufnehmen','Capture reference')}</button>
<button id="cancel" hidden>${t('Abbrechen','Cancel')}</button></div>
</div><p role="status" id="notice"></p>
<button id="return" hidden>${t('Zurück zur Einrichtung','Return to setup')}</button>
<main id="work" hidden>
<section id="editor">
<h2>2 · ${t('Rollen und Zeiger markieren','Mark wheels and pivots')}</h2>
<p id="info">${t('Z1–Z5 von links nach rechts. Danach die roten Drehpunkte von rechts oben nach links unten markieren.','Z1–Z5 from left to right. Then mark the red pivots from top right to bottom left.')}</p>
<div class="actions"><output id="step" aria-live="polite"></output><span id="selection"></span></div>
<div id="slots"></div><canvas id="area" width="640" height="480" tabindex="0" aria-label="M100" aria-describedby="hint"></canvas>
<small id="limit"></small><div id="warning" role="status"></div>
<button id="flip" hidden>${t('Zeigerreihenfolge umkehren','Reverse dial order')}</button>
<div class="actions"><button id="remove">${t('Punkt löschen','Delete point')}</button>
<button id="undo">${t('Rückgängig','Undo')}</button>
<button id="clear">${t('Alle löschen','Clear all')}</button></div>
<small id="hint">${t('Punkte ziehen oder mit Pfeiltasten verschieben. Mit Entf löschen. Nach Änderungen ist eine neue Gegenprobe erforderlich.','Drag points or use arrow keys. Delete removes a point. Any edit requires a new check.')}</small></section>
<aside>
<h2>${t('Referenzwert','Reference reading')}</h2>
<output id="value" aria-live="polite">—</output>
<div id="state" role="status"></div>
<img id="control" hidden alt="M100">
<label><input id="checked" type="checkbox" disabled>${t('Wert und Zeiger stimmen mit dem Foto überein.','Reading and pointers match the photo.')}</label>
<section id="verification" hidden><h2 style="margin-top:18px">3 · ${t('Gegenprobe','Second reading')}</h2>
<p>${t('Entnimm jetzt Wasser und nimm das zweite Foto auf. Du kannst es bestätigen, sobald der Stand die nächste Litergrenze erreicht hat und die Prüfung erfolgreich war.','Use water now. The second checkbox is enabled only after a plausible increase in whole litres.')}</p>
<strong id="target" aria-live="polite"></strong>
<button id="check" disabled>${t('Gegenprobe aufnehmen','Capture second image')}</button>
<div id="feedback" role="status" style="color:#ffcb83"></div>
<div id="second" hidden>
<output id="secondValue"></output><img id="photo2" alt="JPEG"> <img id="control2" alt="M100">
<p id="details"></p>
<label><input id="approve" type="checkbox" disabled>${t('Zweiter Stand und Differenz geprüft.','Second reading and difference verified.')}</label></div>
<button id="save" disabled>4 · ${setup?t('Zählerstand setzen','Set meter reading'):t('Kalibrierung speichern','Save calibration')}</button>
<small>${setup?t('Der zweite Stand wird beim Hinzufügen des Zählers auf ganze Liter genau übernommen. Im nächsten Schritt wählst du das Ableseintervall.','Adding the meter uses the verified second reading in whole litres. Choose the reading interval next.'):t('Dein bisheriger Zählerstand bleibt erhalten.','Your existing total is unchanged.')}</small>
</section></aside></main></div>`
const el=id=>root.getElementById(id)
const canvas=el('area'),ctx=canvas.getContext('2d')
let points=Array(9).fill(null),image=null,selected=-1,drag=null,historyStack=[]
const localEditor=true
const label=i=>i<5?'Z'+(i+1):[100,10,1,en?'0.1':'0,1'][i-5]+' L'
const names=i=>i<5?(en?'Wheel ':'Rolle ')+(i+1):(en?'Pointer pivot · ':'Zeigermitte · ')+[100,10,1,en?'0.1':'0,1'][i-5]+' L'
const slots=points.map((_,i)=>{
 const b=document.createElement('button')
 b.textContent=i+1
 b.onclick=()=>{if(!drag){selected=i;canvas.focus({preventScroll:true});draw()}}
 el('slots').append(b)
 return b
})
function nextSlot(){
 return selected>=0&&!points[selected]?selected:points.indexOf(null)
}
function orderWrong(){
 const dials=points.slice(5).filter(Boolean)
 return dials.some(([x],i)=>i&&dials[i-1][0]<=x)
}
function problem(){
 if(localEditor&&orderWrong())return en?'Check the M100 dials from right to left: 100 L, 10 L, 1 L, 0.1 L.':'M100-Zeiger von rechts nach links prüfen · 100 L, 10 L, 1 L, 0,1 L.'

 const wheels=points.slice(0,5).filter(Boolean)
 if(wheels.some(([x],i)=>i&&wheels[i-1][0]>=x))return en?'Move wheels 1–5 into left-to-right order.':'Rollen 1–5 von links nach rechts anordnen.'
 for(let i=0;i<9;i++){
  if(!points[i])continue
  const [x,y]=points[i]
  for(let j=0;j<i;j++){
   const p=points[j]
   if(p&&Math.hypot(x-p[0],y-p[1])<5)return (en?'Separate points ':'Punkte weiter auseinanderziehen · ')+(j+1)+' / '+(i+1)
  }
 }
 return ''
}
function badge([x,y],i){
 const width=i<5?26:50
 return [Math.max(0,Math.min(640-width,x-width/2)),y<30?y+13:y-30,width]
}
function draw(){
 const next=nextSlot(),p=points[selected],issue=problem()
 el('remove').disabled=!p||!!drag
 el('undo').disabled=!historyStack.length||!!drag
 el('clear').disabled=!points.some(Boolean)||!!drag

 el('warning').textContent=issue
 el('flip').hidden=!localEditor||!orderWrong()||!points.slice(5).every(Boolean)
 updatePreview(issue,next)
 el('step').textContent=!image?'':next===-1?(en?'Review all nine points':'Alle neun Punkte prüfen'):(en?'Next · ':'Weiter · ')+names(next)
 el('selection').textContent=p?names(selected)+' · '+p[0]+' × '+p[1]+' px':''
 ctx.clearRect(0,0,640,480)
 if(image)ctx.drawImage(image,0,0)
 slots.forEach((b,i)=>{
  b.textContent=label(i)
  b.classList.toggle("next",i===next&&!!image)
  b.disabled=!image
  b.title=names(i)
  b.setAttribute('aria-label',(i+1)+' · '+names(i))
  b.setAttribute('aria-pressed',String(i===selected))
  b.classList.toggle('placed',!!points[i])
 })
 const order=points.map((_,i)=>i).filter(i=>points[i]&&i!==selected)
 if(p)order.push(selected)
 for(const i of order){
  const [x,y]=points[i], active=i===selected
  const color=active?'#fff':i<5?'#53ffab':'#ffe572'
  ctx.beginPath();ctx.arc(x,y,active?11:9,0,Math.PI*2)
  ctx.strokeStyle='#10212a';ctx.lineWidth=4;ctx.stroke()
  ctx.strokeStyle=color;ctx.lineWidth=2;ctx.stroke()
  ctx.fillStyle=color;ctx.fillRect(x-1,y-1,3,3)
  const [bx,by,width]=badge(points[i],i)
  ctx.fillStyle=active?'#fff':'#10212a';ctx.fillRect(bx,by,width,17)
  ctx.fillStyle=active?'#10212a':color;ctx.font='bold 13px sans-serif';ctx.textAlign='center';ctx.fillText(label(i),bx+width/2,by+13)
 }
 canvas.style.cursor=drag?'grabbing':!image||next===-1?'default':'crosshair'
}
// Snapshots are shallow because every edit replaces a coordinate pair.
function snapshot(){return {points:points.slice(),selected}}
function remember(before){
 historyStack.push(before)
 if(historyStack.length>100)historyStack.shift()
}
function restore(before){
 points=before.points;selected=before.selected;draw()
}
function position(e){
 const r=canvas.getBoundingClientRect()
 return [(e.clientX-r.left)*640/r.width,(e.clientY-r.top)*480/r.height]
}
function bounded(x,y){
 return [Math.max(0,Math.min(639,Math.round(x))),Math.max(0,Math.min(479,Math.round(y)))]
}
function hit([x,y],touch){
 const radius=Math.min(24,Math.max(13,(touch?20:9)*640/canvas.getBoundingClientRect().width))
 let nearest=-1,distance=radius
 for(const [i,p] of points.entries()){
  if(!p)continue
  const d=Math.hypot(x-p[0],y-p[1])
  if(d<distance||(i===selected&&d===distance)){distance=d;nearest=i}
 }
 if(nearest!==-1)return nearest
 return points.findIndex((p,i)=>{
  if(!p)return false
  const [bx,by,width]=badge(p,i)
  return x>=bx&&x<=bx+width&&y>=by&&y<=by+17
 })
}
canvas.onpointerdown=e=>{
 if(!image||drag||e.button!==0)return
 const start=position(e),found=hit(start,e.pointerType==='touch')
 const i=found<0?nextSlot():found
 if(i<0)return
 canvas.focus({preventScroll:true})
 if(e.isTrusted)canvas.setPointerCapture(e.pointerId)
 drag={id:e.pointerId,start,origin:points[i],before:snapshot()}
 selected=i
 if(!drag.origin)points[i]=bounded(...start)
 draw()
}
function move(e){
 const [x,y]=position(e)
 if(!drag){
  if(image)canvas.style.cursor=hit([x,y],false)>=0?'grab':nextSlot()>=0?'crosshair':'default'
  return
 }
 if(e.pointerId!==drag.id)return
 const {origin,start}=drag
 points[selected]=origin?bounded(origin[0]+x-start[0],origin[1]+y-start[1]):bounded(x,y)
 draw()
}
canvas.onpointermove=move
canvas.onpointerup=e=>{
 if(!drag||drag.id!==e.pointerId)return
 move(e)
 const {before,origin}=drag
 drag=null
 if(!origin||origin.some((v,i)=>v!==points[selected][i]))remember(before)
 draw()
}
function cancel(){
 if(!drag)return
 const {before,id}=drag
 drag=null
 if(canvas.hasPointerCapture(id))canvas.releasePointerCapture(id)
 restore(before)
}
canvas.onpointercancel=canvas.onlostpointercapture=e=>{if(drag?.id===e.pointerId)cancel()}
el('remove').onclick=()=>{
 if(!points[selected]||drag)return
 remember(snapshot());points[selected]=null;draw()
}
el('clear').onclick=()=>{
 if(drag||!points.some(Boolean))return
 remember(snapshot());points.fill(null);selected=-1;draw()
}
el('undo').onclick=()=>{if(!drag&&historyStack.length)restore(historyStack.pop())}
const events=new AbortController()
root.addEventListener('keydown',e=>{
 if(!image||e.target.tagName==='INPUT')return
 if(e.key==='Escape'){cancel();return}
 if(drag)return
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){
  e.preventDefault();el('undo').click();return
 }
 const p=points[selected]
 if(!p)return
 if(e.key==='Delete'||e.key==='Backspace'){
  e.preventDefault();el('remove').click();return
 }
 const step={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key]
 if(!step||e.altKey||e.ctrlKey||e.metaKey)return
 e.preventDefault()
 remember(snapshot());points[selected]=bounded(p[0]+step[0],p[1]+step[1]);draw()
},{signal:events.signal})
el('flip').onclick=()=>{
 if(drag||!points.slice(5).every(Boolean))return
 remember(snapshot());points=points.slice(0,5).concat(points.slice(5).reverse())
 selected=-1;draw()
}

const messages={
 empty:['Nach dem neunten Punkt erscheinen hier die Ablesung und das Kontrollbild.','After the ninth point the reading and annotated image appear here.'],
 invalid:['Bitte die markierten Positionen prüfen.','Check the marked positions.'],
 pending:['Bild wird ausgewertet …','Processing image …'],
 candidate:['Grüne Rahmen zeigen die Ziffern, blaue Linien die erkannten Zeiger.','Green boxes mark digits and blue lines mark the detected pointers.'],
 fine_dial_boundary:['Zehntelliter unsicher. Nur den angezeigten Literstand prüfen.','Tenths uncertain. Verify only the displayed whole litres.'],
 litre_boundary:['Die Literstelle ist unsicher. Prüfe sie nach etwas Wasserverbrauch mit einem neuen Foto.','Whole litres are uncertain. Take another photo after some water use.'],
 ambiguous:['Grenzstellung am kleinsten Zeiger. Mit einem anderen Foto prüfen.','The finest pointer is on a boundary. Check another photo.'],
 dark:['Bild zu dunkel. Bitte ein beleuchtetes Foto wählen.','Image too dark. Choose a well-lit photo.'],
 no_geometry:['Die vier Zeigerachsen wurden nicht erkannt. Mittelpunkte und Montage prüfen.','Could not match the four pivots. Check centres and mount.'],
 dial_mismatch:['Die Zeiger passen nicht zusammen. Zuordnung und Drehpunkte prüfen.','Inconsistent dials. Check their order and centres.'],
 pointer_uncertain:['Zeiger unsicher. Prüfe die Drehpunkte am gelben Kreis.','Uncertain pointer. Check the pivots in the yellow circles.'],
 digit_uncertain:['Ziffer unsicher. Prüfe den roten Rahmen und die Rollenmitte.','Uncertain digit. Check the red box and wheel centre.'],
 bounds:['Prüfe die neun Markierungen. Liegen sie zu weit auseinander, richte die Kamera mittig aus und vergrößere den Abstand zum Zähler.','Check all nine marks. If they are too far apart, centre the camera and move it farther from the meter.'],
 invalid_image:['Ungültiges JPEG. Anderes Foto auswählen.','Invalid JPEG. Choose another photo.'],
}

Object.assign(messages,{
 editor_active:['Schließe zuerst den anderen Kalibrierungsdialog und lade diese Seite neu.','Close the other calibration dialog first and reload this page.'],
 busy:['Kamera beschäftigt. Bitte kurz warten.','Camera busy. Please wait.'],
 same_image:['Identisches Bild. Kamera und Bildspeicher prüfen.','Identical image. Check the camera cache.'],
 unchanged:['Das zweite Häkchen bleibt gesperrt. Die Literstelle ist unverändert. Noch etwas Wasser entnehmen und „Gegenprobe aufnehmen“ erneut drücken. Das Referenzbild bleibt erhalten.','The second checkbox stays locked because the whole-litre reading has not changed. Use a little more water and capture the second image again. Your reference is retained.'],
 decrease:['Rückgang erkannt. Zuordnung prüfen.','Reading decreased. Check the layout.'],
 jump:['Anstieg zu groß. Markierungen prüfen.','Implausible increase. Check the marks.'],
 camera_error:['Kein Kamerabild empfangen.','No camera image received.'],
 wrong_size:['JPEG in 640 × 480 erforderlich.','640 × 480 JPEG required.'],
 expired:['Sitzung abgelaufen. Nimm ein neues Referenzbild auf. Ist der Dialog geschlossen, starte die Kalibrierung erneut.','Session expired. Capture a new reference. If the dialog has closed, restart calibration.'],
 entry:['Zähler nicht verfügbar. Starte die Einrichtung oder Kalibrierung über Meter Reader erneut.','Meter unavailable. Restart setup or calibration from Meter Reader.'],
 confirm:['Bitte Zählerstand erneut prüfen.','Please review the reading again.'],
 verify_first:['Neue Gegenprobe erforderlich.','A new second reading is required.']
})
const message=key=>messages[key]?.[en?1:0]||t('Vorgang fehlgeschlagen. Bitte erneut versuchen.','Operation failed. Please retry.')
let session,revision,proof,expires,debounce,lastKey,disposed=false,sequence=0
const call=(action,extra={})=>this.api.callWS({type:'meter_reader/calibration',action,entry_id:requested,...(session?{session}:{}),...extra})
const display=r=>r.litres==null?'—':(r.exact?Number(r.exact):r.litres/1000).toFixed(r.exact?4:3).replace('.',en?'.':',')+' m³'
function picture(id,encoded,jpeg=false){
 const img=el(id)
 img.hidden=!encoded
 if(encoded)img.src=(jpeg?'data:image/jpeg;base64,':'data:image/png;base64,')+encoded
 else img.removeAttribute('src')
}
function resetProof(){
 if(!revision||!el('checked').checked)el('verification').hidden=true
 el('feedback').textContent=''
 proof=null
 el('second').hidden=true
 el('approve').checked=false
 el('approve').disabled=true
 el('save').disabled=true
 picture('photo2');picture('control2')
}
function lock(flag){
 if(disposed)return

 el('editor').inert=flag
 el('entry').disabled=flag||!!session
 el('start').disabled=flag||!el('entry').value
 el('start').hidden=!!session
 el('cancel').hidden=!session
 el('cancel').disabled=flag
 el('checked').disabled=flag||!revision
 el('approve').disabled=flag||!proof
 el('verification').hidden=!revision||!el('checked').checked
 el('check').disabled=flag||!revision||!el('checked').checked
 el('save').disabled=flag||!proof||!el('approve').checked||!el('checked').checked
}
function end(){
 clearTimeout(expires);clearTimeout(debounce)
 session=revision=lastKey=image=drag=null
 sequence++
 points.fill(null);selected=-1;historyStack=[]
 ctx.clearRect(0,0,640,480)
 picture('control');resetProof()
 el('work').hidden=true
 el('checked').checked=false
 lock(false)
}
function failure(e){
 if(disposed)return
 if(e.code==='expired'||e.code==='entry')end()
 el('notice').textContent=message(e.code)
}
function updatePreview(issue,next){
 const key=drag||issue||next!==-1?'':JSON.stringify(points)
 if(lastKey===key)return
 lastKey=key
 const seq=++sequence
 clearTimeout(debounce)
 revision=null;resetProof()
 el('checked').checked=false
 el('value').textContent='—'
 el('target').textContent=''
 picture('control')
 el('notice').textContent=''
 el('state').textContent=message(key?'pending':issue?'invalid':'empty')
 lock(false)
 if(!key)return
 const analyze=async(attempt=0)=>{
  if(sequence!==seq)return
  try{
   const r=await call('preview',{points:JSON.parse(key)})
   if(sequence!==seq)return
   revision=r.revision
   el('value').textContent=display(r)
   if(revision){
    const target=display({litres:r.litres+1})
    el('target').textContent=t('Nächste Litergrenze · ','Next whole-litre mark · ')+target
   }
   picture('control',r.overlay)
   el('state').textContent=message(r.reason==='fine_dial_boundary'&&r.litres==null?'ambiguous':r.reason)
   lock(false)
  }catch(e){
   if(sequence!==seq)return
   if(e.code==='busy'&&attempt<5){debounce=setTimeout(()=>analyze(attempt+1),350);return}
   el('state').textContent=message(e.code)
   if(e.code==='expired'||e.code==='entry')failure(e)
  }
 }
 debounce=setTimeout(analyze,250)
}
el('start').onclick=async()=>{
 lock(true)
 el('notice').textContent=t('Referenzbild wird aufgenommen …','Capturing reference …')
 try{
  const result=await call('reference')
  if(disposed){call('cancel',{session:result.session}).catch(()=>{});return}
  session=result.session
  el('limit').textContent=t('Zeit für die Gegenprobe ab Referenzbild · ','Verification time from reference capture · ')+Math.round(result.ttl/60)+' min'
  expires=setTimeout(()=>failure({code:'expired'}),result.ttl*1000)
  const img=new Image()
  img.src='data:image/jpeg;base64,'+result.image
  await img.decode()
  if(disposed||session!==result.session)return
  image=img
  points=result.points?.map(p=>p.slice())||Array(9).fill(null)
  el('work').hidden=false
  draw()
 }catch(e){failure(e)}
 finally{lock(false)}
}
el('checked').onchange=()=>{
 resetProof();lock(false)
 if(el('checked').checked)el('verification').scrollIntoView({block:'nearest'})
}
el('return').onclick=()=>{
 window.close()
 el('notice').textContent=t('Wechsle zum ersten Tab. Dort wartet Schritt 3 von 4 auf deine Bestätigung.','Switch to the first tab to confirm step 3 of 4.')
}
el('approve').onchange=()=>lock(false)
el('check').onclick=async()=>{
 resetProof();lock(true)
 const id=session
 el('notice').textContent=t('Gegenprobe läuft …','Checking second reading …')
 try{
  const r=await call('verify',{revision,confirmed:true})
  if(disposed||id!==session)return
  proof=r.proof
  el('notice').textContent=''
  el('second').hidden=false
  el('secondValue').textContent=display(r)
  if(r.delta!=null){
   const difference=document.createElement('small')
   difference.textContent=t('Differenz der ganzen Liter','Whole-litre difference')+' · '+(r.delta>0?'+':'')+r.delta+' L'
   el('secondValue').append(difference)
  }
  el('details').textContent=proof?t('Vergleiche beide Bilder und bestätige den zweiten Stand.','Compare both images and confirm the second reading.'):message(r.reason==='fine_dial_boundary'?'ambiguous':r.reason)
  el('details').style.color=proof?'#8ce5ce':'#ffcb83'
  picture('photo2',r.image,true);picture('control2',r.overlay)
  el('second').scrollIntoView({block:'nearest'})
 }catch(e){
  if(disposed||id!==session)return
  if(e.code==='expired'||e.code==='entry')failure(e)
  else {
   el('notice').textContent=''
   el('feedback').textContent=message(e.code)+' '+t('Die Markierungen bleiben erhalten. Bitte die Gegenprobe wiederholen.','Your points are retained. Try the second capture again.')
  }
 }
 finally{lock(false)}
}
el('save').onclick=async()=>{
 lock(true)
 try{
  await call('save',{revision,proof,confirmed:true})
  if(disposed)return
  end()
  if(requested?.startsWith('setup_')){
   el('intro').hidden=true
   el('return').hidden=false
  }
  el('notice').textContent=requested?.startsWith('setup_')
   ? t('Gegenprobe bestanden. Wähle im ersten Tab das Ableseintervall und schließe die Einrichtung ab.','Verification passed. Choose the interval in the first tab and finish setup.')
   : t('Kalibrierung gespeichert. Der nächste gültige Messwert wird automatisch übernommen.','Calibration saved. The next valid reading will be applied automatically.')
  el('notice').scrollIntoView({block:'nearest'})
 }catch(e){failure(e)}
 finally{lock(false)}
}
el('cancel').onclick=async()=>{
 lock(true)
 try{await call('cancel');if(disposed)return;end();el('notice').textContent=t('Abgebrochen. Bisherige Kalibrierung unverändert.','Cancelled. Previous calibration unchanged.')}
 catch(e){failure(e)}
 finally{lock(false)}
}
this.dispose=()=>{
 disposed=true
 events.abort()
 if(session)call('cancel').catch(()=>{})
 end()
 root.replaceChildren()
}

this.api.callWS({type:'meter_reader/calibration',action:'list',...(requested?{entry_id:requested}:{})}).then(entries=>{
 if(disposed)return
 for(const entry of entries){
  const option=new Option(entry.title,entry.id)
  el('entry').add(option)
  if(requested===entry.id)option.selected=true
 }
 if(!entries.length)failure({code:'entry'})
 lock(false)
}).catch(failure)
  }
}
if(!customElements.get('meter-reader-wizard'))customElements.define('meter-reader-wizard',MeterReaderWizard)
