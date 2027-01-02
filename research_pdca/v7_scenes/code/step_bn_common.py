"""実験。観測専用 / READY通知不可 / 売買未使用。手順 BN: 数える道具が同じ式・同じ言葉を使うための小さい置き場。
ここは値動きの表も結果の表も読まない(渡された列だけで計算する)。
 breakeven(z)  K65: 勝率の横に並べる損益分岐。step_ed_report と、勝率を出すほかの道具が同じ物を使う。
 K66_NOTE      K66: 「70% までの差」の横に出す文(所有者の言葉はそのまま)。
 tf_flows(s)   K12: step_ck_items3 の K08_理由 から、日足と 4 時間足の流れ(step_bh_table の k08_d_flow・k08_h4_flow と同じ読み)。
 ENTRY_NAME    K43: 形 -> 入る形。
 check_counted(tab)  数えた後の道具の入口: 数えた時の指紋と違う表・同じ回 2 行なら止まる。"""
import csv
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

COUNTED = ("ROYAL1_TRADES.csv.gz", "step_dw7_main.csv.gz", "step_ck_items3.csv.gz")      # royal_count が指紋を書く表のうち、後の道具が読む 3 つ

K66_NOTE = ("所有者の言葉(M133):「損益分岐70%になるまでやり続けろ」。"  # K66
            "70% の意味は所有者に確かめていない。勝率の目安として横に書くだけ。")
ENTRY_NAME = {"e2": "戻りを待つ(retest)", "c_cf": "抜けを確かめて入る(breakout)"}  # K43
_FLOW = re.compile(r"日足は流れ(上|下|様子見)・.*?流れ(上|下|様子見)・")        # 2 つ目の「流れ」が 4 時間足


def breakeven(z):  # K65
    """勝率の横に並べる 2 つ(終わった回で)。勝ちか負けが 0 回なら、実際の損益分岐は出さない。
    z = 列 R・pips。列 入る値段・損切り・利確 があれば、先に決めた幅の方も出す。
    損益分岐の勝率 = 負けの平均の損 ÷(勝ちの平均の得 + 負けの平均の損)。R で。
    先に決めた幅の損益分岐 = 1 回ごとの 1 ÷(1 + 利確の幅 ÷ 損切りの幅)の平均。幅の列が無い表では出さない。"""
    # K65
    won, lost = z.R[z.pips > 0], z.R[z.pips < 0]
    real = float(-lost.mean() / (won.mean() - lost.mean())) if len(won) and len(lost) else None
    plan = None
    if len(z) and {"入る値段", "損切り", "利確"} <= set(z.columns):
        stop, take = (z["入る値段"] - z["損切り"]).abs(), (z["利確"] - z["入る値段"]).abs()
        plan = float((1 / (1 + take / stop)).mean())
    return {"損益分岐の勝率": real, "先に決めた幅の損益分岐": plan}


def tf_flows(reason):
    """-> (日足の流れ, 4時間足の流れ)。読めなければ None。"""
    m = _FLOW.search(str(reason))
    return (m.group(1), m.group(2)) if m else None


def tf_split(flows):
    """食い違う = 片方が上で片方が下。様子見は食い違いに数えない。"""
    return "食い違う" if set(flows) == {"上", "下"} else "食い違わない"


def check_counted(tab):
    """数えた後の道具の入口(本物)で呼ぶ。数えた時に royal_count が ROYAL1_RESULT.json に書いた指紋と、今の表が同じで、同じ回が 2 行ないこと。
    違えば止まる(数えた後に表を作り直した・取り違えた時に、黙って読まない)。"""
    tab = Path(tab); result = tab / "ROYAL1_RESULT.json"
    if not result.exists(): sys.exit("止まる: 王道をまだ 1 回数えていない(ROYAL1_RESULT.json が無い)")
    try: want = dict(json.loads(result.read_text(encoding="utf-8"))["指紋"])
    except (ValueError, KeyError, TypeError): sys.exit("止まる: ROYAL1_RESULT.json に指紋が無い")
    for name in COUNTED:
        p = tab / name
        if not p.exists() or want.get(name) != hashlib.sha256(p.read_bytes()).hexdigest(): sys.exit(f"止まる: 数えた時と指紋が違う {name}")
    with gzip.open(tab / COUNTED[0], "rt", encoding="utf-8") as f:
        ids = [r["id"] for r in csv.DictReader(line for line in f if not line.startswith("#"))]
    if len(ids) != len(set(ids)): sys.exit(f"止まる: {COUNTED[0]} に同じ回が 2 行ある")


def mark_counted(tab):
    """試し専用: 作り物の置き場に、数えた時の指紋の形だけを書く。本物の tables/ には書かない。"""
    tab = Path(tab).resolve()
    if tab == (Path(__file__).resolve().parents[1] / "tables"): sys.exit("止まる: 本物の tables/ には書かない")
    for name in COUNTED:
        if not (tab / name).exists(): (tab / name).write_bytes(gzip.compress(b"id\n", mtime=0))
    (tab / "ROYAL1_RESULT.json").write_text(json.dumps({"指紋": {n: hashlib.sha256((tab / n).read_bytes()).hexdigest() for n in COUNTED}}), encoding="utf-8")
