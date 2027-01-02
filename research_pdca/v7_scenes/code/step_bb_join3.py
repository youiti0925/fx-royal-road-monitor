"""BB の照らし 3: TABLE_SOURCES.csv の書き方だけを頼りに、つないだ表を元の表から作り直して 1 マスずつ比べる。
つなぐプログラムは読まない・呼ばない。勝ち負けは読まない・計算しない。
使い方: python3 -B step_bb_join3.py [つないだ表] [--break 列名]  違いがあれば終了コード 1。
理由の列は TABLE_SOURCES.csv に書いていないので、答えの列と同じ元の表の「項目名_理由」と比べる(この決めは BB)。
"""
import csv, hashlib, os, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SC = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(SC))
args = sys.argv[1:]
brk = None
if '--break' in args:
    k = args.index('--break'); brk = args[k + 1]; del args[k:k + 2]
path = args[0] if args else os.path.join(SC, 'tables', 'step_ck_items3.csv.gz')


def read(p):
    return pd.read_csv(p, comment='#', dtype=str, keep_default_na=False)


J = read(path).set_index('id', drop=False)
assert J.index.is_unique
R = list(csv.DictReader(open(os.path.join(SC, 'TABLE_SOURCES.csv'), encoding='utf-8-sig')))
S, bad_sha = {}, []
for r in R:
    s = r['source']
    if not s or ';' in r['key']:
        continue
    if s not in S:
        f = os.path.join(ROOT, s)
        h = hashlib.sha256(open(f, 'rb').read()).hexdigest()
        if not h.startswith(r['sha256']):
            bad_sha.append(s)
        S[s] = read(f)
        assert S[s]['id'].is_unique or 'rh3_tri4' in s or 'fs8_names' in s, s
        if S[s]['id'].is_unique:
            S[s] = S[s].set_index('id', drop=False)
if brk:
    i = J.index[7]
    J.loc[i, brk] = J.loc[i, brk] + '壊'

shape = J['形']
cover = {}
out = []   # (id, column, joined, source value, source)


def cmp(col, ids, src, scol):
    t = S[src]
    miss = ids.difference(t.index)
    for i in miss:
        out.append((i, col, J.at[i, col], '(元の表に行が無い)', src))
    ids = ids.difference(miss)
    a, b = J.loc[ids, col], t.loc[ids, scol]
    for i in ids[(a.values != b.values)]:
        out.append((i, col, a[i], b[i], src))


items = []
LONG, long_cols = {}, set()
for r in R:
    c = r['column']
    if c.startswith('入力:') or not r['source']:
        continue
    if ';' in r['key']:                         # 長い形(id と項目の組で 1 行)
        f = os.path.join(ROOT, r['source'])
        if not hashlib.sha256(open(f, 'rb').read()).hexdigest().startswith(r['sha256']):
            bad_sha.append(r['source'])
        if r['source'] not in LONG:
            LONG[r['source']] = read(f)
        k, v = r['key'].split(';')[1].split('=')
        t = LONG[r['source']]; t = t[t[k] == v].set_index('id')[r['source_column']]
        assert t.index.is_unique and not len(J.index.difference(t.index)), c
        a = J[c]; b = t.loc[J.index]
        for i in J.index[a.values != b.values]:
            out.append((i, c, a[i], b[i], r['source']))
        long_cols.add(c)
        continue
    assert r['key'] == 'id'
    w = r['where'].split('=', 1)[1]
    ids = J.index[shape == w]
    cover.setdefault(c, set()).add(w)
    cmp(c, ids, r['source'], r['source_column'])
    items.append((c, w, ids, r['source'], r['source_column']))
print('長い形の出どころで照らした理由の列', len(long_cols))
assert all(v == set(shape) for v in cover.values()), 'TABLE_SOURCES に書いていない形がある'

import re
K = [c for c in cover if re.fullmatch(r'K\d\d', c)]
# 理由の列
reason_cols = [c for c in J.columns if c.endswith('_理由') or c.endswith('_内訳')]
unused = {r['column'] for r in R if not r['source'] and r['one_answer_reason'].startswith('使わない')}
print('使わないと書いてある理由・内訳の列', len(unused), '/ 出どころも「使わない」も無い列', [c for c in reason_cols if c not in unused and c not in long_cols])
nosrc = {}
done = 0
for c, w, ids, src, scol in items:
    for suf in ('_理由', '_内訳'):
        rc = c + suf
        if rc not in J.columns or rc in long_cols or rc in unused:
            continue
        if rc in S[src].columns:
            cmp(rc, ids, src, rc); done += 1
        else:
            nosrc.setdefault((rc, src), []).append(w)
# 元の表に同じ名前が無い理由の列は、どの元の表のどの列と全マス同じかを探して出す(出どころの記録が無い所)
guess = {}
for (rc, src), ws in nosrc.items():
    for w in ws:
        ids = J.index[shape == w]
        a = J.loc[ids, rc].values
        hit = None
        for s, t in S.items():
            if t.index.name != 'id' or len(ids.difference(t.index)):
                continue
            for x in t.columns:
                if x.startswith(rc.rsplit('_', 1)[0]) and x.endswith(rc.rsplit('_', 1)[1]) or x == rc:
                    if (t.loc[ids, x].values == a).all():
                        hit = (os.path.basename(s), x); break
            if hit:
                break
        guess.setdefault((rc, hit, int((a != '').sum()) > 0), []).append(w)

print('sha256 の違い', bad_sha)
print('行', len(J), '45 項目の答えの列', len(K), 'TABLE_SOURCES の列', len(cover), 'x 形', len(items))
print('理由・内訳の列: 表に', len(reason_cols), '本。同じ元の表で照らした', done, '組')
for k, v in sorted(guess.items(), key=str):
    print('  出どころの記録なし', k[0], v, '全マス同じ列' if k[1] else '同じ列が見つからない', k[1] or '', '' if k[2] else '(空)')
never = [c for c in reason_cols if c not in unused | long_cols and not any(c in (x + '_理由', x + '_内訳') for x in cover)]
print('  項目の列が TABLE_SOURCES に無い理由の列', never)
print('違いのマス', len(out))
df = pd.DataFrame(out, columns=['id', 'column', 'joined', 'source_value', 'source'])
if len(df):
    print(df.groupby(['column', 'source']).size().to_string())
    df.to_csv(os.environ.get('BB_OUT', '/tmp/bb_join3_diff.csv'), index=False)
    print(df.head(5).to_string())
sys.exit(1 if out or bad_sha else 0)
