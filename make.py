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
json.loads(raw)  # refuse invalid data without modifying the old HTML
out = root / '증바람.html'
out.write_text(before + head + raw.strip().replace('</', '<\\/') + tail + after, encoding='utf-8')
(root / 'index.html').write_bytes(out.read_bytes())  # GitHub Pages 첫 화면
print(f'Created {out.name}: {out.stat().st_size:,} bytes')
