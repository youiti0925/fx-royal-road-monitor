"""実験。観測専用 / READY通知不可 / 売買未使用。手順BG: 金融庁の大臣会見ページ(元の official_remarks/code/fsa_fetch.py と同じ URL の形)。
出典: 金融庁ウェブサイト(https://www.fsa.go.jp/common/conference/minister/)を加工して作成。
集めていない期間の毎日 -1 を試し、あれば次の番号。財務省の目次に会見がある日は -1 が無くても -2 も試す。1回の実行は約55秒で止まる(続きから)。
404 は「この URL には無い」だけで、「会見が無かった」ではない。"""
import datetime as dt
import sys
import time
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import step_bg_fetch as F
import step_bg_collect as C

SPANS = (("2022-02-11", "2022-08-31"), ("2023-03-01", "2024-01-31"))


def url(d, n):
    return f"https://www.fsa.go.jp/common/conference/minister/{d.year}{'b' if d.month > 6 else 'a'}/{d:%Y%m%d}-{n}.html"


def days():
    for a, b in SPANS:
        d = dt.date.fromisoformat(a)
        while d <= dt.date.fromisoformat(b):
            yield d
            d += dt.timedelta(1)


def main():
    end = time.time() + 55
    mof = {x[0] for x in C.mof_list()}
    for k, d in enumerate(days()):
        for n in (1, 2, 3, 4):
            if time.time() > end:
                print("続き", d); return
            _c, p = F.get(url(d, n))
            if p is None:
                if _c not in ("404", "410"):
                    print("ERR", _c, url(d, n)); return
                if n == 1 and str(d) in mof:
                    continue
                break
    print("DONE")


if __name__ == "__main__":
    main()
