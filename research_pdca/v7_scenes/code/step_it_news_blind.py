# 文だけで作り直す: K02 K03 K05 の ○× (items_text_news.csv の「文」の列だけから)。勝ち負け・値動きは使わない。
import csv, gzip, io, collections
from datetime import datetime, date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

R = Path(__file__).resolve().parents[2]
T_ = R / 'v7_scenes/tables'
UTC, NY, JP, CE = (ZoneInfo(z) for z in ('UTC', 'America/New_York', 'Asia/Tokyo', 'Europe/Berlin'))
H = timedelta(hours=1)
LAST20 = set('X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256'.split())


def rd(p):
    op = gzip.open if str(p).endswith('.gz') else open
    with op(p, 'rt', encoding='utf-8-sig', newline='') as f:
        s = f.read()
    while s.startswith('#'):
        s = s.split('\n', 1)[1]
    return list(csv.DictReader(io.StringIO(s, newline='')))


def utc(s):
    try:
        return datetime.strptime(s.strip()[:16], '%Y-%m-%d %H:%M').replace(tzinfo=UTC)
    except ValueError:
        return None


def loc(d, t, z):
    return datetime.strptime(d + ' ' + t.strip(), '%Y-%m-%d %H:%M').replace(tzinfo=z).astimezone(UTC)


def day(s):
    return date.fromisoformat(s)


LO, HI = date(2022, 2, 11), date(2024, 1, 31)
cal = [x for x in rd(R / 'funda_data/data/k02_k03_events.csv') if x['group'] == 'named_in_K02']
cal_min = min(utc(x['event_utc']) for x in cal)
cal_max = max(utc(x['event_utc']) for x in cal)
fomc = rd(T_ / 'step_cx2a_fomc_times.csv')
fomc_ab = {x['date_local']: (loc(x['date_local'], x['time_local'], NY), loc(x['date_local'], x['time_end_local'], NY)) for x in fomc}
cover = rd(T_ / 'step_bg2_coverage.csv')
gaps = [(day(x['from']), day(x['to'])) for x in cover if x['org'] == 'MOF' and x['state'] == '集めていない']

rem = rd(R / 'official_remarks/data/remarks.csv') + rd(T_ / 'step_bg2_remarks.csv')
for x in rem:
    x['a'] = utc(x['datetime_utc'])
    x['b'] = None if x['a'] is None else (utc(x['datetime_end_utc']) or x['a'] + H)
by_id = {x['event_id']: x for x in rem}

# K02 用だけ: 時刻不明の FOMC 会見を埋める
k02rem = []
for x in rem:
    a = x['a']
    if a is None and x['org'] == 'FED' and 'FOMC press conference' in x['title'] and x['date_local'] in fomc_ab:
        a = fomc_ab[x['date_local']][0]
    k02rem.append((x, a))
unk = [x for x, a in k02rem if a is None]

words = rd(R / 'official_remarks/data/fx_words.csv') + rd(T_ / 'step_bg2_fx_words.csv')
words = [w for w in words if w['quote_ja'].strip()]
STRONG = ('断固', 'スタンバイ', '最後の警告', '退避勧告')
strong_ids = sorted({w['event_id'] for w in words if any(k in w['quote_ja'] for k in STRONG)})
strong = [by_id[i] for i in strong_ids]
ann = [by_id[i] for i in sorted({x['event_id'] for x in rd(T_ / 'step_bg2_announced.csv')})]


def hits_unknown(x, T):
    d = datetime.strptime(x['date_local'], '%Y-%m-%d').replace(tzinfo=UTC)
    t = x['time_local'].strip()
    if ':' in t:
        h, m = t.split(':')[:2]
        t0 = t1 = d + timedelta(hours=int(h), minutes=int(m[:2]))
    else:
        t0, t1 = d, d + 24 * H
    return t0 - 14 * H <= T and t1 + 13 * H >= T - 24 * H


def in_gap(ds):
    return any(a <= d <= b for d in ds for a, b in gaps)


def k02(T):
    ds = [(T + s * H).astimezone(z).date() for s in (-1, 1) for z in (NY, JP)]
    if any(d < LO or d > HI for d in ds):
        return '×', '(a) 期間の外 ' + str(ds)
    if cal_min > T - H or cal_max < T + H:
        return '×', '(b) 予定表の端'
    if in_gap(ds):
        return '×', '(c) 大臣会見を集めていない'
    fed, boj = T.astimezone(NY).date(), T.astimezone(JP).date()
    mof = {(T - 12 * H).date(), T.date(), (T + 14 * H).date()}
    hit = []
    for x in unk:
        d = day(x['date_local'])
        if (x['org'] == 'FED' and d == fed) or (x['org'] == 'BOJ' and d == boj) or (x['org'] == 'MOF' and d in mof):
            hit.append(x['event_id'])
    if hit:
        return '分からない', '時刻不明 ' + ' '.join(hit)
    return '○', ''


# K03 の止める時間
stops = []
for x in cal:
    d = day(x['date_local'])
    if not date(2022, 2, 1) <= d <= date(2024, 2, 1):
        continue
    e = utc(x['event_utc'])
    stops.append((e, e, x['type'] + ' ' + x['date_local']))
    if x['type'] == 'BOJ':
        c = loc(x['date_local'], '15:30', JP)
        stops.append((c, c, '日銀会見 ' + x['date_local']))
    if x['type'] == 'ECB':
        c = loc(x['date_local'], '14:30' if d < date(2022, 7, 1) else '14:45', CE)
        stops.append((c, c, 'ECB会見 ' + x['date_local']))
for k, (a, b) in fomc_ab.items():
    stops.append((a, b, 'FOMC会見 ' + k))
for x in rd(R / 'news_surprise/data/events.csv'):
    if x['kind'] in ('ISMm', 'ISMs'):
        c = loc(x['date'], x['ny_time'], NY)
        stops.append((c, c, x['kind'] + ' ' + x['date']))
stops = sorted(set(stops))


def k03(T):
    hit = [f'{n} a={a:%m-%d %H:%M} b={b:%H:%M}' for a, b, n in stops if a - H <= T <= b + H]
    return ('×', '; '.join(hit)) if hit else ('○', '')


def k05(T, side, price):
    if side == '売り':
        return '○', '売り'
    h = [x['event_id'] for x in ann if x['a'] is not None and T - 24 * H <= x['b'] <= T]
    if h:
        return '×', '介入した会見 ' + ' '.join(h)
    h = [x['event_id'] for x in ann if x['a'] is None and hits_unknown(x, T)]
    if h:
        return '分からない', '時刻不明の介入した会見 ' + ' '.join(h)
    h = [x['event_id'] for x in strong if x['a'] is not None and T - 24 * H <= x['b'] <= T]
    if h or price >= 158.0:
        return '×', f'強い言葉 {" ".join(h)} 値段 {price}'
    h = [x['event_id'] for x in strong if x['a'] is None and hits_unknown(x, T)]
    if h:
        return '分からない', '時刻不明の強い言葉 ' + ' '.join(h)
    ds = [(T - 24 * H).astimezone(JP).date(), T.astimezone(JP).date()]
    if any(d < LO or d > HI for d in ds) or in_gap(ds):
        return '分からない', '記録の期間の外'
    return '○', ''


scenes = rd(T_ / 'step_dw7_main.csv.gz')
out, n = [], 0
for s in scenes:
    if s['id'].removesuffix('_cf') in LAST20:
        continue
    n += 1
    T = utc(s['入る時刻_utc'].replace('T', ' '))
    for name, (a, why) in (('K02', k02(T)), ('K03', k03(T)), ('K05', k05(T, s['向き'], float(s['入る値段'])))):
        out.append((s['id'], name, a, why))
with open(T_ / 'step_it_news_blind.csv.gz', 'wb') as f, gzip.GzipFile(fileobj=f, mode='wb', mtime=0) as g:
    w = io.TextIOWrapper(g, encoding='utf-8', newline='')
    c = csv.writer(w)
    c.writerow(['id', '項目', '答え', '理由の数字'])
    c.writerows(out)
    w.flush()
print('場面', len(scenes), '除いた', len(scenes) - n, '行', len(out))
print(sorted(collections.Counter((r[1], r[2]) for r in out).items()))
print('強い言葉の会見', [(x['event_id'], str(x['b']), x['time_local']) for x in strong])
print('予定表', cal_min, cal_max, 'stops', len(stops))
