"""実験。観測専用 / READY通知不可 / 売買未使用。手順BG 2回目の絵 BG_07〜12: 1回目から答えが変わった行だけ。
出典: 金融庁ウェブサイト(https://www.fsa.go.jp/common/conference/minister/)を加工して作成。
python3 -B step_bg2_pics.py [BG_07 ...]"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]


def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


P = _load("bg2_p", HERE / "code/step_bg_pics.py")
T2 = _load("bg2_t2", HERE / "code/step_bg2_table.py")
np, pd = P.np, P.pd


def choose(R):
    rng = np.random.default_rng(20270104); got = []
    T = pd.to_datetime(R.time_utc)
    ann = np.flatnonzero((R.K05_announced != R.K05_2y).values)
    ann = ann[np.argsort(T.values[ann])]
    got.append(("K05_announced ○→×(早い方)", int(rng.choice(ann[: len(ann) // 2]))))
    got.append(("K05_announced ○→×(遅い方)", int(rng.choice(ann[len(ann) // 2:]))))
    near = R.remarks_near
    for lab, m in (("K02 ×→○(2022年の穴が埋まった)", (R.K02_bg1 == "×") & (R.K02_2y == "○") & near),
                   ("K02 分からない→○(大臣会見の時刻が分かった)", (R.K02_bg1 == "分からない") & (R.K02_2y == "○") & (R.time_utc >= "2023-03-31") & near),
                   ("K05 分からない→○・憂慮の列は×", (R.K05_bg1 == "分からない") & (R.K05_2y == "○") & (R.K05_2y_yuryo == "×")),
                   ("K02 ×→分からない(時刻不明の発言あり)", (R.K02_bg1 == "×") & (R.K02_2y == "分からない"))):
        for i in rng.permutation(np.flatnonzero(m.values)):
            if all(abs(T[i] - T[j]) >= 24 * P.H for _l, j in got):
                got.append((lab, int(i))); break
        else:
            print("該当なし", lab)
    return got


def main():
    R = pd.read_csv(P.TAB / "step_bg2_table.csv.gz", comment="#", keep_default_na=False)
    r, w, _e, _iv, _ann = T2.new_data()
    mof = r[(r.org == "MOF") & r.start.notna()].start.sort_values().values
    T = pd.to_datetime(R.time_utc).values
    i = np.searchsorted(mof, T, side="right") - 1
    R["remarks_near"] = (i >= 0) & ((T - mof[np.maximum(i, 0)]) <= np.timedelta64(12, "h"))     # 絵に大臣会見の線が出る行
    P.main(R=R, data=(r, w), chooser=choose, start=6, keyfile="step_bg2_key.csv")


if __name__ == "__main__":
    main()
