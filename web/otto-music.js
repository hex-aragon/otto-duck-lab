// 오또 음악 보관함 — OTTO LIVE(otto-pet.html) · OTTO CREW(otto-crew.html)가 같이 씀
// · 곡 목록(CATALOG): 이름 · 가수 · 기본 박자 · 첫 박 · 곡마다 우리 안무 패턴(한 바퀴 · 킥 포함) · 공식 영상
// · MP3는 저장소에 없음(저작권). 내가 넣은 MP3는 이 브라우저 IndexedDB에만 저장 → 한 번 넣으면 두 페이지 모두 바로 재생
// · 로컬 서버(localhost)로 열면 web/music/<key>.mp3 를 자동으로 읽음 (music/ 폴더는 .gitignore)
// · 파일 이름으로 곡을 알아봄: "CORTIS REDRED Official Audio.mp3" → REDRED

// 동작 이름은 펌웨어 ACTIONS와 같음. spin_l/spin_r = 제자리 턴을 길게 (화면에선 360° 돎)
export const CATALOG=[
  {key:'redred',name:'REDRED',by:'CORTIS',bpm:121,off:1300,match:/redred|cortis|코르티스|레드레드/i,
   vids:[{id:'U6BDbXIah-Y',label:'공식 MV'},{id:'kuVNutQeBBA',label:'안무 연습 (배우기 추천)'}],
   feel:'힙합 그루브 · 킥 · 칼군무',
   pat:[['bounce',8,65],['shuffle',8,80],['twist',4,90],['pose_l',2,100],['pose_r',2,100],
        ['kick',4,100],['shuffle',4,100],['twist',4,100],['pose_r',2,100],['pose_l',2,100],['spin_l',8,100],
        ['updown',8,80],['wave',4,75],['moonwalk_left',4,85],['kick',4,100],['twist',4,100],['pose_l',2,100],['pose_r',2,100]]},
  {key:'neon',name:'NEON',by:'A2O LITE',bpm:86.7,off:2130,match:/neon|a2o|네온/i,
   vids:[{id:'D968qfUZMUE',label:'공식 영상'},{id:'xaiNQDAx7Ag',label:'인더스튜디오 퍼포먼스 (배우기 추천)'}],
   feel:'몽환 · 반짝 · 포인트 포즈 (느린 박자라 오또 발놀림은 두 배 빠르기)',danceX:2,
   pat:[['tiptoe',4,65],['wave',4,80],['bounce',4,90],['pose_l',1,100],['pose_r',1,100],
        ['spin_l',4,100],['kick',2,100],['bounce',4,100],['twist',2,95],['pose_r',1,100],['pose_l',1,100],
        ['swing',4,85],['moonwalk_left',2,85],['moonwalk_right',2,85],['spin_r',4,100],['bounce',2,100],['pose_l',1,100],['pose_r',1,100]]},
  {key:'love',name:'연애의 조건',by:'BESTie',bpm:123,off:1300,match:/love.?options|연애의?.?조건|bestie|베스티/i,
   vids:[{id:'NPqtL1dtrlA',label:'MV (1theK)'},{id:'9pyZ8KY9Sak',label:'릴레이 댄스 (배우기 추천)'}],
   feel:'하이힐 까치발 · 골반 웨이브 · 귀엽고 섹시',
   pat:[['tiptoe',8,70],['twist',8,90],['swing',4,85],['pose_l',2,100],['pose_r',2,100],
        ['wave',8,80],['twist',4,100],['tiptoe',4,90],['spin_l',8,100],['pose_r',2,100],['pose_l',2,100],
        ['twist',8,100],['swing',4,90],['tiptoe',4,85],['pose_l',2,100],['pose_r',2,100]]},
  {key:'bad',name:'BAD',by:'ATEEZ',bpm:124,off:0,match:/\bbad\b|에이티즈|ateez|배드/i,
   vids:[{id:'-q_S27LbNKU',label:'공식 MV'}],
   feel:'파워풀 칼군무 · 가슴 튕기기(산 체스트팝) 느낌은 통통 + 포즈로',
   pat:[['bounce',4,95],['twist',4,100],['pose_l',1,100],['pose_r',1,100],['bounce',2,100],['shuffle',8,95],
        ['updown',4,90],['spin_l',8,100],['bounce',4,100],['pose_r',1,100],['pose_l',1,100],['twist',2,100],
        ['swing',4,90],['shuffle',4,100],['kick',4,85],['bounce',4,100],['pose_l',2,100],['pose_r',2,100]]},
  {key:'apt',name:'APT.',by:'ROSÉ & Bruno Mars',bpm:149,off:0,match:/\bapt\b|아파트|rose|bruno/i,vids:[{id:'ekr2nIex040',label:'공식 MV'}],
   pat:[['updown',8],['bounce',8],['spin_l',4],['kick',4],['shuffle',8],['pose_l',2],['pose_r',2],['updown',4],['spin_r',4],['kick',4],['pose_r',2],['pose_l',2]]},
  {key:'supershy',name:'Super Shy',by:'NewJeans',bpm:150,off:0,match:/super.?shy|슈퍼.?샤이/i,vids:[{id:'ArmDp-zijuc',label:'공식 MV'}],
   pat:[['tiptoe',8],['bounce',8],['spin_l',4],['kick',4],['tiptoe',4],['swing',8],['pose_l',2],['pose_r',2],['spin_r',4],['kick',4],['bounce',4]]},
  {key:'hypeboy',name:'Hype Boy',by:'NewJeans',bpm:100,off:0,match:/hype.?boy|하입.?보이/i,vids:[{id:'11cta61wi0g',label:'공식 MV (퍼포먼스)'}],
   pat:[['bounce',8],['tiptoe',4],['kick',4],['swing',8],['pose_l',2],['pose_r',2],['spin_l',4],['bounce',4],['tiptoe',4],['kick',4],['pose_r',2],['pose_l',2]]},
  {key:'lovedive',name:'LOVE DIVE',by:'IVE',bpm:118,off:0,match:/love.?dive|러브.?다이브/i,vids:[{id:'Y8JFxS1HlDo',label:'공식 MV'}],
   pat:[['wave',8],['pose_l',2],['pose_r',2],['tiptoe',8],['spin_l',4],['swing',8],['kick',4],['wave',4],['spin_r',4],['pose_r',2],['pose_l',2]]},
  {key:'dynamite',name:'Dynamite',by:'BTS',bpm:114,off:0,match:/dynamite|다이너마이트/i,vids:[{id:'gdZLi9oWNZg',label:'공식 MV'}],
   pat:[['bounce',8],['swing',8],['spin_l',4],['pose_l',2],['pose_r',2],['wave',8],['kick',4],['bounce',4],['moonwalk_left',4],['spin_r',4],['pose_r',2],['pose_l',2]]},
  {key:'butter',name:'Butter',by:'BTS',bpm:110,off:0,match:/butter|버터/i,vids:[{id:'WMweEpGlu_U',label:'공식 MV'}],
   pat:[['swing',8],['moonwalk_left',4],['moonwalk_right',4],['wave',8],['spin_l',4],['pose_l',2],['pose_r',2],['twist',4],['kick',4],['swing',4],['pose_r',2],['pose_l',2]]},
  {key:'ddudu',name:'뚜두뚜두',by:'BLACKPINK',bpm:140,off:0,match:/ddu.?du|뚜두/i,vids:[{id:'IHNzOHi8sJs',label:'공식 MV'}],
   pat:[['twist',8],['pose_l',2],['pose_r',2],['kick',4],['shuffle',8],['spin_l',4],['updown',4],['twist',4],['kick',4],['spin_r',4],['pose_l',2],['pose_r',2]]},
];
export const songByKey=k=>CATALOG.find(s=>s.key===k);
// 파일 이름 → 곡 (밑줄 · 하이픈은 띄어쓰기로)
export const matchSong=name=>CATALOG.find(s=>s.match.test(name.replace(/[_\-.]+/g,' ')))||null;

// ── IndexedDB: audio(곡 → MP3 바이트) · meta(곡 → 이름 · 길이 · 박자 · 첫 박) ──
let dbp=null;
function db(){ if(!dbp) dbp=new Promise((res,rej)=>{ const r=indexedDB.open('otto-music',1);
    r.onupgradeneeded=()=>{ r.result.createObjectStore('audio'); r.result.createObjectStore('meta'); };
    r.onsuccess=()=>res(r.result); r.onerror=()=>rej(r.error); });
  return dbp; }
const req=r=>new Promise((res,rej)=>{ r.onsuccess=()=>res(r.result); r.onerror=()=>rej(r.error); });
async function tx(store,mode,fn){ const d=await db(); const t=d.transaction(store,mode); const out=await fn(t.objectStore(store)); return out; }
export async function saveSong(key,bytes,meta){ const d=await db(); const t=d.transaction(['audio','meta'],'readwrite');
  t.objectStore('audio').put(bytes,key); t.objectStore('meta').put({...meta,saved:Date.now()},key);
  return new Promise((res,rej)=>{ t.oncomplete=res; t.onerror=()=>rej(t.error); t.onabort=()=>rej(t.error||new Error('저장 공간이 부족해요')); }); }
export async function updateMeta(key,patch){ const m=await tx('meta','readonly',s=>req(s.get(key))); if(!m) return; await tx('meta','readwrite',s=>req(s.put({...m,...patch},key))); }
export const loadBytes=key=>tx('audio','readonly',s=>req(s.get(key))).catch(()=>null);
export async function allMeta(){ try{ return await tx('meta','readonly',async s=>{ const keys=await req(s.getAllKeys()), vals=await req(s.getAll()); return Object.fromEntries(keys.map((k,i)=>[k,vals[i]])); }); }catch(e){ return {}; } }
export async function deleteSong(key){ const d=await db(); const t=d.transaction(['audio','meta'],'readwrite'); t.objectStore('audio').delete(key); t.objectStore('meta').delete(key);
  return new Promise(res=>{ t.oncomplete=res; t.onerror=res; }); }
// 로컬 서버일 때만 web/music/<key>.mp3 시도 (배포 사이트엔 파일이 없음)
export async function fetchLocal(key){ if(!/^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname)) return null;
  try{ const r=await fetch(`music/${key}.mp3`); return r.ok?await r.arrayBuffer():null; }catch(e){ return null; } }

// ── 박자 찾기: 낮은 소리 세기(100Hz) → 자기상관으로 BPM → 빗살 맞추기로 첫 박 ──
export async function envOf(buf){
  const sr=buf.sampleRate, off=new OfflineAudioContext(1,buf.length,sr), src=off.createBufferSource(), lp=off.createBiquadFilter();
  src.buffer=buf; lp.type='lowpass'; lp.frequency.value=180; src.connect(lp); lp.connect(off.destination); src.start(); const x=(await off.startRendering()).getChannelData(0);
  const hop=sr/100, env=new Float32Array(Math.floor(x.length/hop)); for(let i=0;i<env.length;i++){ let e=0; const a=Math.round(i*hop), b=Math.round((i+1)*hop); for(let j=a;j<b;j++) e+=x[j]*x[j]; env[i]=Math.sqrt(e/(b-a)); }
  return env; }
// hint: 목록에 아는 BPM이 있으면 그 근처(±3%)만 찾음 (APT 149가 99로 잡히는 것 같은 2/3·1/2 배 실수 막기)
export function beatsOf(env,hint){
  const on=Array.from(env,(v,i)=>Math.max(0,v-(env[i-1]||0))), N=Math.min(on.length,9000);
  let best=0,bl=50; if(hint) bl=6000/hint; else for(let l=Math.round(6000/180);l<=Math.round(6000/70);l++){ let c=0; for(let i=0;i+l<N;i++) c+=on[i]*on[i+l]; if(c>best){ best=c; bl=l; } }
  let bpm=6000/bl; if(!hint){ while(bpm<85) bpm*=2; while(bpm>170) bpm/=2; }
  const comb=per=>{ let bv=-1,bp=0; for(let p=0;p<per;p++){ let c=0; for(let t=p;t<on.length;t+=per) c+=on[Math.round(t)]||0; if(c>bv){ bv=c; bp=p; } } return [bv,bp]; };
  let fine=bpm, fv=-1, fp=0; for(let b=bpm*0.97;b<=bpm*1.03;b+=0.05){ const [v,p]=comb(6000/b); if(v>fv){ fv=v; fine=b; fp=p; } }
  const per=6000/fine; let bj=0,bv=-1; for(let j=0;j<4;j++){ let c=0; for(let t=fp+j*per;t<on.length;t+=4*per) c+=on[Math.round(t)]||0; if(c>bv){ bv=c; bj=j; } }
  return {bpm:Math.round(fine*100)/100,off:Math.round((fp+bj*per)*10)}; }
export async function analyze(buf,hint){ const env=await envOf(buf); return {...beatsOf(env,hint),env}; }
export const fmtTime=s=>`${Math.floor(s/60)}:${String(Math.round(s%60)).padStart(2,'0')}`;
