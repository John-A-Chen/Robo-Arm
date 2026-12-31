import * as T from 'three'
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js'
import {MeshBVH} from 'three-mesh-bvh'
import {toCreasedNormals} from 'three/examples/jsm/utils/BufferGeometryUtils.js'
const $=id=>document.getElementById(id),D=JSON.parse($('model').textContent),V=(...args)=>new T.Vector3(...args)
const stage=$('stage'),scene=new T.Scene(),cam=new T.OrthographicCamera(-140,140,100,-100,1,2000)
cam.up.set(0,0,1)
const render=new T.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true})
render.setPixelRatio(Math.min(devicePixelRatio,1.6))
stage.prepend(render.domElement)
const ctl=new OrbitControls(cam,render.domElement),draw=()=>render.render(scene,cam)
ctl.addEventListener('change',draw)
new ResizeObserver(()=>{const a=stage.clientWidth,b=stage.clientHeight,w=Math.max(286,192*a/b);Object.assign(cam,{left:-w/2,right:w/2,top:w*b/a/2,bottom:-w*b/a/2});cam.updateProjectionMatrix();render.setSize(a,b);draw()}).observe(stage)
scene.add(new T.HemisphereLight(0xffffff,0xd1dfec,1.8))
for(const [x,y,z,e] of [[4,3,6,2],[-4,-6,3,1.4],[4,1,-3,.5]]){let l=new T.DirectionalLight(0xfff9f2,e);l.position.set(x,y,z);scene.add(l)}
let group=new T.Group();scene.add(group)
const cache={},R=(a,k='Z')=>new T.Matrix4()['makeRotation'+k](a),L=(x=0,y=0,z=0)=>new T.Matrix4().makeTranslation(x,y,z),mul=(...q)=>q.reduce((p,m)=>p.multiply(m),new T.Matrix4()),deg=Math.PI/180
function meshGeo(key,scale=1){
 const label=key+':'+scale
 if(cache[label])return cache[label]
 let g,arr=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer
 if(key in D.geo){
 const [p,t]=D.geo[key];g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(arr(p)),3))
 g.setIndex(new T.BufferAttribute(new Uint32Array(arr(t)),1));g.scale(scale,1,1)
 }else g=({
 Servo:()=>new T.BoxGeometry(23,20,34),Horn:()=>new T.CylinderGeometry(8,8,3,40).rotateZ(Math.PI/2),Pivot:()=>new T.CylinderGeometry(2,2,9,36).rotateZ(Math.PI/2),
 Plug:()=>new T.BoxGeometry(10.3,5.6,13).translate(-3.85,20.5,0),MotorEnd:()=>new T.BoxGeometry(6,17.8,13).translate(-.8,14,0),
 ball:()=>new T.SphereGeometry(5,64,42),can:()=>new T.CylinderGeometry(33,33,114,144)})[key]()
 g.computeBoundingBox();const vis=key in D.geo?toCreasedNormals(g,Math.PI*.19):g
 g.boundsTree=new MeshBVH(g,{maxLeafSize:8})
 return cache[label]={g,vis}
}
const colours={Palm:0x435667,palm:0x435667,wrist:0x74859a,IndexPad:0xffe8c9,ThumbPad:0xffa863,Tip:0xf4efe7,LinkPIP:0x126ca7,LinkDIP:0xe16e24,Housing:0x414a53,Lid:0x7d8994,MidL:0x8795a5,MidR:0x8795a5,Eye:0x8394a3,Carrier:0xd0d7da,Clamp:0x27857e,Plug:0x384353,Servo:0x203342,Horn:0x90a7bb,MotorEnd:0x394551,ball:0x008e82,can:0x008e82}
let parts=[],old=false,preset='index',q=[],selected='I',obj='none',solo=false,arrows=false,offset=[0,0,0],timer
const names={T:'Thumb',I:'Index',M:'Middle',R:'Ring',P:'Little',F:'Palm',O:'Object'}
const digits='IMRP',labels=['Thumb roll','Thumb curl','Index','Middle','Ring','Little']
const material=new Map()
function add(id,key,m,scale=1){
 const data=!old&&id=='P'&&['PlateL','PlateR','LinkPIP'].includes(key)?meshGeo('Little'+key):meshGeo(!old&&['PlateL','PlateR'].includes(key)?'Pivot'+key:key,scale)
 const matKey=key+id
 if(!material.has(matKey))material.set(matKey,new T.MeshStandardMaterial({color:colours[key]||0xe3e8e9,roughness:.69,metalness:.09,side:T.DoubleSide,transparent:id=='O',opacity:key=='can'?.39:.86,depthWrite:key!='can'}))
 const mat=material.get(matKey);mat.emissive.setHex(0)
 const ob=new T.Mesh(data.vis,mat);ob.matrixAutoUpdate=false;ob.matrix.copy(m)
 ob.visible=!solo||['T',selected,'O'].includes(id);group.add(ob)
 parts.push({id,key,m,ob,g:data.g,box:data.g.boundingBox.clone().applyMatrix4(m)})
}
function module(id,G,c){
 let [a,b,d,px,py,qx,qy,cx,cy,l,h,u,s]=D.state[Math.round(10*c)]
 let two=id=='T'&&!old,short=id=='P'||id=='T'&&old,f=short?30.1/37.58:1,j=short?18.15/22.14:id=='M'?26.1/22.14:1
 const at=(a,x,y)=>mul(G,L(x,y),R(a))
 for(let k of ['PlateL','PlateR','Spacer'])add(id,k,at(a),f)
 add(id,'LinkPIP',at(l,-2.45,-7.3),f)
 if(two)add(id,'ThumbPad',at(b,px,py))
 else{
 for(let k of ['MidL','MidR'])add(id,k,at(b,px*f,py*f),j)
 add(id,'LinkDIP',at(h,cx*f,cy*f),j)
 add(id,id=='I'&&!old?'IndexPad':'Tip',at(d,px*f+(qx-px)*j,py*f+(qy-py)*j),id=='M'?25.2/20.2:1)
 }
 const A=mul(at(u,-50.04,9),R(Math.PI,'X'))
 for(let k of ['Housing','Lid','Plug','MotorEnd'])add(id,k,A)
 add(id,'Eye',mul(A,L(s)))
}
const get=(id,k)=>parts.find(a=>a.id==id&&a.key==k)
const dir=(a,x=0,y=-1)=>(a.key=="ThumbPad"?V(...D.flats.thumbN):a.key=="IndexPad"?V(...D.flats.indexN):V(x,y,0)).transformDirection(a.m),tip=id=>get(id,id=='T'&&!old?'ThumbPad':id=='I'&&!old?'IndexPad':'Tip')
const pos=a=>(a.key=="ThumbPad"?V(22,-1,0).addScaledVector(V(...D.flats.thumbN),7.94):a.key=="IndexPad"?V(18.46,-4.21,0):V(12,-1,0)).applyMatrix4(a.m)
const vectors=[0x0b8575,0x1749cb].map(color=>{const arrow=new T.ArrowHelper(V(1,0,0),V(),22,color,5,3);arrow.traverse(o=>{o.renderOrder=50;if(o.material){o.material.depthTest=false;o.material.depthWrite=false;o.material.transparent=true}});scene.add(arrow);return arrow})
function update(){
 group.clear();parts=[]
 const [x,r,b]=old?[-21.646,48.626,44]:D.design
 const M=mul(L(-72,18,-25),R(-q[0]*deg,'X'))
 add('F',old?'palm':'Palm',L());add('F','wrist',L())
 if(!old)add('F','Clamp',L())
 add('F','Servo',L(-111,18,-17.5));add('F','Horn',L(-98,18,-25));add('F','Pivot',L(-62.9,18,-25))
 add('T',old?'thumb':'Carrier',M)
 module('T',mul(M,L(x+72,r),R(b*deg)),q[1])
 for(let i=0;i<4;i++)module(digits[i],mul(L(0,21.5*(1-i)),R(Math.PI/2,'X')),q[i+2])
 if(obj!='none')add('O',obj=='can'?'can':'ball',mul(L(...offset),L(...(obj=='can'?[63,-10,-60]:[37.121,21.449,-56.898]))))
 const a=tip('T'),f=tip(selected)
 ;[a,f].forEach((p,i)=>{const v=vectors[i];v.visible=arrows;v.position.copy(pos(p)).addScaledVector(dir(p),-22);v.setDirection(dir(p))})
 $('opp').textContent=(Math.acos(T.MathUtils.clamp(-dir(a).dot(dir(f)),-1,1))/deg).toFixed(1)+'°'
 const stroke=i=>D.state[Math.round(10*q[i])][12]
 $('travel').textContent=stroke(1).toFixed(2)+' mm';let fstroke=stroke(2+digits.indexOf(selected))
 $('mm').textContent=fstroke.toFixed(2)+' / 14 mm';$('rodName').textContent=names[selected]+' stroke';$('rod').style.width=fstroke/14*100+'%'
 $('caption').hidden=solo; $('caption').textContent=(old?'V3 · Legacy geometry':'V4 · Two-section thumb')+(solo?' / Isolated':'')
}
function closest(a,b,max=1e4){
 if(!a||!b)return Infinity
 const B=mul(a.m.clone().invert(),b.m)
 let d=a.g.boundsTree.closestPointToGeometry(b.g,B,{},null,.0001,max)
 return d?d.distance:Infinity
}
function inspect(){
 const hits=[],a=tip('T'),f=tip(selected),carrier=get('T',old?'thumb':'Carrier'),palm=get('F',old?'palm':'Palm')
 const target=parts.find(o=>o.id=='O')
 let d=closest(a,f),baseGap=closest(carrier,palm)
 $('gap').textContent=d.toFixed(2)+' mm';$('gapTitle').textContent=names[selected]+' tip gap'
 $('base').textContent=baseGap.toFixed(2)+' mm'
 let objGap={};if(target)for(let p of parts)if(p!=target){
  if(p.id=="F")continue
  let g=closest(p,target,objGap[p.id]??Infinity)
  if(g<(objGap[p.id]??Infinity))objGap[p.id]=g
 }
 for(let i=0;i<parts.length;i++)for(let j=i+1;j<parts.length;j++){
  let p=parts[i],v=parts[j]
  if(p.id==v.id&&!(p.id=='T'&&(p==carrier||p.key=='ThumbPad'||v.key=='ThumbPad')))continue
  if(p.key=='Horn'&&v==carrier)continue
  if(!p.box.intersectsBox(v.box))continue
  const B=mul(p.m.clone().invert(),v.m)
  if(p.g.boundsTree.intersectsGeometry(v.g,B)){
   hits.push([p,v])
   for(let m of [p,v])m.ob.material.emissive.setHex(0xcc1810)
  }
 }
 const fmt=o=>names[o.id]+' '+({thumb:'carrier',ThumbPad:'pad',IndexPad:'pad',Tip:'tip',PlateL:'left plate',PlateR:'right plate',MidL:'left plate',MidR:'right plate'}[o.key]||o.key)
 $('flag').className=hits.length?'bad':''
 $('flag').textContent=hits.length?'Surface contact · '+hits.map(v=>v.map(fmt).join(' / ')).slice(0,2).join('  +  ')+(hits.length>2?'  + '+(hits.length-2)+' more':''):'No mesh intersection detected in this pose'
 $('result').textContent=target?'Object gaps · '+Object.entries(objGap).filter(([k])=>k!='F').map(([k,v])=>names[k]+' '+v.toFixed(2)).join(' · ')+' mm':''
 draw();document.body.dataset.ready='yes'
 return hits
}
function refresh(now=false){
 update();draw();clearTimeout(timer);document.body.dataset.ready='pending';$('flag').textContent='Checking mesh clearance…'
 if(now)inspect();else timer=setTimeout(inspect,95)
}
function view(key){
 const focus=key=='focus',ctr=focus?pos(tip('T')).lerp(pos(tip(selected)),.5):V(-31,0,-30)
 ctl.target.copy(ctr);cam.zoom=focus?3.4:1.08;cam.position.copy(ctr).add(V(...({iso:[145,420,186],side:[0,490,0],end:[500,0,0],under:[1,8,-490],focus:[88,450,53]})[key]))
 cam.updateProjectionMatrix();ctl.update();draw()
}
for(let k of ['iso','side','end','under','focus'])$(k).onclick=()=>view(k)
function sync(){
 $('target').value=selected;$('obj').value=obj;$('offsets').hidden=obj=='none'
 for(let i=0;i<9;i++){let v=i<6?q[i]:offset[i-6];$('q'+i).value=v;$('v'+i).textContent=v.toFixed(i<6?1:0)+(i<6?'°':' mm')}
 $('status').textContent=''
}
function load(k){
 preset=k;old=k=='legacy';q=[...(old?[80,56,56,20,20,20]:D.poses[k])];obj=['can','gauge'].includes(k)?k:'none';selected=k=='middle'?'M':'I';offset=[0,0,0]
 Array.from($('tabs').children).forEach(btn=>btn.setAttribute('aria-pressed',btn.dataset.pose==k))
 solo=false;$('isolate').setAttribute('aria-pressed',false);sync();refresh();view('iso')
}
for(let [key,label] of Object.entries({open:'Open',index:'Index pinch',middle:'Middle pinch',gauge:'10 mm gauge',can:'66 mm cylinder',legacy:'V3 collision'})){
 let b=document.createElement('button');b.textContent=label;b.dataset.pose=key;b.onclick=()=>load(key);if(key=='legacy')b.className='legacy';$('tabs').appendChild(b)
}
for(let [i,label] of [...labels,'Move X','Move Y','Move Z'].entries()){
 const div=document.createElement('div');div.innerHTML='<label for="q'+i+'">'+label+'<output id="v'+i+'"></output></label><input type="range" id="q'+i+'" min="'+(i<6?0:-90)+'" max="'+(i==0?130:i<6?65:90)+'" step="'+(i<6?.1:1)+'">'
 $(i<6?'sliders':'offsets').appendChild(div)
 $('q'+i).oninput=e=>{if(i<6)q[i]=+e.target.value;else offset[i-6]=+e.target.value;sync();refresh()}
}
$('obj').onchange=e=>{obj=e.target.value;offset=[0,0,0];sync();refresh()}
$('target').onchange=e=>{selected=e.target.value;sync();refresh()}
$('normals').onclick=e=>{arrows=!arrows;e.target.setAttribute('aria-pressed',arrows);refresh()}
$('isolate').onclick=e=>{solo=!solo;e.target.setAttribute('aria-pressed',solo);refresh()}
$('reset').onclick=()=>load(preset)
$('save').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify({version:old?3:4,angles_deg:Object.fromEntries(labels.map((k,i)=>[k,q[i]])),selected,obj,offset_mm:offset},null,2)],{type:'application/json'}));const a=document.createElement('a');a.download='hand-pose.json';a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),500)}
$('stop').onclick=async()=>{
 clearTimeout(timer);const i=2+digits.indexOf(selected),original=q[i]
 $('status').textContent='Searching from the open position…';$('stop').disabled=true
 await new Promise(resolve=>setTimeout(resolve,20))
 let reason='',last=-1
 function contact(c){
  q[i]=c;update()
  let group=parts.filter(p=>p.id==selected),others=parts.filter(p=>p.id!=selected)
  for(let a of group)for(let b of others)if(a.box.intersectsBox(b.box)&&a.g.boundsTree.intersectsGeometry(b.g,mul(a.m.clone().invert(),b.m))){reason=names[a.id]+' '+(a.key=='IndexPad'?'pad':a.key)+' / '+names[b.id]+' '+(b.key=='ThumbPad'?'pad':b.key);return true}
  return false
 }
 for(let c=0;c<=65;c++){
  if(contact(c)){
   if(c>0)for(let j=1;j<10;j++){let v=c-1+j/10;if(contact(v))break;last=v}
   break
  }
  last=c
 }
 q[i]=last<0?original:last;sync();refresh(true)
 $('status').textContent=last<0?'Selected finger already blocked at 0°.':reason?'Last clear '+last.toFixed(1)+'° · '+reason:'Clear to 65° on the sampled path.'
 $('stop').disabled=false
}
$('spec').textContent='The roll axis is 3.5 mm inboard of the index. The first curl joint sits '+(-D.design[0])+' mm behind the finger row on a '+D.design[1]+' mm radius. Carrier pitch is '+D.design[2]+'°. The first four-bar keeps its original dimensions. The two modelled flats face one another at the index preset, with 34.2 mm² of projected overlap and 0.12 mm between them.'
$('fea').innerHTML='<tr><th>Load</th><th>V3 mm</th><th>V4 mm</th><th>V4 factor</th></tr>'+Object.entries({open4:'Open · 4 × 100 N',fist4:'Fist · 4 × 100 N',pinky160:'Little · 160 N',side20:'Index side · 20 N'}).map(([key,n])=>'<tr><td>'+n+'</td><td>'+D.V3.results[key].max_mm.toFixed(3)+'</td><td>'+D.V4.results[key].max_mm.toFixed(3)+'</td><td>'+D.V4.results[key].factor.toFixed(2)+'</td></tr>').join('')
$('stress').textContent='1.75 mm maximum mesh size. The finer 1.4 mm check gives '+D.detail.results.open4.max_mm.toFixed(3)+' mm open and a factor of '+D.detail.results.open4.factor.toFixed(2)+'. The 3.6 mm coarse check gives '+D.coarse.results.open4.factor.toFixed(2)+', below target. Local stress is mesh-sensitive.'
$('loading').remove();load('index')
