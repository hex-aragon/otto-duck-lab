// 3핀 플러그 · 자리 · 선 (wiring-3d.html, hip-join-3d.html). leg-parts.js 다음에 불러온다
// 서보 좌표: b = 몸통 방향, a = 톱니 축 방향, c = b×a. 꽂는 자리는 뒷면(-a), b -11.5, c ±5
// 뒤에서 몸통을 위로 보면 왼쪽(+c)부터 검정, 빨강, 흰색
const WC=[0x1b1d22,0xc22f14,0xf4f4f0],PB=-11.5,PIT=2.5,GOLD=0xd9a520;
const bx=(sb,sa,sc,b,a,c,col,o)=>{const m=new THREE.Mesh(new THREE.BoxGeometry(sb,sa,sc),G3.mat(col,o));m.position.set(b,a,c);return m;};
const inServo=(n,fill)=>()=>{const o=new THREE.Group(),g=new THREE.Group();fill(g);g.matrixAutoUpdate=false;g.matrix.copy(mtx(SV[n].b,SV[n].a,SV[n].p));o.add(g);return o;};
const sock=(n,s)=>({make:inServo(n,g=>{const c=s*5;g.add(bx(4.4,.6,9.4,PB,-21.4,c,0x6b5a4a));for(const e of[-1,1]){g.add(bx(.4,6,9.4,PB+e*2.3,-24.4,c,0x6b5a4a));g.add(bx(4.4,6,.4,PB,-24.4,c+e*4.75,0x6b5a4a));}
 for(let i=0;i<3;i++)g.add(bx(.7,5,.7,PB,-24,c+(1-i)*PIT,GOLD));})});
const socks=n=>[sock(n,1),sock(n,-1)];
const plugG=(n,s,o=1,stub=12,head=1)=>inServo(n,g=>{const c=s*5;if(head)g.add(bx(3.6,5.6,8.4,PB,-24.9,c,0xfafafa,o),bx(4.4,2.6,9.2,PB,-29,c,0xefefe9,o));
 for(let i=0;i<3;i++){const z=c+(1-i)*PIT;if(head)g.add(bx(1.3,.5,1.3,PB,-22,z,0x15181d));if(stub){const w=new THREE.Mesh(new THREE.CylinderGeometry(.75,.75,stub,12),G3.mat(WC[i]));w.position.set(PB,-30-stub/2,z);g.add(w);}}});
// 꽂는 움직임: 뒷면 바깥(-a)에서 들어온다
// end = 짧은 선 토막을 긴 선으로 바꾸는 시각 (없으면 계속 보인다)
const plugIn=(n,s,t,o=1,end,far=24)=>{const kf=t===undefined?[[0,0]]:mv([[0,1],[t,1],[t+1.4,0]],SV[n].a.map(v=>-v*far));return[{make:plugG(n,s,o,0),kf},...(end===0?[]:[{make:plugG(n,s,o,14,0),kf,show:[0,end||999]}])];};
const P=(n,s,a=-30.3,k=0)=>G3.V(...at(n,PB,a,s*5+k));
const cable=(A,sa,B,sb,mid,show)=>({show,make:()=>{const g=new THREE.Group();WC.forEach((col,i)=>{const k=(1-i),dir=n=>G3.V(...at(n,0,0,1)).sub(G3.V(...at(n,0,0,0))),dA=dir(A),dB=B?dir(B):dA,N=mid.length+1;
 const v=[P(A,sa,-30.3,k*PIT),P(A,sa,-32,k*PIT),...mid.map((p,j)=>G3.V(...p).add(dA.clone().lerp(dB,(j+1)/N).normalize().multiplyScalar(k*1.45))),...(B?[P(B,sb,-32,k*PIT),P(B,sb,-30.3,k*PIT)]:[])];
 g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(v,false,'centripetal'),110,.72,10),G3.mat(col)));});return g;}});
const W4=[[-40,64,-140],[-52,58,-126],[-60,54,-106],[-57,55,-84],[-46,60,-68]];
const W3=[[-24,62,-62],[-13,58,-50],[-11,58,-34],[-15,62,-22],[-20,66,-14]];
const W2=[[-24,67,-13],[-32,59,-23],[-46,53,-20],[-54,49,-4],[-53,45,12],[-46,41,17]];
const W1=[[-47,29,18],[-60,29,30],[-67,30,54],[-61,31,78],[-46,31,92]];
const WB=[[-32,40,96],[-26,42,106],[-8,44,114]];
const c4=s=>cable(24,-1,23,1,W4,s),c3w=s=>cable(23,-1,22,-1,W3,s),c2=s=>cable(22,1,21,1,W2,s),c1=s=>cable(21,-1,20,1,W1,s),cb=s=>cable(20,-1,0,0,WB,s);
const allPl=[[24,-1],[23,1],[23,-1],[22,-1],[22,1],[21,1],[21,-1],[20,1],[20,-1]].flatMap(([n,s])=>plugIn(n,s,undefined,1,0));
const bod=(...n)=>n.flatMap(k=>[body(k),drive(k),idler(k),...socks(k)]);
const lab=(t,p,sz=2,show)=>({make:label(t,sz),pos:p,show});
const pl=o=>[L('shin',o),Rr('shin',o),spc('shin',o),L('thigh',o),Rr('thigh',o),spc('thigh',o)];
