from pathlib import Path
import json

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
raw = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
out = root / '증바람.html'
out.write_text(before + head + raw.strip().replace('</', '<\\/') + tail + after, encoding='utf-8')
(root / 'index.html').write_bytes(out.read_bytes())  # GitHub Pages 첫 화면
print(f'Created {out.name}: {out.stat().st_size:,} bytes')
