"""새 패치 자료를 받아 data.json·index.html 까지 다시 만든다. 실패하면 원래대로 되돌린다.
실행: python update.py          (이미 받아 둔 자료로 다시: python update.py --again)"""
import json, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD, NEW, BAK = (HERE.parent / n for n in ('.data', '.data-new', '.data-old'))
OUTS = [HERE / n for n in ('data.json', 'index.html', '증바람.html')]
CD, DD, MM = 'https://raw.communitydragon.org/latest', 'https://ddragon.leagueoflegends.com', 'https://mayhemmeta.com'
OP = 'https://op.gg/lol/modes'
STR = 'data/menu/en_us/lol.stringtable.json'


def get(job):
    """하나 받기: 처음 1번 + 다시 3번, 한 번에 최대 5분. 그래도 안 되면 멈춘다."""
    url, name = job
    r = subprocess.run(['curl', '-fsSL', '--compressed', '--connect-timeout', '15', '--max-time', '300', '--retry', '3',
                        '--retry-all-errors', '-o', str(NEW / name), url], capture_output=True, text=True, errors='replace')
    if r.returncode:
        raise SystemExit(f'받기 실패: {url}\n{r.stderr.strip()}')


def read(d, name):
    j = json.loads((d / name).read_text(encoding='utf-8'))
    return j.get('entries', j) if isinstance(j, dict) else j


def spell_order(i):
    """실제 게임에서 스킬을 올린 순서별 판수(증바람 + 칼바람). 표본이 30판도 안 되거나 못 받으면 지난번 값을 그대로 쓴다."""
    n = {}
    for mode in ('aram-mayhem', 'aram'):
        try:
            get((f'{OP}/{mode}/{i}/skills', f'op/{mode}-{i}.html'))
        except SystemExit as e:
            print(f'스킬 순서 못 받음: {i} ({e})')
            continue
        s = (NEW / f'op/{mode}-{i}.html').read_text(encoding='utf-8').replace('\\"', '"').partition('"skill_masteries":')[2]
        for ids, play in re.findall(r'"ids":\[([QWER",]+)\],"play":(\d+)', s):
            k = 'R' + re.sub('[^QWE]', '', ids) if i != 'udyr' else re.sub('[^QWER]', '', ids)   # 우디르만 R 도 보통 스킬처럼 고른다
            n[k] = n.get(k, 0) + int(play)
    if sum(n.values()) >= 30:
        return n
    print(f'스킬 순서 표본 부족, 지난번 값 유지: {i} {n}')
    return read(OLD, 'spell_order.json').get(i, {}) if (OLD / 'spell_order.json').exists() else {}


def download():
    shutil.rmtree(NEW, ignore_errors=True)
    (NEW / 'champ').mkdir(parents=True)
    (NEW / 'op').mkdir()
    get((f'{DD}/api/versions.json', 'versions.json'))
    v = read(NEW, 'versions.json')[0]
    with ThreadPoolExecutor(5) as ex:
        list(ex.map(get, [(f'{DD}/cdn/{v}/data/ko_KR/championFull.json', 'champ_ko.json'), (f'{DD}/cdn/{v}/data/ja_JP/championFull.json', 'champ_ja.json'),
                          (f'{CD}/content-metadata.json', 'cd_version.json'), (f'{CD}/game/maps/modespecificdata/kiwi.bin.json', 'kiwi.json'),
                          (f'{CD}/game/ko_kr/{STR}', 'str_ko.json'), (f'{CD}/game/ja_jp/{STR}', 'str_ja.json'), (f'{MM}/augments', 'mm_aug.html')]))
        cd = read(NEW, 'cd_version.json')['version']
        if cd.split('.')[:2] != v.split('.')[:2]:
            raise SystemExit(f'게임 자료끼리 패치가 다름: {v} / {cd}. 하루쯤 뒤에 다시 하세요.')
        ids = [c.lower() for c in read(NEW, 'champ_ko.json')['data']]
        list(ex.map(get, [(f'{MM}/champions/{i}', f'champ/{i}.html') for i in ids]))
        (NEW / 'spell_order.json').write_text(json.dumps(dict(zip(ids, ex.map(spell_order, ids)))), encoding='utf-8')
    shutil.rmtree(NEW / 'op')
    print(f'받음: 패치 {v}, 챔피언 {len(ids)}명')


def facts(d):
    """손으로 적은 글이 기대는 원본: 효과문(build.py 의 FIX)은 문구·스킬 값·퀘스트, skills.json 은 챔피언 스킬 설명·올리는 순서"""
    src = (HERE / 'build.py').read_text(encoding='utf-8')
    ids, extra = {int(x) for x in re.findall(r'^ (\d{4}): ', src, re.M)}, set(re.findall(r"(?:JA|STR)\['([^']+)'\]", src))
    kiwi, out = read(d, 'kiwi.json'), {}
    text = [{k.lower(): v for k, v in read(d, f'str_{l}.json').items()} for l in ('ko', 'ja')]
    for a in kiwi.values():
        if isinstance(a, dict) and a.get('__type') == 'AugmentData' and a['AugmentPlatformId'] in ids:
            spells = [((kiwi.get(p) or {}).get('mSpell') or {}) for p in [a.get('RootSpell'), *(a.get('AdditionalSpells') or [])] if p]
            out[text[0][a['NameTra'].lower()]] = [[s.get(k) for s in spells for k in ('DataValues', 'mSpellCalculations')],
                                                 kiwi.get((a.get('QuestData') or {}).get('Quest')), [t.get(a['AugmentTooltipTra'].lower()) for t in text]]
    out.update({k: [t.get(k) for t in text] for k in extra})
    out.update({p: o for p, o in kiwi.items() if isinstance(o, dict) and o.get('__type') == 'ModesQuestData'})
    order = read(d, 'spell_order.json') if (d / 'spell_order.json').exists() else {}
    champs = [read(d, f'champ_{l}.json')['data'] for l in ('ko', 'ja')]
    out.update({c['name'] + ' 스킬': [max(o := order.get(i.lower()) or {'': 0}, key=o.get), [[s['name'], s['description']] for x in champs for s in (x[i].get('passive') or {'name': '', 'description': ''}, *x[i].get('spells', []))]]
                for i, c in champs[0].items()})
    return out


def undo(what, fn):
    """되돌리기 한 건. 백신 등이 파일을 잠깐 잡고 있으면 기다렸다 다시 하고, 끝내 안 되면 알리고 다음 것으로 넘어간다."""
    for n in range(10):
        try:
            fn()
            return True
        except OSError as e:
            err = e
            time.sleep(.5)
    print(f'되돌리지 못함: {what} ({err})')
    return False


def swap():
    """새 자료를 .data 로 옮긴다(다른 파일은 그대로). 중간에 실패하면 옮긴 것을 거꾸로 되돌린다."""
    done = []
    try:
        BAK.mkdir()
        OLD.mkdir(exist_ok=True)
        for f in sorted(NEW.iterdir()):
            for a, b in ((OLD / f.name, BAK / f.name), (f, OLD / f.name)):
                if a.exists():
                    a.rename(b)
                    done.append((a, b))
    except BaseException:
        if all([undo(a, lambda: b.rename(a)) for a, b in reversed(done)]):
            BAK.rmdir()
        raise


def main():
    if BAK.exists():
        raise SystemExit(f'{BAK} 가 남아 있음: 지난 갱신이 중간에 끊겼습니다. 안의 파일을 {OLD} 로 되돌린 뒤 다시 하세요.')
    if '--again' not in sys.argv:
        download()
    before = {p: p.read_bytes() if p.exists() else None for p in OUTS}
    try:
        for cmd in (['-I', '-X', 'utf8', 'build.py'], ['-X', 'utf8', 'make.py']):
            subprocess.run([sys.executable, *cmd], cwd=HERE, env={**os.environ, 'ARAM_SRC': str(NEW)}, check=True)
        a, b = facts(OLD), facts(NEW)
        changed = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
        swap()
    except BaseException as e:
        ok = all([undo(p, lambda: p.unlink(missing_ok=True) if raw is None else p.write_bytes(raw)) for p, raw in before.items()])
        print('\n실패:', '원래 파일로 되돌렸습니다.' if ok else '일부를 되돌리지 못했습니다(위 목록). git 으로 되돌리세요.', '고친 뒤 python update.py --again')
        raise SystemExit(1) if isinstance(e, subprocess.CalledProcessError) else e
    shutil.rmtree(BAK, ignore_errors=True)
    shutil.rmtree(NEW, ignore_errors=True)
    print('\n직접 확인할 것(손으로 적은 효과문·스킬 요령의 원본이 바뀜):' if changed else '\n손으로 적은 효과문·스킬 요령의 원본은 그대로입니다.', *changed, sep='\n  ')
    print('완료. index.html 을 열어 보고 커밋·푸시하면 공개됩니다.')


if __name__ == '__main__':
    main()
