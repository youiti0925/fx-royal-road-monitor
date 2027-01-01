"""実験。観測専用 / READY通知不可 / 売買未使用。手順 RH2: 数えた後の道具の下げいこ用。場所を引数で受け取る時の共通の決まり。
  --作り物置き場 DIR   DIR はリポジトリの外だけ。読む結果の表は 1 行目が「# にせの結果」の物だけ。書くのも DIR の中だけ。
本物の場所の読み書きと門は、この引数が無い時のまま(ここでは何もゆるめない)。組の名前もここで 1 つにそろえる。"""
import gzip
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OPT, MARK = "--作り物置き場", "# にせの結果"
MAIN_NAME = "主(1,693)"                                            # 数える数の正
BESIDE = {"主+重ね": "主+重ね(横に並べる物)", "三角だけの主": "三角だけの主(横に並べる物)"}
BANNER = "########## 作り物(下げいこ)。本物の結果ではない ##########"


def inside_repo(p):
    p = Path(p).resolve(); return p == ROOT or ROOT in p.parents


def place(argv):
    """argv から --作り物置き場 DIR を抜く。-> (DIR か None, 残りの argv)"""
    if OPT not in argv: return None, list(argv)
    i = argv.index(OPT); rest = list(argv[:i]) + list(argv[i + 2:])
    if i + 1 >= len(argv): sys.exit(f"止まる: {OPT} の後に場所が要る")
    if "--許し" in rest: sys.exit(f"止まる: {OPT} と --許し は一緒に使えない")
    d = Path(argv[i + 1]).resolve()
    if inside_repo(d): sys.exit("止まる: 作り物置き場はリポジトリの外だけ(作り物をリポジトリに書かない)")
    if not d.is_dir(): sys.exit(f"止まる: 置き場が無い {d}")
    print(BANNER, flush=True); return d, rest


def out(d, name):
    p = Path(d) / name
    if inside_repo(p): sys.exit(f"止まる: 書き先がリポジトリの中を指している {p.name}")
    return p


def read(d, name):
    """置き場の結果の表。1 行目が「# にせの結果」でなければ開かない。"""
    p = Path(d) / name
    if inside_repo(p): sys.exit(f"止まる: 作り物置き場からリポジトリの表は読まない {p.name}")
    with (gzip.open if p.name.endswith(".gz") else open)(p, "rt", encoding="utf-8") as f:
        if not f.readline().startswith(MARK): sys.exit(f"止まる: 1 行目が「{MARK}」でない(本物かもしれないので開かない) {p.name}")
    return pd.read_csv(p, dtype=str, keep_default_na=False, comment="#")
