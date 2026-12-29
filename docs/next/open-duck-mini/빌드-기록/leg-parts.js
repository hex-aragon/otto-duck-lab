// 왼다리 3D 설명서 공용 부품과 좌표 (leg-3d.html, shin-3d.html). guide3d.js 다음에 불러온다
const {COL,stl,screw,label}=G3;
// 좌표: 공식 로봇 모델(URDF) 몸통 기준, mm. x = 로봇 앞, y = 바깥(왼쪽), z = 위
const X=[1,0,0],mX=[-1,0,0],Y=[0,1,0],mZ=[0,0,-1];
const BR=0xf2b705,TOP=0x5aa9e6,BOT=0xf0846a;
const br=(o,kf)=>({make:stl('left_roll_to_pitch',BR,o),pos:[-19,0,64.93],kf});
const tp=(o,kf)=>({make:stl('roll_motor_top',TOP,o),pos:[-19,0,64.99],kf});
const bot=(o,kf)=>({make:stl('roll_motor_bottom',BOT,o),pos:[-19,0,64.99],kf});
// 서보 자세: 몸통 방향(b), 축 방향(a), 원점(p)
const SV={20:{b:[-1,0,0],a:[0,0,-1],p:[-44.5,35,55.39]},21:{b:[0,0,1],a:[1,0,0],p:[-9.4,35,25.43]},22:{b:[1,0,0],a:[0,1,0],p:[-9.56,99.7,-.07]},23:{b:[0,0,1],a:[0,1,0],p:[-35.06,99.6,-53.22]},24:{b:[0,0,1],a:[0,1,0],p:[-35.06,99.5,-131.87]}};
const mtx=(b,a,p)=>{const B=G3.V(...b),A=G3.V(...a);return new THREE.Matrix4().makeBasis(B,A,new THREE.Vector3().crossVectors(B,A)).setPosition(...p);};
const REF=mtx([0,0,1],[0,1,0],[-16.06,99.6,-196.8]).invert();
const srv=(n,c=0x3a4049)=>async()=>{const m=await stl('servo_body',c)();m.matrixAutoUpdate=false;m.matrix.copy(mtx(SV[n].b,SV[n].a,SV[n].p).multiply(REF));const g=new THREE.Group();g.add(m);return g;};
const at=(n,x,y,z=0)=>G3.V(x,y,z).applyMatrix4(mtx(SV[n].b,SV[n].a,SV[n].p)).toArray();
const neg=a=>a.map(v=>-v||0);
const mv=(s,d)=>s.map(([t,k])=>[t,0,d[0]*k,d[1]*k,d[2]*k]); // s=[[초, 남은 비율]], d=출발 위치
const body=(n,kf)=>({make:srv(n),kf});
const drive=(n,kf)=>({make:stl('horn_drive',COL.horn),pos:at(n,-25.5,9.45),axis:SV[n].a,kf});
const idler=(n,kf)=>({make:stl('horn_idler',COL.horn),pos:at(n,-25.5,-27.45),axis:neg(SV[n].a),kf});
const ctr=(n,kf,spin)=>({make:screw(6),pos:at(n,-25.5,9.45),axis:SV[n].a,kf,spin});
const m2=()=>{const g=new THREE.Group();const c=(r,h,y,col)=>{const m=new THREE.Mesh(new THREE.CylinderGeometry(r,r,h,20),G3.mat(col));m.position.y=y;g.add(m);};c(1.9,1.5,.75,0x9a3df0);c(.95,6,-3,0x7a2bc4);return g;};
const tiny=(pos,axis,t,far=26)=>({make:()=>m2(),pos,axis,kf:t===undefined?[[0,0]]:[[0,far],[t,far],[t+1,0]],spin:t===undefined?null:[t,t+1,4]});
const m3=(pos,axis,t,far=30)=>({make:screw(6),pos,axis,kf:t===undefined?[[0,0]]:[[0,far],[t,far],[t+1,0]],spin:t===undefined?null:[t,t+1,4]});
const S22F=[[-6.1,108.1,10.2],[-6.1,108.1,-10.3],[-26.8,108.1,10.2]],S22B=[[-2.3,71,10.2],[-2.3,71,-10.3]];
const T21F=[[0,24.8,28.9],[0,45.3,28.9]],T21B=[[-38,24.8,32.7],[-38,45.3,32.7]],B21=[-36.5,24.7,8.2],BNO=[-36.5,45.3,8.2];
const H20=[[-26,35,43.2],[-12,35,43.2],[-19,28,43.2],[-19,42,43.2]];
const no0=0;
const no=()=>{const g=new THREE.Group();for(const a of[.785,-.785]){const m=new THREE.Mesh(new THREE.BoxGeometry(9,.8,1.6),new THREE.MeshBasicMaterial({color:0xe8452c}));m.rotation.y=a;m.position.y=.6;g.add(m);}return g;};
const chk=(...a)=>`<div class="box chk"><h3>체크</h3>${a.map(t=>`<label><input type="checkbox"> ${t}</label>`).join('')}</div>`;
const IMG=(u,a)=>`<img src="https://github.com/user-attachments/assets/${u}" alt="${a}">`;

const LS=0x2fae8f,RS=0xe58ab0;
const off={shin:[-19,-.1,64.93],thigh:[-19,0,143.58]};
const L=(w,o,kf)=>({make:stl('knee_to_ankle_left_sheet',LS,o),pos:off[w],kf});
const Rr=(w,o,kf)=>({make:stl('knee_to_ankle_right_sheet',RS,o),pos:off[w],kf});
const spc=(w,o,kf)=>({make:stl('leg_spacer',0xc9cdd3,o),pos:off[w],kf});
const FT=[-19,-.1,64.93];
const foot=()=>[['foot_top',0x55585e],['foot_side',0x55585e],['foot_bottom_pla',0x55585e],['foot_bottom_tpu',0xe6e6e2]].map(([f,c])=>({make:stl(f,c),pos:FT}));
const full=(n,kf,c=1)=>[body(n,kf),drive(n,kf),idler(n,kf),...(c?[ctr(n,kf)]:[])];
// 판 나사 자리: d = 무릎·골반 축 높이
const plus4=d=>[[-42.06,d],[-28.06,d],[-35.06,d+7],[-35.06,d-7]];
const hL=(d,t,far)=>plus4(d).map(([x,z],i)=>m3([x,112.05,z],Y,t===undefined?t:t+i*.4,far));
const hR=(d,t,far)=>plus4(d).map(([x,z],i)=>m3([x,69.2,z],[0,-1,0],t===undefined?t:t+i*.4,far));
const low=()=>{const g=new THREE.Group();const c=(r1,r2,h,y,col)=>{const m=new THREE.Mesh(new THREE.CylinderGeometry(r1,r2,h,24),G3.mat(col));m.position.y=y;g.add(m);};c(2,2.75,1.65,.82,0xe8452c);c(1.45,1.45,6,-3,0x8b95a1);return g;};
const hLow=(t,far=34)=>plus4(-.07).map(([x,z],i)=>({make:()=>low(),pos:[x,69.2,z],axis:[0,-1,0],kf:t===undefined?[[0,0]]:[[0,far],[t+i*.4,far],[t+1+i*.4,0]]}));
const sL=(d,t,far)=>[-45.3,-24.8].map((x,i)=>tiny([x,108.05,d-49.7],Y,t===undefined?t:t+i*.4,far));
const sR=(d,t,far)=>[-45.3,-24.8].map((x,i)=>tiny([x,72,d-46],[0,-1,0],t===undefined?t:t+i*.4,far));
// 스페이서 나사: 판 구멍 바닥(두께 1.9 mm)을 지나 인서트로
const SPX=[-43.05,-27.05],spW=(d,t,far)=>[...SPX.map((x,i)=>m3([x,110.95,d-20.4],Y,t===undefined?t:t[0]+i*.4,far)),...SPX.map((x,i)=>m3([x,70.1,d-20.4],[0,-1,0],t===undefined?t:t[1]+i*.4,far))];
const slide=mv([[0,1],[4.2,1],[5.4,0]],[75,0,0]);
