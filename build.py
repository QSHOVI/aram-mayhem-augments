"""증바람(아수라장) 증강 데이터 만들기: ../.data 원본 -> data.json. 실행: python -I -X utf8 build.py"""
import json, re, html, glob, os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.environ.get('ARAM_SRC') or os.path.join(HERE, '..', '.data')   # update.py 는 새로 받은 폴더를 넘긴다
def load(n):
    d = json.load(open(os.path.join(SRC, n), encoding='utf8')); return d.get('entries', d) if isinstance(d, dict) else d
def rd(p): return open(p, encoding='utf8').read()
kiwi = load('kiwi.json'); STRS = {l: {k.lower(): v for k, v in load(f'str_{l}.json').items()} for l in ('ko', 'ja')}
LANG = 'ko'; STR = STRS['ko']   # 효과문을 만드는 언어. use() 로 바꾼다
def use(l):
    global LANG, STR
    LANG, STR = l, STRS[l]
def fnv(s):
    r = 0x811c9dc5
    for c in s.lower().encode(): r = ((r ^ c) * 0x01000193) & 0xffffffff
    return '{%08x}' % r
low = lambda d: {k.lower(): v for k, v in d.items()}

STAT = {0:'주문력',1:'방어력',2:'공격력',4:'공격 속도',6:'마법 저항력',7:'이동 속도',8:'치명타 확률',9:'치명타 피해량',11:'스킬 가속',12:'최대 체력',
        15:'대상 잃은 체력',22:'마법 관통력',29:'물리 관통력',34:'회복·보호막 효과'}
UNIT_JA = dict(zip(STAT.values(), ('魔力','物理防御','攻撃力','攻撃速度','魔法防御','移動速度','クリティカル率','クリティカルダメージ','スキルヘイスト','最大体力','対象の減少体力','魔法防御貫通','脅威','体力回復・シールド効果')))
UNIT_JA.update({'추가 마나':'増加マナ', '최대 마나':'最大マナ'})
def unit(u):
    if LANG == 'ko': return u
    for k, j in (('기본 ', '基本'), ('추가 ', '増加')):
        if u.startswith(k) and u not in UNIT_JA: return j + UNIT_JA[u[len(k):]]
    return UNIT_JA[u]
class Miss(Exception): pass
def num(x, nd=2):
    if abs(x) >= 10: nd = 1
    s = f'{round(x + 1e-9, nd):.{nd}f}'
    return s.rstrip('0').rstrip('.') if '.' in s else s

class Spell:
    def __init__(s, path):
        m = (kiwi.get(path) or {}).get('mSpell') or {}
        s.raw = m; s.dv = {}
        for d in m.get('DataValues') or []:
            v = d.get('values') or [0]; s.dv[d['name'].lower()] = v[1] if len(v) > 1 else v[0]
        s.calc = low(m.get('mSpellCalculations') or {})
    def val(s, n):
        for k in (n.lower(), fnv(n)):
            if k in s.dv: return s.dv[k]
        raise Miss('dv ' + n)
    def find(s, n):
        for k in (n.lower(), fnv(n)):
            if k in s.calc: return s.calc[k]
        raise Miss('calc ' + n)
    # 값 = [(시작, 끝, 단위)] 의 합. 단위 '' 는 그냥 수, 나머지는 능력치 계수
    def part(s, p):
        t = p['__type']
        if t == 'NumberCalculationPart': return [(p.get('mNumber', 0),) * 2 + ('',)]
        if t == 'NamedDataValueCalculationPart': return [(s.val(p['mDataValue']),) * 2 + ('',)]
        if t == 'ByCharLevelInterpolationCalculationPart': return [(p.get('mStartValue', 0), p.get('mEndValue', 0), '')]
        if t == '{ee18a47b}': return [(s.val(p['StartDataValue']), s.val(p['EndDataValue']), '')]
        if t == 'ByCharLevelBreakpointsCalculationPart':
            a = b = p.get('mLevel1Value', 0); per = p.get('mInitialBonusPerLevel', 0); lv = 1
            for q in sorted(p.get('mBreakpoints') or [], key=lambda q: q.get('mLevel', 0)):
                L = q.get('mLevel', 0); b += per * (L - 1 - lv); lv = L - 1
                b += q.get('mAdditionalBonusAtThisLevel', 0)
                if '{57fdc438}' in q or 'mBonusPerLevelAtAndAfter' in q: per = q.get('mBonusPerLevelAtAndAfter', q.get('{57fdc438}', 0))
            return [(a, b + per * (18 - lv), '')]
        if t in ('StatByCoefficientCalculationPart', 'StatByNamedDataValueCalculationPart'):
            c = p.get('mCoefficient', 1 if 'mDataValue' not in p else None)
            if 'mDataValue' in p: c = s.val(p['mDataValue'])
            st = p.get('mStat', 0)
            if st not in STAT: raise Miss(f'stat {st}')
            f = p.get('mStatFormula', 0)
            return [(c, c, ({1:'기본 ', 2:'추가 '}.get(f, '') + STAT[st]))]
        if t == 'AbilityResourceByCoefficientCalculationPart': return [(p.get('mCoefficient', 0),) * 2 + ('추가 마나' if p.get('mStatFormula') == 2 else '최대 마나',)]
        if t == 'BuffCounterByCoefficientCalculationPart': return [(p.get('mCoefficient', 0),) * 2 + ('중첩 수',)]
        if t == 'BuffCounterByNamedDataValueCalculationPart': return [(s.val(p['mDataValue']),) * 2 + ('중첩 수',)]
        if t == '{f3cbe7b2}': return s.parts(s.find(p['mSpellCalculationKey']))
        if t == '{2b25a73a}': v = s.val(p['DataValue']); return [(v, v, '최대 마나')]
        if t == 'SumOfSubPartsCalculationPart': return [x for q in p['mSubparts'] for x in s.part(q)]
        if t == 'ProductOfSubPartsCalculationPart': return s.mul(s.part(p['mPart1']), s.part(p['mPart2']))
        raise Miss('part ' + t)
    @staticmethod
    def mul(A, B):
        if any(u for *_, u in A) and any(u for *_, u in B): raise Miss('능력치끼리 곱')
        if any(u for *_, u in A): A, B = B, A
        a, b = sum(x[0] for x in A), sum(x[1] for x in A)
        return [(a * x, b * y, u) for x, y, u in B]
    def parts(s, c):
        if c['__type'] == 'GameCalculationModified':
            r = s.parts(s.find(c['mModifiedGameCalculation'])); m = s.part(c['mMultiplier'])
            return s.mul(r, m)
        if c['__type'] == 'GameCalculationConditional': return s.parts(s.find(c['mDefaultGameCalculation']))
        r = [x for p in c.get('mFormulaParts') or [] for x in s.part(p)]
        return s.mul(r, s.part(c['mMultiplier'])) if c.get('mMultiplier') else r
    def pct(s, c):
        if 'mModifiedGameCalculation' in c and 'mDisplayAsPercent' not in c: return s.pct(s.find(c['mModifiedGameCalculation']))
        if 'mDefaultGameCalculation' in c: return s.pct(s.find(c['mDefaultGameCalculation']))
        return bool(c.get('mDisplayAsPercent'))
    def fmt(s, P, pct, k=1):
        flat = [x for x in P if not x[2]]; a, b = sum(x[0] for x in flat) * k, sum(x[1] for x in flat) * k
        m, sfx = (100, '%') if pct else (1, ''); a *= m; b *= m; out = []
        if flat and (a or b or len(flat) == len(P)): out.append(num(a) + sfx if abs(a - b) < 1e-6 else f'{num(a)}~{num(b)}{sfx}')
        agg = {}; ko = LANG == 'ko'
        for x, y, u in P:
            if u: p, q = agg.get(u, (0, 0)); agg[u] = (p + x * k, q + y * k)
        for u, (x, y) in agg.items():
            if u == '중첩 수': z = (num(x * m) if abs(x-y) < 1e-6 else f'{num(x*m)}~{num(y*m)}') + sfx; out.append(f'중첩당 {z}' if ko else f'スタックごとに{z}'); continue
            # 회복·보호막 효과는 게임 안에서 10% = 0.1 이라 1%당 값으로, 나머지 퍼센트 계산식은 능력치 100당 %로 적는다
            if '치명타' in u or '공격 속도' in u:   # 이 능력치도 100% = 1 로 저장돼 있다
                v = unit(u); out.append((f'{v}의 {num(x*100)}%' if ko else f'{v}の{num(x*100)}%') if pct else f'{v} 100%당 {num(x)}' if ko else f'{v}100%ごとに{num(x)}'); continue
            hsp = '회복·보호막' in u; f = (.01 if hsp else 100) * (m if pct or hsp else 1)
            z = num(x * f) if abs(x - y) < 1e-9 else f'{num(x*f)}~{num(y*f)}'
            v = unit(u)
            if ko: out.append(f'{v} 1%당 {z}{sfx}' if hsp else f'{v} 100당 {z}%' if pct else f'{v}의 {z}%')
            else: out.append(f'{v}1%ごとに{z}{sfx}' if hsp else f'{v}100ごとに{z}%' if pct else f'{v}の{z}%')
        return ' + '.join(out) if len(out) < 2 else f'{out[0]}(+{", +".join(out[1:])})'
    def show(s, n, k=1):
        try: c = s.find(n)
        except Miss:
            return num(s.val(n) * k)
        T = c['__type']
        if T == 'GameCalculationConditional':
            req = c['mConditionalCalculationRequirements']['__type']
            if req != 'IsRangedCastRequirement': raise Miss('조건 ' + req)
            d, r = s.find(c['mDefaultGameCalculation']), s.find(c['mConditionalGameCalculation'])
            A, B = s.fmt(s.parts(d), s.pct(d), k), s.fmt(s.parts(r), s.pct(r), k)
            return A if A == B else f'[근접 {A} / 원거리 {B}]' if LANG == 'ko' else f'[近接 {A} / 遠隔 {B}]'
        A = s.fmt(s.parts(c), s.pct(c), k)
        if T == '{e9a3c91d}':
            B = s.fmt(s.mul(s.parts(c), s.part(c['mRangedMultiplier'])), s.pct(c), k)
            return A if A == B else f'[근접 {A} / 원거리 {B}]' if LANG == 'ko' else f'[近接 {A} / 遠隔 {B}]'
        return A

ALL = {}   # 스크립트 이름 -> Spell (다른 스킬을 가리키는 @spell.이름:값@ 용)
for p, o in kiwi.items():
    if isinstance(o, dict) and o.get('mSpell'): ALL.setdefault((o.get('mScriptName') or p.split('/')[-1]).lower(), p)

Q = "<font color='#F0C200'>"
# 게임 문구가 단계별로 나뉘어 있거나(@f4@ 등) 이름이 숨겨진 것: 게임 정의(ModesQuests)의 목표 수치로 직접 적은 문구
JA = STRS['ja']
FIX = {'ko': {
 2102: STR['{1c51cceb8a}'].split('<br><br>')[0] + '<br><br>퀘스트(누적 화상 피해량)<br>1단계 1,500: 화상 범위 @Range@ → @Range2@<br>2단계 15,000: 화상 피해량 2배<br>3단계 30,000: 화상 범위 @Range2@ → @Range3@',
 2116: '퀘스트: 선택한 스킬로 적 챔피언을 10회 맞혀야 합니다.<br><br>보상: 그 스킬의 피해량이 영구적으로 @DamageAmpReward@% 증가합니다.',
 2100: '퀘스트: 선택한 스킬로 적 챔피언을 맞혀야 합니다.<br><br>1단계(10회): 그 스킬의 스킬 가속 @AbilityHasteReward@<br>2단계(총 30회): 그 스킬의 스킬 가속 @MaxAbilityHasteReward@',
 2103: '퀘스트: 스킬로 @SnipeDistance@ 이상 떨어진 적 챔피언을 15회 저격해야 합니다.<br><br>보상: 저격한 적 챔피언에게 유성을 날려 주변 지역에 <magicDamage>@Damage@의 마법 피해</magicDamage>를 입힙니다. 거리가 멀수록 피해량(최대 @MaxDamageDistanceScaling@배)과 범위가 커집니다. (대상별 재사용 대기시간 @PerTargetPerCastIdCooldown@초)',
 2055: '퀘스트: 선택한 스킬로 적 챔피언을 여러 번 맞혀야 합니다. (필요 횟수는 스킬의 기본 재사용 대기시간이 길수록 적음)<br><br>보상: 퀘스트 레벨당 추가 투사체를 1개 발사합니다. 같은 적에게 두 번째부터는 @DamageDeductionRatio*100@%의 피해만 입힙니다.',
 1205: '<scaleAD>추가 공격력</scaleAD>을 <scaleAP>주문력</scaleAP>으로 전환합니다. 또한 <scaleAP>주문력이 @APAmp*100@%</scaleAP> 증가합니다.<br><br>전환 비율은 공격력 1당 주문력 @ConversionRate@입니다.',
 2077: '선택한 스킬로 적 챔피언을 <status>이동 불가</status> 상태로 만들거나 이동 스킬을 사용할 수 없게 하면 추가로 <magicDamage>@Damage@의 마법 피해</magicDamage>를 입히고 <healing>최소 @Heal@의 체력</healing>을 회복합니다.<br><br><rules>체력 회복량은 스킬 재사용 대기시간에 비례해 @BonusHealingPercent_Max*100@%까지 증가합니다.</rules>',
 2083: '@BurstDurationCheck@초 안에 적 챔피언 체력의 @BurstRequirement@ 이상 피해를 입히면 해당 적이 <keyword>이빨</keyword>을 떨어뜨립니다.<br><br>이빨을 모으면 물리 관통력을 @LethalityPerTooth@, 마법 관통력을 @MPenPerTooth@ 얻습니다.<br><br><rules>대상당 @PerTargetCooldown@초의 재사용 대기시간이 적용됩니다.</rules>',
 3016: '적 챔피언에게 @Mark_Duration@초 이내에 연속해서 3회 기본 공격할 때마다 중첩을 얻고 <trueDamage>@Calc_Damage@의 최대 체력 비례 고정 피해</trueDamage>를 입힙니다. 중첩당 <trueDamage>@Calc_Damage_Per_Stack@의 고정 피해</trueDamage>가 더해집니다.',
 1067: '선택한 스킬 사용 시 <healing>@HealAmount@의 체력</healing>을 회복합니다.<br><br><rules>스킬 재사용 대기시간이 길수록 @BonusPercentMax*100@%까지 증가합니다.</rules>',
 1154: '퀘스트: 챔피언 처치 관여를 18회 달성해야 합니다.<br><br>보상: 황금 뒤집개 (거의 모든 능력치를 주는 아이템)',
}, 'ja': {
# 공식 일본어 문장에서 게임 중에만 채워지는 칸(횟수·단계)만 숫자로 바꾼 것
 2102: JA['{1c51cceb8a}'].split('<br><br>')[0] + '<br><br>' + JA['kiwi_burnbabyburn_desc'].split('<br><br>', 1)[1] + '<br><br><rules>1,500: 範囲 @Range@ → @Range2@<br>15,000: ダメージ2倍<br>30,000: 範囲 @Range2@ → @Range3@</rules>',
 2116: JA['augment_specializedempowerment_desc'].replace('@QuestRequirement@', '10').replace('恒久的に増加', '恒久的に@DamageAmpReward@%増加'),
 2100: JA['augment_specializedrecursion_questmilestone'].split('<br><br>クエスト進捗')[0].replace('@QuestRequirement@', '10') + '<br><br><rules>合計30回: スキルヘイスト@MaxAbilityHasteReward@</rules>',
 2103: JA['augment_bangbang_desc'].replace('@QuestRequirement@', '15').replace('魔法ダメージ</', '@Damage@の魔法ダメージ</') + '<br><br><rules>スナイプ: 距離@SnipeDistance@以上<br>距離に応じてダメージ増加(最大@MaxDamageDistanceScaling@倍)<br>対象ごとにクールダウン@PerTargetPerCastIdCooldown@秒</rules>',
 2055: JA['kiwi_aram_augment_multshot_tooltip'].replace('@QuestRequirement@回', '複数回') + '<br><br><rules>必要な回数は、クールダウンの長いスキルほど少ない<br>同じ敵への2発目以降は@DamageDeductionRatio*100@%のダメージ</rules>',
 1205: JA['cherry_adapt_tooltipdescription'].replace('@APAmpCalcTooltip@', '@APAmp*100@%'),
 2077: JA['kiwi_augment_darkwind_tooltip'].replace('体力を@f3@', '体力を最低@Heal@').replace('合計ダメージ: <magicDamage>@f2@</magicDamage><br>最小体力回復量: <healing>@Heal@</healing><br>体力回復量の合計: <healing>@f1@</healing><br><br>', ''),
 2083: re.sub(r'<br><br><attention>@f1@.*?付与している。', '<br><br><keyword>歯</keyword>を拾うと、恒久的に@LethalityPerTooth@の脅威と@MPenPerTooth@の魔法防御貫通を獲得する。', JA['kiwi_augment_burstingteeth_tooltip']),
 3016: JA['kiwi_augment_thirdtimestheharm_tooltip'].replace(' + @f2@の確定ダメージ', '').split('<br><br>')[0],
 1067: JA['kiwi_rabblerousing_tooltip'].replace('@f1@', '@HealAmount@').replace('回復した体力の合計: @f2@<br>', '').replace('回復量は@HealAmount@と同等で、', ''),
 2126: JA['augment_keepgoing_summary'].replace('{{ Item_Keyword_OnHit }}', ''),
 1154: JA['kiwi_quest_urfschampion_summary'].replace('@QuestRequirement@', '18'),
}}
TAG = {'magicdamage':'ap','scaleap':'ap','physicaldamage':'ad','scalead':'ad','truedamage':'td','healing':'hp','scalehealth':'hp','shield':'sh','speed':'ms','status':'cc','keyword':'kw','gold':'gd','rules':'ru'}
def balance(t):   # 줄을 빼면서 한쪽만 남은 색 태그를 맞춘다
    out = []; n = 0
    for x in re.split(r'(<s \w+>|</s>)', t):
        if x == '</s>':
            if not n: continue
            n -= 1
        elif x.startswith('<s '): n += 1
        out.append(x)
    return ''.join(out) + '</s>' * n
assert balance('a</s><s ap>b') == 'a<s ap>b</s>'
DROPPED = []   # 뺀 줄(검수용)
def effect(a):
    t = FIX[LANG].get(a['AugmentPlatformId']) or STR[a['AugmentTooltipTra'].lower()]; miss = []
    t = t.replace('{{Kiwi_Augment_GetJinxed_Tracker}}', '').replace('{{SpellNameOnly}}', '').replace('@Calc_Crit_Damage_Per_Shot@의 물리', '치명타로 늘어난 물리').replace('@Calc_Crit_Damage_Per_Shot@の物理', 'クリティカルで増加した物理')
    for _ in range(4):   # {{키}} 포함문
        def inc(m):
            k = m[1].lower()
            if k in ('spellname',): return '선택한 스킬' if LANG == 'ko' else '選択したスキル'
            k = re.sub(r'@f\d+(\.\d+)?@', '1', k)
            if k in STR: return STR[k]
            miss.append('{{' + m[1] + '}}'); return ''
        t = re.sub(r'\{\{\s*(.*?)\s*\}\}', inc, t)
    t = t.replace(' (@f1@)', '').replace(' (현재: 스킬 가속 @f1.1@)', '').replace('(現在: @f1.1@スキルヘイスト)', '').replace('%i:goldCoins%@Gold@</gold>', '@Gold@ゴールド</gold>').replace('재사용 대기시간이 @f2@초', '재사용 대기시간이')
    t = re.sub(r'<flavorText>.*?</flavorText>', '', t, flags=re.S | re.I)   # 농담 문구
    # 게임 중에만 채워지는 누적 표시(@f1@ …)가 있는 줄은 뺀다
    segs = re.split(r'<br\s*/?>|\n', t, flags=re.I); live = [x for x in segs if re.search(r'@f\d+(\.\d+)?(\*[\d.]+)?@', x)]; DROPPED.append((LANG, a['AugmentPlatformId'], live)); t = '<br>'.join(x for x in segs if x not in live)
    spells = [Spell(p) for p in [a.get('RootSpell')] + list(a.get('AdditionalSpells') or []) if p]
    def ph(m):
        q = m[1]; k = 1; use = spells
        x = re.match(r'(.*?)\*(-?[\d.]+)%?$', q)
        if x: q, k = x[1], float(x[2])
        x = re.match(r'spell\.(.+?):(.+)$', q, re.I)
        if x: use = [Spell(ALL.get(x[1].lower()))]; q = x[2]
        err = None
        for s in use:
            try: return s.show(q, k)
            except Miss as e: err = err if err and not str(err).startswith(('dv', 'calc')) else e
        miss.append(f'@{m[1]}@ <- {err}'); return '�'
    t = re.sub(r'@([^@<>]+?)@', ph, t)
    t = re.sub(r'%i:\w+%', '', t); t = t.replace('%%', '%')
    # 화면용 색 태그만 남긴다
    def tg(m):
        n = m[2].lower()
        if n == 'br': return '\n'
        return ('</s>' if m[1] else f'<s {TAG[n]}>') if n in TAG else ''
    t = re.sub(r'<(/?)(\w+)[^>]*>', tg, t)
    t = balance(t)
    t = t.replace('선택한 스킬 스킬', '선택한 스킬'); t = re.sub(r'-{5,}', '', t); t = re.sub(r'\.(?=[가-힣])', '.\n', t); t = re.sub(r' {2,}', ' ', t)
    t = re.sub(r'<s ru>\s*</s>', '', t); t = re.sub(r'[ \t]*\n[ \t]*', '\n', t); t = re.sub(r'\n{3,}', '\n\n', t); t = re.sub(r'\s+</s>', '</s>', t); t = re.sub(r'<s \w+></s>', '', t).strip()
    if LANG == 'ja': t = re.sub(r'(?<=[ぁ-ん、]) (?=(<s \w+>)?[0-9ァ-ヶ一-龠])', '', t)   # 아이콘을 뺀 자리의 빈칸
    t = t.replace('강화 선택한 스킬은', '선택한 스킬을 강화합니다. 그 스킬의')
    return t, miss

def rsc(p):
    return ''.join(json.loads('"' + m + '"') for m in re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)</script>', rd(p), flags=re.S))
def rows(s):
    for m in re.finditer(r'"rows":(?=\[\{"id")', s): yield json.JSONDecoder().raw_decode(s[m.end():])[0]
def text(p):
    t = re.sub(r'<script.*?</script>|<style.*?</style>', '', rd(p), flags=re.S)
    t = re.sub(r'<a [^>]*href="/augments/(\d+)"[^>]*>', r'[[\1]]', t)
    return re.sub(r'(\|\s*)+', '|', html.unescape(re.sub(r'<[^>]+>', '|', t)))
N = lambda x: float(x.replace(',', ''))

def main():
    # 1) 증강: 비활성(Enabled=false)과 이름이 빈 내부용은 뺀다
    A = {}; skipped = []
    for a in kiwi.values():
        if not (isinstance(a, dict) and a.get('__type') == 'AugmentData'): continue
        i, name = a['AugmentPlatformId'], STR[a['NameTra'].lower()].strip()
        if a.get('Enabled') is False or not name: skipped.append((i, name or a['AugmentNameId'])); continue
        if a['AugmentNameId'].startswith('GoH_'): name = '펜타킬: ' + name
        t, miss = effect(a); assert not miss, (i, miss)
        use('ja'); tj, miss = effect(a); nj = STR[a['NameTra'].lower()].strip(); use('ko'); assert not miss and nj, (i, miss)
        A[i] = {'i': i, 'n': name, 'nj': nj, 'tj': tj, 'r': a.get('rarity', 0), 't': t, 'ic': re.sub(r'\.tex$', '.png', a['AugmentLargeIconPath'].lower())}
    # 2) 전체 승률표
    tab = text(os.path.join(SRC, 'mm_aug.html')); got = 0
    for m in re.finditer(r'\[\[(\d+)\]\]\|[^|]+\|([SABCDF][+-]?)\|([\d.]+)\|%\|([\d.]+)%\|([\d,]+)\|', tab):
        A[int(m[1])].update(tier=m[2], w=N(m[3]), p=N(m[4]), g=int(N(m[5]))); got += 1
    # 3) 챔피언별. 파일 이름 = Data Dragon 챔피언 id 의 소문자
    dj = {int(c['key']): c for c in json.load(open(os.path.join(SRC, 'champ_ja.json'), encoding='utf8'))['data'].values()}
    ddj = json.load(open(os.path.join(SRC, 'champ_ko.json'), encoding='utf8')); dd = {int(c['key']): c for c in ddj['data'].values()}
    key = {c['id'].lower(): k for k, c in dd.items()}
    order = load('spell_order.json'); clean = lambda s: re.sub(r'<[^>]+>|%i:\w+%', '', re.sub(r'(?i)\s*(<br\s*/?>\s*)+', '\n', s)).strip()
    lv = lambda n: [[o, round(g * 100 / max(1, sum(n.values())))] for o, g in sorted(n.items(), key=lambda x: -x[1])[:2]] + [sum(n.values())] if n else None   # [1위 순서, %], [2위 순서, %], 판수
    skill = lambda c: [c['passive'], *c['spells']]   # P Q W E R
    major, minor = ddj['version'].split('.')[:2]; patch = f'{int(major) + 10}.{minor}'   # 16.24.1 -> 26.24
    assert set(re.findall(r'Patch (\d+\.\d+)', rd(os.path.join(SRC, 'mm_aug.html')))) == {patch}, f'승률 사이트의 패치가 게임({patch})과 다름'
    C = {}; S = {}; unknown = set(); worst = 0
    for f in sorted(glob.glob(os.path.join(SRC, 'champ', '*.html'))):
        k = key[os.path.splitext(os.path.basename(f))[0]]; c = dd[k]
        h = re.search(r'\|([\d.]+)\|%\|(?:\([^|]*\)\|)?Win Rate\|([\d.]+)\|%\|(?:\([^|]*\)\|)?Pick Rate\|([\d,]+)\|Games', text(f))
        C[k] = {'k': k, 'id': c['id'], 'n': c['name'], 'nj': dj[k]['name'], 'tg': c['tags'], 'lv': lv(order[c['id'].lower()]),
                'sp': [[clean(a['name']), clean(b['name']), a['image']['full'], clean(a['description']), clean(b['description'])] for a, b in zip(skill(c), skill(dj[k]))], 'w': N(h[1]), 'g': int(N(h[3]))}; L = {}
        for R in rows(rsc(f)):
            for x in R:
                if not x['href'].startswith('/augments/') or not x['games'] or x.get('withheld'): continue
                if x['id'] not in A: unknown.add(x['id']); continue
                L[x['id']] = [x['id'], x['games'], N(x['win_rate']), N(x['baseline_win_rate'])]
        # 사이트의 baseline 은 '안 골랐을 때 승률'이 아니라 차이를 200판 기준으로 미리 줄인 값이라, 직접 계산하고 대조만 한다
        W, G = C[k]['w'], C[k]['g']
        for x in L.values():
            n, w, site = x[1:]; x[3] = round((W * G - n * w) / (G - n), 2)
            if n >= 30: worst = max(worst, abs((w - x[3]) * n / (n + 200) - (w - site)))
        S[k] = list(L.values())
    # 4) 표본이 적을수록 차이를 0 쪽으로 줄인 보정 점수. K 는 실제 차이의 퍼짐(tau^2)에서 추정
    R = [x for L in S.values() for x in L if x[1] >= 100]; d = [x[2] - x[3] for x in R]; mu = sum(d) / len(d)
    noise = sum(x[2] * (100 - x[2]) * (1 / x[1] + 1 / (C[k]['g'] - x[1])) for k, L in S.items() for x in L if x[1] >= 100) / len(R); tau2 = sum((v - mu) ** 2 for v in d) / len(d) - noise
    K = round(2500 / tau2)
    for L in S.values():
        for x in L: x.append(round((x[2] - x[3]) * x[1] / (x[1] + K), 2))
        L.sort(key=lambda x: -x[4])
    out = {'patch': patch, 'dd': ddj['version'], 'date': str(datetime.date.fromtimestamp(os.path.getmtime(os.path.join(SRC, 'mm_aug.html')))), 'K': K, 'A': sorted(A.values(), key=lambda a: -a.get('w', 0)), 'C': sorted(C.values(), key=lambda c: c['n']), 'S': S}
    # 자체 검사
    assert tau2 > 0 and worst < .5, (tau2, worst)
    T = ' '.join(a['t'] + a['tj'] for a in A.values())
    assert not re.search('[가-힣]', ''.join(a['nj'] + a['tj'] for a in A.values()) + ''.join(c['nj'] for c in C.values())), '일본어에 한글'
    assert not re.search(r'@|\{\{|�|%i:|<(?!/?s\b)', T), '효과문에 덜 풀린 칸'
    assert all(len(re.sub(r'<[^>]+>', '', a[k])) >= 10 for a in A.values() for k in ('t', 'tj')), '빈 효과'
    assert all(a[k].count('<s ') == a[k].count('</s>') for a in A.values() for k in ('t', 'tj')), '태그 짝'
    assert len(C) == len(dd) >= 173 and all(len(L) > 30 for L in S.values()) and not unknown, (len(C), unknown)
    assert all(len(c['sp']) == 5 and all(map(all, c['sp'])) for c in C.values()), '챔피언 스킬 5개가 아니거나 빈 칸'
    P = [s for c in C.values() for s in c['sp']]
    assert not re.search(r'[<>{}@�]|%\w*:', ' '.join(x for s in P for x in s)) and not re.search('[가-힣]', ''.join(s[1] + s[4] for s in P)), '스킬 설명에 덜 풀린 칸 또는 일본어에 한글'
    listed = {int(x) for x in re.findall(r'\[\[(\d+)\]\]', tab)}
    hidden = {int(x) for x in re.findall(r'\[\[(\d+)\]\]\|[^|]+(?:\|—){5}\|', tab)}   # 사이트가 승률을 숨긴 줄(값이 전부 —)
    lost = {i for i in listed if 'w' not in A.get(i, {})} - hidden
    assert len(listed) >= 200 and len(hidden) <= 3 and not lost, f'승률표 누락: 전체 {len(listed)}, 숨김 {hidden}, 못 읽음 {lost}'
    for a in A.values():  # 전체 표본 수 = 챔피언별 합과 맞아야 함
        n = sum(x[1] for L in S.values() for x in L if x[0] == a['i']); a['_n'] = n
    off = [(a['n'], a.get('g'), a['_n']) for a in A.values() if a.get('g') and abs(a['g'] - a['_n']) > max(5, a['g'] * .02)]
    for a in A.values(): del a['_n']
    json.dump(out, open(os.path.join(HERE, 'data.json'), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    print('증강', len(A), {n: sum(a['r'] == r for a in A.values()) for r, n in enumerate(('실버', '골드', '프리즘'))}, '| 승률 있음', got, '| 승률 없음', [a['n'] for a in A.values() if 'w' not in a])
    print('뺀 것', skipped); print('챔피언', len(C), '조합', sum(map(len, S.values())), '100판 이상', len(R), '| 보정 K', K, 'tau', round(tau2 ** .5, 2), '평균차', round(mu, 2))
    print('표본 합 불일치', len(off), off[:5]); print('data.json', os.path.getsize(os.path.join(HERE, 'data.json')) // 1024, 'KB')

if __name__ == '__main__': main()
