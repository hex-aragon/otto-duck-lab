#!/usr/bin/env python3
"""촬영 · 녹음 · 업로드 가이드 페이지를 대본(episodes.py)에서 만든다 → 작업폴더/가이드/index.html"""
import html, json, subprocess
from build import WORK, plan, chapters
from episodes import EPISODES
E = html.escape
SHORTS = {
 "otto": [("앞으로 가! 했더니", "“앞으로 가!” → 뒤로 걷는 원본 → “왜 이러는지는 관련 동영상에서”", "장면 12, 13"), ("0.4초 만에 꺼지는 로봇", "걷는 장면 → 4.77 · 4.15 · 3.44V 막대 → “범인은 모터”", "장면 15, 17, 18"), ("춤추다 넘어짐 모음", "NG 3개 연속 → 안전 모드 켠 뒤 성공", "장면 24, 25. 넘어지는 원본이 있을 때만")],
 "airband": [("드럼 없이 드럼 치기", "설명 없이 연주 8초 → 스틱 클로즈업 → 연주", "장면 01, 07"), ("가만히 뒀는데 25도", "각도가 혼자 도는 화면 → 고친 뒤", "장면 02, 11"), ("내가 친 흔적", "빛 그림이 그려지는 영상 그대로", "장면 15")],
 "duck": [("인서트 녹여 넣기", "말 없이 소리와 클로즈업만. 2개 연속", "장면 14"), ("둘 다 20번", "“1번은 20번이 되어라” → 둘 다 “네!”", "장면 09, 10"), ("다리가 처음 움직인 날", "전원 켜기 → 첫 움직임 → 내 반응", "장면 21")],
}
STATE = {"otto": ("녹음만 하면 끝", "이미 올린 쇼츠와 블로그 사진으로 화면을 다 채웠어요. 촬영은 없습니다."), "airband": ("녹음만 하면 끝", "10월에 올린 연주 영상과 스틱 사진을 넣었어요. 촬영은 없습니다."), "duck": ("조립할 때 폰으로 4개", "아직 조립 전이라 쓸 기록이 없는 장면이에요. 사진 3장과 움직이는 영상 1개면 됩니다.")}

out = WORK / "가이드"; out.mkdir(parents=True, exist_ok=True); tabs = body = ""
def copy(label, text, i): return f"<div class=copy><div class=row><h3>{label}</h3><button type=button data-c='{i}'>복사</button></div><pre id='{i}'>{E(text)}</pre></div>"
def check(i, text, note=""): return f"<label class=chk><input type=checkbox id='{i}'><span>{text}{f'<small>{note}</small>' if note else ''}</span></label>"
for ep, e in EPISODES.items():
    P, tot = plan(ep)
    for n in (1, 2): subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", WORK / "완성" / ep / f"썸네일{n}.jpg", "-vf", "scale=960:-1", "-q:v", "4", out / f"{ep}{n}.jpg"], check=True)
    must = [s for s in P if s.get("must")]; nice = [s for s in P if s.get("shoot") and not s.get("must")]
    shots = lambda L: "".join(check(f"s-{ep}-{s['id']}", f"<b>{s['id']}</b> {E(s['shoot'])}", f"파일 이름: {s['id']}.mp4") for s in L)
    st = STATE[ep]
    body += f"""<section id={ep}><div class=band><div class=w><div class=two><div><h2>{E(e['name'])}</h2><p class=big>{st[0]}</p><p>{st[1]}</p><p>지금 초안 길이 {int(tot)//60}분 {int(tot)%60}초 · 장면 {len(P)}개</p></div><img src={ep}{2 if ep == 'otto' else 1}.jpg alt="썸네일"></div></div></div><div class=w>
{f"<div class=two><div><h3>꼭 찍을 것</h3>{shots(must)}</div><div><h3>안 찍어도 되는 것 (있으면 더 좋음)</h3>{shots(nice)}</div></div>" if must or nice else ""}
<h3>녹음 대본</h3><p>한 번에 쭉 읽으면 됩니다. 나중에 한 줄만 바꾸고 싶으면 번호로 따로 녹음하세요(01.m4a).</p>
<ol class=script>{''.join(f"<li><b>{s['id']}</b><p>{'<mark>시험 결과를 보고 새로 쓸 문장</mark> ' if s.get('todo') else ''}{E(s['say'])}</p></li>" for s in P if s['say'])}</ol>
<h3>썸네일</h3><div class=two><figure><img src={ep}1.jpg alt="1안"><figcaption>1안 (기본)</figcaption></figure><figure><img src={ep}2.jpg alt="2안"><figcaption>2안 (테스트용)</figcaption></figure></div>
<div class=two>{copy('제목 후보 (첫 줄 추천)', chr(10).join(e['titles']), f'c-{ep}-t')}{copy('고정 댓글', e['pin'], f'c-{ep}-p')}</div>
{copy('설명란', e['desc'] + chr(10)*2 + '⏱ 챕터' + chr(10) + chapters(P) + chr(10)*2 + e['hash'], f'c-{ep}-d')}<p>챕터 시간은 지금 초안 기준이에요. 목소리를 넣으면 길이가 바뀌니, 올릴 때는 완성 폴더의 업로드정보.txt를 쓰세요.</p>
<h3>같이 올릴 쇼츠 3개</h3><div class=three>{''.join(f"<div><b>{E(a)}</b><p>{E(b)}</p><small>{E(c)}</small></div>" for a, b, c in SHORTS[ep])}</div></div></section>"""

page = f"""<!DOCTYPE html><html lang=ko><head><meta charset=utf-8><title>유튜브 롱폼 3편 제작 가이드</title>
<meta name="claude:search" content="오또봇, 에어밴드, 오리 로봇 다리 유튜브 롱폼 3편의 촬영 체크리스트, 녹음 대본, 썸네일, 제목과 설명란 문구, 업로드와 홍보 순서를 담은 한국어 제작 가이드. 폰으로 보면서 촬영하고 녹음할 때 쓴다.">
<meta name=viewport content="width=device-width,initial-scale=1">
<link rel=stylesheet href="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/static/pretendard.min.css">
<style>:root{{color-scheme:light dark;--bg:light-dark(#fff,#141517);--ink:light-dark(#17181a,#f3f0ea);--soft:light-dark(#f1efeb,#212327);--or:#ff7a2f;--mut:light-dark(#5c5a56,#b5b0a7)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}html{{scroll-padding-top:64px}}body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 Pretendard,"Malgun Gothic",sans-serif;word-break:keep-all;overflow-wrap:anywhere;overflow-x:clip}}
.w{{max-width:1160px;margin:0 auto;padding:0 18px}}h1,h2,h3{{line-height:1.15;letter-spacing:-.02em;margin:0}}h1{{font-size:clamp(34px,6vw,52px);font-weight:900}}h2{{font-size:38px;font-weight:900}}h3{{font-size:23px;margin:38px 0 12px}}p{{margin:8px 0;max-width:42em}}
header,.band{{background:var(--or);color:#17181a}}header .w,.band .w{{padding-block:34px}}.big{{font-size:24px;font-weight:800}}
.two{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:28px;align-items:start}}.three{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}}.three>div{{background:var(--soft);padding:18px}}
img{{width:100%;display:block;aspect-ratio:16/9;object-fit:cover}}figure{{margin:0}}figcaption,small{{color:var(--mut);font-size:14px}}small{{display:block}}
nav{{position:sticky;top:0;background:var(--ink);z-index:2;overflow-x:auto}}nav .w{{display:flex;gap:4px}}nav a{{color:var(--bg);padding:13px 14px;text-decoration:none;font-weight:700;white-space:nowrap}}
.chk{{display:flex;gap:12px;padding:12px 0;border-bottom:1px solid var(--soft);cursor:pointer}}.chk input{{width:24px;height:24px;flex:none;accent-color:var(--or)}}.chk:has(:checked) span{{opacity:.45}}
.script{{list-style:none;padding:0;margin:0}}.script li{{display:grid;grid-template-columns:44px minmax(0,1fr);padding:14px 0;border-bottom:1px solid var(--soft)}}.script b{{color:light-dark(#b84500,#ff9a5f)}}.script p{{margin:0;font-size:21px;line-height:1.55}}mark{{background:var(--or);color:#17181a}}
.row{{display:flex;justify-content:space-between;align-items:end;gap:10px}}.row h3{{margin-bottom:12px}}button{{min-height:44px;padding:0 18px;border:0;background:var(--ink);color:var(--bg);font:700 16px Pretendard,sans-serif;cursor:pointer;margin-bottom:8px}}button:focus-visible,a:focus-visible,input:focus-visible{{outline:3px solid var(--or);outline-offset:2px}}
pre{{background:var(--soft);padding:16px;margin:0;white-space:pre-wrap;font:15px/1.6 Pretendard,sans-serif}}section{{padding-bottom:50px}}table{{width:100%;border-collapse:collapse}}td:nth-child(2){{white-space:nowrap}}td,th{{text-align:left;padding:12px 10px 12px 0;border-bottom:1px solid var(--soft);vertical-align:top}}header a{{color:#17181a}}
@media(max-width:760px){{.two,.three{{grid-template-columns:minmax(0,1fr)}}}}</style></head><body>
<header><div class=w><div class=two><div><h1>두 편은 녹음만 하면 완성됩니다</h1><p>오또봇과 에어밴드는 이미 올린 쇼츠와 블로그 사진으로 화면을 다 채웠어요. 오리 다리만 조립할 때 사진 3장과 영상 1개가 더 필요합니다.</p></div><img src=otto1.jpg alt="오또봇 편 썸네일: 뒤로 걷는다"></div></div></header>
<nav><div class=w><a href=#start>순서</a><a href=#otto>오또봇</a><a href=#airband>에어밴드</a><a href=#duck>오리 다리</a><a href=#grow>조회수</a></div></nav>
<section id=start><div class=w><h3>내가 할 일</h3>
{check('d-1','<b>초안 보기.</b> 동영상 폴더 → 헥스랩_유튜브 → 완성 → otto → 초안.mp4','에어밴드는 완성 → airband → 초안.mp4. 지금은 목소리 자리가 비어 있어요.')}
{check('d-2','<b>대본을 내 말투로 고치기.</b> 겪은 일과 다르게 적힌 문장은 꼭 고치세요','tools/youtube/episodes.py의 글자를 바꾸거나, 저에게 “12번 대사 이렇게 바꿔 줘”라고 하면 됩니다.')}
{check('d-3','<b>한 번에 쭉 녹음.</b> ‘따라 읽기 녹음’ 페이지를 켜고, 이불이나 옷장 앞에서 폰은 입에서 한 뼘','틀린 줄은 바로 다시 읽으면 돼요. 파일 하나를 Claude 대화창에 올리면 줄별로 자동으로 자릅니다.')}
{check('d-4','<b>바꾸고 싶은 장면만 내 사진 · 영상 넣기 (선택).</b> 내촬영/otto/12.jpg처럼 번호로 저장','8초 지점부터 쓰려면 12@8.mp4. 사진도 영상도 됩니다. 오리 다리 사진은 내촬영/duck에 넣으세요.')}
{check('d-5','<b>“오또 영상 다시 뽑아 줘”라고 말하기</b>','목소리 길이에 맞춰 화면, 자막, 챕터가 자동으로 다시 맞춰져요. 직접 하려면 python3 tools/youtube/build.py otto --final')}
{check('d-6','<b>완성본을 끝까지 보고 업로드</b>','캡컷에서 더 다듬으려면 --clean으로 자막 없는 영상을 뽑아 자막.srt와 함께 불러오세요.')}
<h3>올리는 순서</h3><table><tr><th>언제</th><th>무엇</th><th>이유</th></tr><tr><td>1월 8일 금</td><td>오또봇</td><td>재료가 다 있고, 이미 올린 춤 쇼츠 3개가 바로 연결돼요</td></tr><tr><td>1월 15일 금</td><td>에어밴드</td><td>촬영 없이 녹음만 하면 돼요. 일주일 간격을 두면 1편 결과를 보고 썸네일을 고칠 수 있어요</td></tr><tr><td>5분 시험을 마친 주</td><td>오리 다리</td><td>움직이는 다리가 나와야 결말이 생겨요. 날짜보다 결과가 먼저입니다</td></tr></table>
<h3>오리 다리를 찍을 때</h3><p>폰은 가로, 1080p 30프레임. 창가나 스탠드 하나로 밝게. 말하기 전후로 3초씩 더 찍기. 로봇은 내려다보지 말고 로봇 눈높이에서.</p><p><b>화면에 나오면 안 되는 것:</b> 택배 송장, 주소, 서류, 노트북 알림, 허락받지 않은 얼굴. 지금 쓰는 쇼츠 장면에도 뒤에 종이와 노트북 화면이 흐릿하게 보이니 완성본에서 한 번 더 확인하세요.</p></div></section>
{body}
<section id=grow><div class=band><div class=w><h2>조회수를 위해 할 일</h2><p class=big>썸네일이 약속한 장면을, 첫 30초 안에 보여 주기</p><p>조회수는 보장할 수 없지만, 아래는 효과를 직접 확인하며 고칠 수 있는 것들입니다.</p></div></div><div class=w>
<h3>올리기 전</h3>
{check('g-1','<b>채널 이름 하나로 맞추기.</b> 채널은 “헥스랩 HEXLAB MAKES”, 배너 파일은 “바이브코딩 연구소”, 블로그는 “바이브코딩 랩스”예요','검색해서 다시 찾아올 수 있게 한 이름만 쓰세요. 주소가 @hexlabmakes이니 헥스랩을 추천합니다.')}
{check('g-2','<b>가요 원곡은 롱폼에 넣지 않기.</b> 초안은 춤 영상 소리를 지우고 직접 만든 박자를 깔았어요','바꾸고 싶으면 유튜브 오디오 보관함 곡을 내목소리/bgm.mp3로 넣으면 됩니다.')}
{check('g-3','<b>재생목록 만들기.</b> “로봇 만들기”에 오또봇과 오리, “직접 만든 악기”에 에어밴드')}
<h3>올리는 날</h3>
{check('g-4','<b>이미 올린 춤 쇼츠 3개의 “관련 동영상”을 오또봇 롱폼으로 바꾸기</b>','가장 먼저 할 일이에요. 쇼츠 설명란과 댓글 링크는 눌러지지 않아서, 이 칸이 롱폼으로 가는 길입니다. 스튜디오 → 콘텐츠 → 쇼츠 → 관련 동영상')}
{check('g-5','<b>썸네일 2개로 테스트 걸기.</b> PC 스튜디오의 “테스트 및 비교”','클릭 수가 아니라 시청 시간으로 승자를 정해요. 메뉴가 안 보이면 1안만 쓰세요. 쇼츠에는 없는 기능입니다.')}
{check('g-6','<b>고정 댓글 달고, 첫날 댓글에 모두 답하기</b>')}
{check('g-7','<b>블로그 글 맨 위와 GitHub 첫 화면에 영상 넣기.</b> 누코더스 모임방에도 공유','팀 프로젝트라 팀원 이름과 얼굴은 허락받고 넣으세요.')}
{check('g-8','<b>쇼츠 3개를 이틀 간격으로.</b> 셋 다 관련 동영상을 롱폼으로 연결')}
<h3>올린 뒤 숫자 보고 고치기</h3><table><tr><th>스튜디오에서 볼 것</th><th>낮으면</th></tr><tr><td>노출 클릭률 (내 다른 영상과 비교)</td><td>썸네일 글자나 제목을 바꾸기. 둘을 한꺼번에 바꾸지 않기</td></tr><tr><td>30초까지 본 비율</td><td>다음 편 첫 장면을 더 세게. 인사와 자기소개는 빼기</td></tr><tr><td>그래프가 뚝 떨어지는 곳</td><td>그 장면 종류를 다음 편에서 짧게</td></tr><tr><td>그래프가 솟는 곳</td><td>그 부분을 잘라 쇼츠로</td></tr></table><p>시청 유지 그래프의 주요 순간은 60초 이상 영상이 조회 100회를 넘어야 보입니다. 그전에는 숫자에 흔들리지 마세요.</p>
<h3>근거</h3><p><a href="https://support.google.com/youtube/answer/16391400">제목 · 썸네일 테스트</a>, <a href="https://support.google.com/youtube/answer/13861714">썸네일 테스트 조건</a>, <a href="https://support.google.com/youtube/answer/9314415">시청 유지 주요 순간</a>, <a href="https://support.google.com/youtube/answer/9884579">챕터 조건</a>, <a href="https://support.google.com/youtube/answer/14075157">쇼츠 관련 동영상</a> (모두 유튜브 고객센터)</p></div></section>
<script>{{const K='yt-guide-v1';let d={{}};try{{d=JSON.parse(localStorage.getItem(K))||{{}}}}catch{{}}
document.querySelectorAll('input').forEach(i=>{{i.checked=!!d[i.id];i.addEventListener('change',()=>{{d[i.id]=i.checked;try{{localStorage.setItem(K,JSON.stringify(d))}}catch{{}}}})}});
document.querySelectorAll('button').forEach(b=>b.addEventListener('click',async()=>{{const e=document.getElementById(b.dataset.c);try{{await navigator.clipboard.writeText(e.textContent);b.textContent='복사됨'}}catch{{getSelection().selectAllChildren(e);b.textContent='선택됨'}}setTimeout(()=>b.textContent='복사',1500)}}))}}</script></body></html>"""
(out / "index.html").write_text(page); print(out / "index.html")
