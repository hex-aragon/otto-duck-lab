// 단계별 3D 그림 공용 엔진 (foot-3d.html, insert-fix.html)
// 물체 = {make, pos, axis, kf:[[초, 바깥쪽거리, 옆x, 옆y, 옆z]], spin:[시작초, 끝초, 바퀴]}
const G3={};
(function(){
const COL={ftop:0xf2b705,fside:0x5aa9e6,pla:0xf0846a,tpu:0xd9dbe0,sp:0xf2b705,brass:0xa8700c,steel:0x59636f,servo:0x2b2f36,horn:0xb9c0c8};
G3.COL=COL;
const el=document.getElementById('view');
let R,S,C,ctl,group,items=[],t0=0,cur=0,tok=0;
const V=(x,y,z)=>new THREE.Vector3(x,y,z);
G3.V=V;
const mat=(c,o)=>new THREE.MeshStandardMaterial({color:c,roughness:.6,transparent:o!==undefined&&o<1,opacity:o===undefined?1:o,depthWrite:!(o<1),side:THREE.DoubleSide});
G3.mat=mat;
const cache={};
async function geo(f){if(!cache[f]){const j=await(await fetch('stl/'+f+'.json')).json();const b=atob(j.data),a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);const g=new THREE.STLLoader().parse(a.buffer);g.computeVertexNormals();cache[f]=g;}return cache[f];}
// 만들기 함수: 모두 +Y가 부품 바깥쪽, 원점은 닿는 면
G3.stl=(f,c,o)=>async()=>new THREE.Mesh(await geo(f),mat(c,o));
const cyl=(r1,r2,h,y,c,n=28,o)=>{const m=new THREE.Mesh(new THREE.CylinderGeometry(r1,r2,h,n),mat(c,o));m.position.y=y;return m;};
G3.insert=(d=4.5,len=4,mark)=>()=>{const g=new THREE.Group(),r=d/2;
 const p=[[1.35,0],[r-.35,0],[r-.35,.6],[r,.7],[r,len*.5-.15],[r-.3,len*.5],[r,len*.5+.15],[r,len],[1.35,len],[1.35,0]].map(a=>new THREE.Vector2(...a));
 g.add(new THREE.Mesh(new THREE.LatheGeometry(p,36),mat(COL.brass)));
 for(let i=0;i<18;i++)for(const h of[0,1]){const b=new THREE.Mesh(new THREE.BoxGeometry(.22,len*.36,.3),mat(0xe0a63a));const a=i/18*Math.PI*2;b.position.set(Math.cos(a)*r,len*(h?.75:.32),Math.sin(a)*r);b.rotation.set(0,-a,0);b.rotateX(h?.5:-.5);g.add(b);}
 if(mark){const b=new THREE.Mesh(new THREE.BoxGeometry(r-1.3,.25,.5),mat(0xe8452c));b.position.set((r+1.3)/2,len+.1,0);g.add(b);}
 return g;};
G3.screw=(len,mark)=>()=>{const g=new THREE.Group();
 g.add(cyl(2.75,2.75,3,1.5,COL.steel),cyl(1.45,1.45,len,-len/2,0x8b95a1),cyl(1.4,1.4,.12,3.02,0x15181d,6));
 for(let y=.4;y<len-.2;y+=.5){const t=new THREE.Mesh(new THREE.TorusGeometry(1.45,.1,6,20),mat(0x6c7682));t.rotation.x=Math.PI/2;t.position.y=-y;g.add(t);}
 if(mark){const b=new THREE.Mesh(new THREE.BoxGeometry(2.6,.25,.5),mat(0xffffff));b.position.set(1.4,3.15,0);g.add(b);}
 return g;};
G3.iron=()=>()=>{const g=new THREE.Group();g.add(cyl(1.9,.35,9,3,0xc77b3a),cyl(2.2,2.2,12,13.5,0xb9c0c8),cyl(4.6,3.6,34,36.5,0x23272e));const l=new THREE.Mesh(new THREE.SphereGeometry(1.3,14,10),new THREE.MeshBasicMaterial({color:0x2ee06a}));l.position.set(4.3,42,0);g.add(l);return g;};
G3.bar=(w=26)=>()=>{const m=new THREE.Mesh(new THREE.BoxGeometry(w,2,9),mat(0x9aa3ad));m.position.y=1;const g=new THREE.Group();g.add(m);return g;};
G3.pliers=()=>()=>{const g=new THREE.Group();for(const s of[-1,1]){const j=new THREE.Mesh(new THREE.BoxGeometry(2.4,16,4),mat(0xc22f14));j.position.set(s*4.1,9,0);g.add(j);}return g;};
G3.box=(x,y,z,c,o)=>()=>new THREE.Mesh(new THREE.BoxGeometry(x,y,z),mat(c,o));
G3.group=(...fs)=>async()=>{const g=new THREE.Group();for(const[f,p]of fs){const m=await f();if(p)m.position.add(V(...p));g.add(m);}return g;};
G3.cyl=(r,h,c,o)=>()=>{const g=new THREE.Group();g.add(cyl(r,r,h,h/2,c,32,o));return g;};
G3.washer=(ro,ri,h,c)=>()=>{const p=[[ri,0],[ro,0],[ro,h],[ri,h],[ri,0]].map(a=>new THREE.Vector2(...a));return new THREE.Mesh(new THREE.LatheGeometry(p,24,Math.PI/2,Math.PI),mat(c));}; // 뒤쪽 반만
// 반으로 자른 구멍 블록: 구멍 반지름 r, 깊이 5.8, 아래 2 mm 구멍
G3.half=(r,c=0xf0846a)=>()=>{const g=new THREE.Group();const lay=(rr,h,y)=>{const s=new THREE.Shape();s.moveTo(-8,0);s.lineTo(-rr,0);s.absarc(0,0,rr,Math.PI,0,true);s.lineTo(8,0);s.lineTo(8,7);s.lineTo(-8,7);s.closePath();
  const e=new THREE.Mesh(new THREE.ExtrudeGeometry(s,{depth:h,bevelEnabled:false,curveSegments:24}),mat(c));e.rotation.x=Math.PI/2;e.scale.y=-1;e.position.y=y;g.add(e);};
 lay(r,5.8,0);lay(1,5,-5.8);return g;};
G3.strands=(r,n=8)=>()=>{const g=new THREE.Group();for(let i=0;i<n;i++){const a=Math.PI+Math.PI*(i+.5)/n;const m=cyl(.2,.2,5,2.5,0x3fbf6b,8);m.position.x=Math.cos(a)*r;m.position.z=Math.sin(a)*r;g.add(m);}return g;};
G3.label=(txt,sz=1)=>()=>{const c=document.createElement('canvas'),x=c.getContext('2d');x.font='bold 40px sans-serif';const w=Math.ceil(x.measureText(txt).width)+36;c.width=w;c.height=64;const y=c.getContext('2d');y.fillStyle='rgba(11,20,51,.88)';y.beginPath();y.moveTo(20,0);y.arcTo(w,0,w,64,20);y.arcTo(w,64,0,64,20);y.arcTo(0,64,0,0,20);y.arcTo(0,0,w,0,20);y.fill();y.fillStyle='#fff';y.font='bold 40px sans-serif';y.textAlign='center';y.textBaseline='middle';y.fillText(txt,w/2,34);
 const s=new THREE.Sprite(new THREE.SpriteMaterial({map:new THREE.CanvasTexture(c),depthTest:false,transparent:true}));s.scale.set(w/64*5*sz,5*sz,1);s.renderOrder=9;return s;};
const ease=t=>t<.5?2*t*t:1-Math.pow(-2*t+2,2)/2;
function pose(it,t){const k=it.kf;if(k){let a=k[0],b=k[0];for(let i=0;i<k.length;i++){if(t>=k[i][0]){a=k[i];b=k[i+1]||k[i];}}
  const u=b===a?0:ease(Math.min(1,Math.max(0,(t-a[0])/(b[0]-a[0]))));const f=i=>(a[i]||0)+((b[i]||0)-(a[i]||0))*u;
  it.o.position.copy(it.p).addScaledVector(it.ax,f(1)).add(V(f(2),f(3),f(4)));}
 if(it.spin){const[s,e,n]=it.spin;const u=Math.min(1,Math.max(0,(t-s)/(e-s)));it.o.quaternion.copy(it.q).multiply(new THREE.Quaternion().setFromAxisAngle(V(0,1,0),-u*n*Math.PI*2));}
 if(it.show)it.o.visible=t>=it.show[0]&&t<it.show[1];}
function home(){const v=G3.STEPS[cur].view;const wide=C.aspect>1.05?1:1.05/C.aspect;C.up.set(...(v.up||[0,0,1]));C.position.copy(V(...v.at)).addScaledVector(V(...v.dir).normalize(),v.dist*wide);
 S.remove(ctl.lamp);ctl.dispose();mkctl();ctl.target.set(...v.at);ctl.update();}
function mkctl(){ctl=new THREE.OrbitControls(C,R.domElement);ctl.enableDamping=true;ctl.lamp=new THREE.DirectionalLight(0xffffff,.55);S.add(ctl.lamp);}
function resize(){const w=el.clientWidth,h=el.clientHeight;R.setSize(w,h);C.aspect=w/h;C.updateProjectionMatrix();}
async function draw(){const my=++tok,st=G3.STEPS[cur],made=[];
 for(const d of st.items()){const o=await d.make();if(my!==tok)return;const a=d.axis?V(...d.axis).normalize():V(0,1,0);const q=new THREE.Quaternion();if(d.axis)q.setFromUnitVectors(V(0,1,0),a);
  const it={o,p:V(...(d.pos||[0,0,0])),ax:a,q,kf:d.kf,spin:d.spin,show:d.show};o.quaternion.copy(q);o.position.copy(it.p);made.push(it);}
 S.remove(group);group=new THREE.Group();made.forEach(i=>group.add(i.o));S.add(group);items=made;home();t0=performance.now();el.dataset.ready=cur;}
function init(){R=new THREE.WebGLRenderer({antialias:true});R.setPixelRatio(Math.min(devicePixelRatio,2));el.prepend(R.domElement);
 S=new THREE.Scene();S.background=new THREE.Color(0xe9e8e3);C=new THREE.PerspectiveCamera(36,1,.5,3000);S.add(new THREE.HemisphereLight(0xffffff,0x8a8a8a,.8));group=new THREE.Group();S.add(group);mkctl();resize();addEventListener('resize',()=>{resize();});
 (function loop(n){requestAnimationFrame(loop);const t=(G3.freeze!==undefined)?G3.freeze:(n-t0)/1000;items.forEach(i=>pose(i,t));ctl.update();ctl.lamp.position.copy(C.position);R.render(S,C);})(0);}
G3.start=(KEY)=>{let ok=true;try{init();}catch(e){ok=false;const d=document.createElement('div');d.className='nogl';d.textContent='3D를 불러오지 못했어요. 새로고침해 보세요. 설명은 아래에서 볼 수 있어요.';el.appendChild(d);}
 let done={};try{done=JSON.parse(localStorage.getItem(KEY)||'{}');}catch(e){}
 const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(done));}catch(e){}};
 const ST=G3.STEPS,stepsEl=document.getElementById('steps'),card=document.getElementById('card'),prev=document.getElementById('prev'),next=document.getElementById('next');
 ST.forEach((s,i)=>{const b=document.createElement('button');b.textContent=i+' '+s.short;b.onclick=()=>go(i);stepsEl.appendChild(b);});
 function go(i){cur=Math.max(0,Math.min(ST.length-1,i));const s=ST[cur];card.innerHTML='<h2>'+cur+'. '+s.t+'</h2><p class="sub">'+s.sub+'</p>'+s.html;
  [...stepsEl.children].forEach((b,j)=>{b.classList.toggle('on',j===cur);b.classList.toggle('done',!!done[j]);});
  card.querySelectorAll('.chk input').forEach((c,j)=>{const k=cur+'-'+j;c.checked=!!done[k];c.onchange=()=>{done[k]=c.checked;save();};});
  prev.disabled=cur===0;next.disabled=cur===ST.length-1;history.replaceState(null,'','#step'+cur);
  if(ok)draw().catch(e=>{console.error(e);});}
 prev.onclick=()=>go(cur-1);next.onclick=()=>{done[cur]=true;save();go(cur+1);};
 document.getElementById('replay').onclick=()=>{t0=performance.now();};document.getElementById('reset').onclick=()=>{if(ok)home();};
 const h=()=>parseInt((location.hash.match(/step(\d+)/)||[])[1]||0);addEventListener('hashchange',()=>{if(h()!==cur)go(h());});go(h());};
})();
