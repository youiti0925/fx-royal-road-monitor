"""round24: 通貨の切り替え。環境変数 PAIR。ほかの code_round24 のファイルより先に読む。"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
PAIRS = ("USDJPY", "EURJPY", "EURUSD", "GBPUSD", "AUDUSD")
JA = {"USDJPY": "ドル円", "EURJPY": "ユーロ円", "EURUSD": "ユーロドル", "GBPUSD": "ポンドドル", "AUDUSD": "豪ドル米ドル"}
PAIR = os.environ.get("PAIR", "USDJPY")
assert PAIR in PAIRS
JPY = PAIR.endswith("JPY")
PIP = 0.01 if JPY else 0.0001        # 1 pip の値段
DEC = 3 if JPY else 5                # 値段の小数の桁(丸め・絵の字)
EPS = PIP * 0.2                      # 絵の点検の一致の幅(前は 0.002 円)
BODY = PIP * 0.1                     # 絵のろうそくの胴の一番小さい高さ(前は 0.001 円)
LABEL = "所有者に確認中(ほかの通貨を見てよいか)"
REPO = Path(__file__).resolve().parents[3]
SCRATCH = "/tmp/claude-0/s/297670254253/scratchpad/r24"
DATA = Path(SCRATCH) / "data" / PAIR         # cut.py が作る、2025-07-01 より前だけの写し
OUT = REPO / "research_pdca/triple2_draft/round24"
os.environ["TRIPLE2_CACHE"] = f"{SCRATCH}/cache/{PAIR}"
