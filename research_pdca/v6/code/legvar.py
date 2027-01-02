"""実験。観測専用 / READY通知不可 / 売買未使用。参考の別案(数えるだけ。v6 の決まりは変えない):
波を探す本数(upper_fix の leg_bars=500)を変えた時の残り方。結果は計算しない。
python -B legvar.py N A B DIR"""
import sys
sys.dont_write_bytecode = True
import v6                                                  # noqa: E402

N = int(sys.argv[1])
v6.v4.upper.ASSUME["leg_bars"] = N
v6.scenes_month = lambda c, m: []
v6.main(["scan", sys.argv[2], sys.argv[3], sys.argv[4]])
