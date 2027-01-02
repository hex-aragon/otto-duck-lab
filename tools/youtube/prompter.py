#!/usr/bin/env python3
"""원테이크 녹음용 따라 읽기 화면을 대본(episodes.py)에서 만든다 → 작업폴더/가이드/따라읽기.html"""
import json
from build import WORK
from episodes import EPISODES
# 숫자 읽는 법 (화면에 작게 보이고, 읽는 시간 계산에도 쓴다)
READ = [("0.4초", "영 점 사 초"), ("4.77볼트", "사 점 칠칠 볼트"), ("4.15볼트", "사 점 일오 볼트"), ("3.44볼트", "삼 점 사사 볼트"), ("0.13볼트뿐", "영 점 일삼 볼트뿐"), ("0.3밀리초", "영 점 삼 밀리초"), ("58밀리초", "오십팔 밀리초"), ("2.5g", "이 점 오 지"), ("0.06초", "영 점 영육 초"), ("1.4도", "일 점 사 도"), ("416번", "사백십육 번"), ("60퍼센트", "육십 퍼센트"), ("80퍼센트", "팔십 퍼센트")]

def line(s):
    hint = [f"{a} → {b}" for a, b in READ if a in s["say"]]; spoken = s["say"]
    for a, b in READ: spoken = spoken.replace(a, b)
    return dict(id=s["id"], t=s["say"], h=" · ".join(hint), k=spoken)

if __name__ == "__main__": data = {ep: dict(name=n, lines=[line(s) for s in EPISODES[ep]["scenes"] if s["say"]]) for ep, n in (("otto", "오또봇"), ("airband", "에어밴드"))}
PAGE = r"""<!DOCTYPE html><html lang=ko><head><meta charset=utf-8><title>따라 읽기 녹음</title>
<meta name="claude:search" content="유튜브 내레이션을 한 번에 녹음할 때 쓰는 한국어 프롬프터. 대본이 한 줄씩 크게 나오고, 읽을 곳이 색으로 차오르며, 줄 사이에 쉬는 시간이 있다. 오또봇 편과 에어밴드 편을 고르고 속도와 글자 크기를 바꿀 수 있다.">
<meta name=viewport content="width=device-width,initial-scale=1">
<link rel=stylesheet href="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/static/pretendard.min.css">
<style>
*{box-sizing:border-box;min-width:0}[hidden]{display:none!important}
body{margin:0;background:#141517;color:#f6f3ee;color-scheme:dark;font:600 17px/1.5 Pretendard,"Malgun Gothic",sans-serif;word-break:keep-all;overflow-x:clip}
#app{min-height:100dvh;display:flex;flex-direction:column}
.bar,.ctl{display:flex;flex-wrap:wrap;gap:8px;padding:12px 18px;align-items:center}.bar{background:#ff7a2f;color:#141517}.bar b{font-size:20px;margin-right:auto}
button{min-height:48px;padding:0 18px;border:0;background:#2b2d31;color:#f6f3ee;font:700 17px Pretendard,sans-serif;cursor:pointer}button:focus-visible{outline:3px solid #fff;outline-offset:2px}
.bar button{background:#141517}.on{background:#ff7a2f!important;color:#141517!important}.bar .on{background:#fff!important}
main{flex:1;display:flex;flex-direction:column;justify-content:center;gap:22px;padding:20px clamp(18px,5vw,80px);max-width:1300px;width:100%;margin:0 auto}
h1{font-size:clamp(34px,6vw,54px);line-height:1.15;letter-spacing:-.02em;margin:0;font-weight:900}ol{margin:0;padding-left:1.3em;font-size:20px;max-width:34em}li{margin:10px 0}
#now{font-weight:800;line-height:1.42;letter-spacing:-.01em;margin:0}#now i{font-style:normal;color:#8f8b84}#now i.r{color:#fff}#now.wait i{color:#8f8b84}
#cue{font-size:24px;font-weight:800;color:#ff9a5f;min-height:36px}#hint{color:#ffc9a6;font-size:20px;min-height:30px}#next{color:#a39e96;font-size:20px;border-top:1px solid #33363b;padding-top:16px}
#p{height:8px;background:#2b2d31}#p div{height:100%;width:0;background:#ff7a2f}.ctl{justify-content:center;padding-bottom:18px}.big{min-height:60px;font-size:20px;padding:0 30px;background:#ff7a2f;color:#141517}small{color:#a39e96;font-size:15px}
</style></head><body><div id=app>
<div class=bar><b id=ttl></b><span id=eps></span></div><div id=p><div></div></div>
<main id=home><h1>녹음을 켜고, 차오르는 글자를 따라 읽으세요</h1><ol><li>폰 녹음 앱에서 녹음을 먼저 시작해요.</li><li>아래 시작을 누르면 3초 뒤 첫 줄이 나와요.</li><li>줄이 끝나면 잠깐 쉬어요. 그때는 조용히 있으면 됩니다.</li><li>틀리면 멈추지 말고 ‘이 줄 다시’를 누른 뒤, 그 줄만 처음부터 다시 읽으세요.</li></ol><p style="margin:0">색이 차오르는 속도와 조금 달라도 괜찮아요. 시간은 나중에 자동으로 맞춥니다.</p></main>
<main id=play hidden><div id=cue aria-live=off></div><p id=now></p><div id=hint></div><div id=next></div></main>
<div class=ctl id=set></div><div class=ctl id=run hidden><button id=prev>이전 줄</button><button id=pause>멈춤</button><button id=redo class=big>이 줄 다시</button><button id=skip>다음 줄</button><button id=quit>처음으로</button></div>
</div><script>{
const D=__DATA__,$=i=>document.getElementById(i),GAP=2;let S={ep:'otto',sp:1,fs:1};
try{S={...S,...JSON.parse(localStorage.getItem('prompter-v1')||'{}')}}catch{}
const speeds=[['느리게',4.1],['보통',4.8],['빠르게',5.6]],sizes=[['작게',.8],['보통',1],['크게',1.25]];
let i=0,t=0,mode='home',last=0,parts=[],durs=[],paused=false,lock=null,auto=false;
const cost=c=>/\s/.test(c)?0:c===','?1.2:/[.?!]/.test(c)?2:1, secs=s=>[...s].reduce((a,c)=>a+cost(c),0)/speeds[S.sp][1];
const L=()=>D[S.ep].lines, mmss=x=>Math.floor(x/60)+'분 '+Math.round(x%60)+'초';
const left=()=>L().slice(i).reduce((a,l)=>a+secs(l.k)+GAP,0);
function save(){try{localStorage.setItem('prompter-v1',JSON.stringify(S))}catch{}}
function group(el,label,list,cur,fn){const s=document.createElement('small');s.textContent=label;el.append(s);list.forEach((x,n)=>{const b=document.createElement('button');b.textContent=x[0];b.className=n===cur?'on':'';b.onclick=()=>{fn(n);save();home()};el.append(b)})}
function home(){mode='home';$('home').hidden=false;$('play').hidden=true;$('run').hidden=true;$('set').hidden=false;i=0;
 $('ttl').textContent=D[S.ep].name+' · '+L().length+'줄 · 약 '+mmss(left());$('eps').replaceChildren();Object.keys(D).forEach(k=>{const b=document.createElement('button');b.textContent=D[k].name;b.className=k===S.ep?'on':'';b.style.marginLeft='6px';b.onclick=()=>{S.ep=k;save();home()};$('eps').append(b)});
 const st=$('set');st.replaceChildren();const g=document.createElement('button');g.id='go';g.className='big';g.textContent='시작';g.onclick=start;st.append(g);group(st,'속도',speeds,S.sp,n=>S.sp=n);group(st,'글자',sizes,S.fs,n=>S.fs=n);$('p').firstChild.style.width=0}
function start(){$('home').hidden=true;$('play').hidden=false;$('run').hidden=false;$('set').hidden=true;$('eps').replaceChildren();i=0;ready(3);try{navigator.wakeLock?.request('screen').then(x=>lock=x,()=>{})}catch{}}
function ready(s){auto=false;if(i>=L().length)return done();paused=false;$('pause').textContent='멈춤';mode='ready';t=s;const l=L()[i],n=$('now');n.replaceChildren();n.className='wait';
 const r=innerWidth<700?.072*innerWidth+6:Math.min(.046*innerWidth,58);n.style.fontSize=Math.max(22,r*sizes[S.fs][1])+'px';
 parts=[...l.t].map(c=>{const e=document.createElement('i');e.textContent=c;n.append(e);return e});let a=0;const tot=[...l.t].reduce((x,c)=>x+cost(c),0);durs=[...l.t].map(c=>{const b=a;a+=cost(c);return b/tot});
 $('hint').textContent=l.h?'읽기: '+l.h:'';$('next').textContent=L()[i+1]?'다음: '+L()[i+1].t:'마지막 줄이에요';$('ttl').textContent=(i+1)+' / '+L().length+' · '+mmss(left())+' 남음';$('p').firstChild.style.width=i/L().length*100+'%'}
function done(){mode='done';lock?.release?.();$('now').className='';$('now').textContent='끝! 녹음을 멈추세요.';$('cue').textContent='';$('hint').textContent='녹음 파일 하나를 그대로 Claude 대화창에 올리면 됩니다.';$('next').textContent='';$('ttl').textContent='녹음 끝';$('p').firstChild.style.width='100%'}
function tick(now){const dt=Math.min(.1,(now-last)/1000);last=now;if(!paused){
 if(mode==='ready'){t-=dt;$('cue').textContent=i||t>0?'쉬기 · '+Math.max(1,Math.ceil(t)):'';if(!i)$('cue').textContent='준비 · '+Math.max(1,Math.ceil(t));if(t<=0){mode='read';t=0;$('now').className='';$('cue').textContent='읽으세요'}}
 else if(mode==='read'){t+=dt;const f=t/secs(L()[i].k);parts.forEach((e,n)=>e.className=durs[n]<=f?'r':'');if(f>=1){i++;ready(GAP);auto=true}}}
 requestAnimationFrame(tick)}
const go=n=>{if(mode!=='home'){i=Math.max(0,Math.min(L().length-1,n));ready(GAP)}},stop=()=>{if(mode==='ready'||mode==='read'){paused=!paused;$('pause').textContent=paused?'계속':'멈춤';if(paused)$('cue').textContent='멈춤'; else if(mode==='read')$('cue').textContent='읽으세요'}};
const redo=()=>go(mode==='done'||auto?i-1:i);
$('prev').onclick=()=>go(i-1);$('skip').onclick=()=>go(i+1);$('redo').onclick=redo;$('pause').onclick=stop;$('quit').onclick=()=>{lock?.release?.();home()};
addEventListener('keydown',e=>{if(e.target.closest?.('button')&&/ |Enter/.test(e.key)||mode==='home')return;const k={' ':stop,ArrowLeft:()=>go(i-1),ArrowRight:()=>go(i+1),r:redo,R:redo,'ㄱ':redo}[e.key];if(k){e.preventDefault();k()}});
home();requestAnimationFrame(tick)}</script></body></html>"""
if __name__ == "__main__": out = WORK / "가이드/따라읽기.html"; out.write_text(PAGE.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))); print(out)
