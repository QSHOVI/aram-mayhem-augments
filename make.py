from pathlib import Path
import json
import re

root = Path(__file__).resolve().parent
head, tail = '/*DATA*/', '/*END*/'
template = (root / 'template.html').read_text(encoding='utf-8-sig')
if template.count(head) != 1 or template.count(tail) != 1:
    raise ValueError('template must contain exactly one DATA and END marker')
before, data_block = template.split(head, 1)
_, after = data_block.split(tail, 1)
raw = (root / 'data.json').read_text(encoding='utf-8-sig')
data = json.loads(raw)  # refuse invalid data without modifying the old HTML

# '처음이에요' 화면: 패치 뒤 통계가 바뀌어 추천이 안 맞으면 여기서 멈춘다
start = json.loads((root / 'start.json').read_text(encoding='utf-8'))
augs, champs = {a['i']: a for a in data['A']}, {c['id']: c for c in data['C']}
for x in start['champs']:
    c = champs[x['id']]
    stats = {r[0]: r for r in data['S'][str(c['k'])]}
    if c['w'] < 49:
        raise ValueError(f"{c['n']}: 승률 {c['w']}%")
    if [augs[i]['r'] for i in x['a']] != [0, 0, 1, 1, 2, 2]:
        raise ValueError(f"{c['n']}: 증강 등급 순서가 실버2·골드2·프리즘2가 아님")
    for i in x['a']:
        if str(i) not in start['why'] or stats[i][1] < 500 or stats[i][4] < 1:
            raise ValueError(f"{c['n']} - {augs[i]['n']}: 이유 없음 또는 통계 미달 {stats[i]}")
data['B'] = start

# 챔피언별 스킬 쓰는 법: 새 챔피언이 나왔는데 글이 없으면 여기서 멈춘다
how = json.loads((root / 'skills.json').read_text(encoding='utf-8'))
if how.keys() != champs.keys():
    raise ValueError(f'skills.json 과 챔피언 목록이 다름: {sorted(how.keys() ^ champs.keys())}')
for i, h in how.items():
    if not h['c'].split() or set(h['c'].split()) - set('QWERA') or not all(h[k].strip() for k in ('ko', 'ja', 'xko', 'xja')):
        raise ValueError(f'skills.json {i}: 빈 글 또는 QWERA 가 아닌 글자')
    if len(h['tko']) != len(h['tja']) or len(h['tko']) < 2 or not all(x.strip() for x in h['tko'] + h['tja']):
        raise ValueError(f'skills.json {i}: 실전 요령은 한국어·일본어 같은 개수로 2개 이상')
    if re.search('[가-힣]', ''.join([h['ja'], h['xja'], *h['tja']])) or re.search('[ぁ-んァ-ヶ]', ''.join([h['ko'], h['xko'], *h['tko']])):
        raise ValueError(f'skills.json {i}: 한국어와 일본어가 섞임')
    f = [h.get('fko'), h.get('fja')]
    if any(f) and not all(x and x.strip() for x in f) or re.search('[가-힣]', f[1] or '') or re.search('[ぁ-んァ-ヶ]', f[0] or ''):
        raise ValueError(f'skills.json {i}: 점멸 연계는 한국어·일본어 둘 다 있거나 둘 다 없어야 함')
    champs[i]['h'] = h

# 자동 창 프로그램 버전이 화면 쪽과 다르면 새 버전 안내가 틀리므로 멈춘다
program = (root / 'aram-window.cmd').read_text(encoding='utf-8')
if re.search(r'\$appVersion=(\d+)', program)[1] != re.search(r'const APP=(\d+)', template)[1]:
    raise ValueError('aram-window.cmd 의 $appVersion 과 template.html 의 APP 이 다름')
raw = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
out = root / '증바람.html'
out.write_text(before + head + raw.strip().replace('</', '<\\/') + tail + after, encoding='utf-8')
(root / 'index.html').write_bytes(out.read_bytes())  # GitHub Pages 첫 화면
print(f'Created {out.name}: {out.stat().st_size:,} bytes')
