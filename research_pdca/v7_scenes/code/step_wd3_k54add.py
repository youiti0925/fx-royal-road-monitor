"""実験。観測専用 / 売買未使用。手順WD3: 後で足した 4 行の K54 の損切りの元の山谷を、ほかの行と同じ部品(step_cv_build.stop_at = 5分足の山谷の 1pip 外)で出し直す。
勝ち負けは読まない。入る時刻より後の足は使わない。cwd=code で: python3 -B - < step_wd3_k54add.py"""
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
HERE = Path.cwd().parent
sp = importlib.util.spec_from_file_location("wd3_cv", HERE / "code/step_cv_build.py"); CV = importlib.util.module_from_spec(sp); sp.loader.exec_module(CV)
np, pd = CV.np, CV.pd
IDS = ["R0625", "R2410", "R2444", "X5027"]
m1, c, d = CV.A.load(); e2, S = CV.scenes()
M = CV.rd("step_dw7_main.csv.gz").set_index("id")
end = d.end["M5"]; rows = []
for i in IDS:
    x, G, B3 = S[i]; r = M.loc[i]; T = np.datetime64(r["入る時刻_utc"][:16], "ns"); assert str(T) < "2024-02"
    sg = 1 if r["向き"] == "買い" else -1; E, stop = float(r["入る値段"]), float(r["損切り"])
    s, px, sw, p = CV.stop_at(d, x, G, B3, T)
    n5 = d.n_at("M5", T); ext = (d.arr["M5"][2] if sg > 0 else d.arr["M5"][1])
    o = dict(id=i, 向き=r["向き"], 入る時刻_utc=r["入る時刻_utc"], 入る値段=E, 損切り=stop,
             同じ部品の山谷の時刻="" if p is None else str(end[p])[:16], 同じ部品の山谷="" if sw is None else sw, 同じ部品の損切り="" if px is None else px,
             同じ部品の損切りが正しい側="" if px is None else ("○" if sg * (E - px) > 1e-9 else "×"))
    # 今の損切りの元: 損切りの 1pip 内側の値段を持つ 5分足(入る時刻までに閉じた足)
    src = round(stop + sg * CV.PIP, 3)
    hit = [k for k in range(max(0, n5 - 100), n5) if abs(float(ext[k]) - src) < 5e-4]
    k = hit[-1] if hit else None
    local = np.asarray(CV.A3.V.V6H.local(d, "M5", sg < 0), int) if hasattr(CV.A3, "V") else None
    wing = None
    if k is not None:
        v = ext[:n5] * sg
        wing = [int(sum(v[k - j] > v[k] for j in (1, 2))), int(sum(v[k + j] > v[k] for j in (1, 2) if k + j < n5)), n5 - 1 - k]
    o.update(元の値段=src, 元の5分足="" if k is None else str(end[k])[:16], 左2本のうち内側の本数="" if wing is None else wing[0], 右2本のうち内側の本数="" if wing is None else wing[1],
             入るまでに閉じた右の本数="" if wing is None else wing[2], 元は確定した5分足の山谷="○" if wing and wing[0] == 2 and wing[1] == 2 else "×",
             損切りまでpips=round(abs(E - stop) * 100, 1), 元の外にある="○" if k is not None and sg * (src - stop) > 1e-9 else "×")
    # 元の足から入るまでに、損切りの値段まで来た足が無いか
    o["元の後に損切りの値段に触れた"] = "" if k is None else ("○" if any(sg * (float(ext[j]) - stop) <= 1e-9 for j in range(k + 1, n5)) else "×")
    rows.append(o)
t = pd.DataFrame(rows)
(HERE / "tables/step_wd3_k54add.csv").write_text("# 実験・観測専用。勝ち負けは読んでいない。手順WD3。K54 の 4 行の損切りの元。作り方 code/step_wd3_k54add.py\n" + t.to_csv(index=False), encoding="utf-8")
print(t.T.to_string())
