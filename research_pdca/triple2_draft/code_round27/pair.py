"""round27: 通貨・打ち切り・条件外しの切り替え。環境変数 PAIR / METHOD / CUT。ほかより先に読む。
所有者に確認中(ほかの通貨を見てよいか)。数えるだけ。"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
PAIRS = ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
JA = {"USDJPY": "ドル円", "EURJPY": "ユーロ円", "EURUSD": "ユーロドル", "GBPUSD": "ポンドドル", "AUDUSD": "豪ドル米ドル"}
LABEL = "所有者に確認中(ほかの通貨を見てよいか)"
PAIR = os.environ.get("PAIR", "USDJPY")
assert PAIR in PAIRS
JPY = PAIR.endswith("JPY")
PIP = 0.01 if JPY else 0.0001        # 1 pip の値段
SCALE = 100 if JPY else 10000        # 値段の差 -> pips(掛け算。ドル円は元のコードの *100 と同じ)
DEC = 3 if JPY else 5                # 値段の小数の桁
CUT = os.environ.get("CUT") or None  # 打ち切り試験: この時刻(UTC)より前の1分足だけ読む
REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "data/ohlc/fxcm_m1"    # 読み込み時に日付で切る(2022-01-01 から 2025-07-01 の手前)
SCRATCH = Path("/tmp/claude-0/s/297670254253/scratchpad/r27")
METHOD = os.environ.get("METHOD", "x")
os.environ["TRIPLE2_CACHE"] = str(SCRATCH / "cache" / METHOD / (PAIR + ("_cut_" + CUT.replace(" ", "_").replace(":", "") if CUT else "")))
OFF = set()                          # 外す入りの条件(数の比べ用)。空 = 元の決まりのまま
