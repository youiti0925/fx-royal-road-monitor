"""実験。観測専用 / READY通知不可 / 売買未使用。手順BL の絵 8 枚(入る時刻までの足だけ。入った後の値動きは描かない)。見出しと入る所の文字は scripts/picture_gate.py。
python -B step_bl_pics.py 始め 終わり"""
import importlib.util
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
_sp = importlib.util.spec_from_file_location("v7blt2", HERE / "code/step_bl_table.py")
T = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(T)
_sp = importlib.util.spec_from_file_location("picture_gate_bl", HERE.parents[1] / "scripts/picture_gate.py")
picture_gate = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(picture_gate)
_sp = importlib.util.spec_from_file_location("v7blaw", HERE / "code/step_aw_pics.py")
AW = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(AW)
plt, np, pd, TAB, at = AW.plt, T.np, T.pd, T.TAB, T.at
OUT = HERE.parents[1] / "docs/research/v7_scenes/step_bl"
USED = TAB / "step_bl_used_for_pics.csv"
SEED = 20270111
J = np.timedelta64(9, "h")


def jst(t, f="%d %H:%M"):
    return pd.Timestamp(np.datetime64(t, "ns") + J).strftime(f)


def pick():
    R = T.read_tab("step_bl_tri.csv.gz"); Q = T.read_tab("step_bl_after.csv.gz"); q = R.merge(Q, on="id")
    q = q[(q.pre_broken == "×") & (q.c_after_apex == "×") & (q.c_break_key_first == q.id) & (q.c_status == "抜けた") & (q.c_stop_ok == "置ける")]
    groups = [("戻った", 3, q[(q.c_back_close == "○") & (q.c_other_before_apex == "×")]), ("戻らない", 3, q[(q.c_back_touch == "×") & (q.c_other_before_apex == "×")]),
              ("反対側も抜けた", 2, q[q.c_other_before_apex == "○"])]
    rs = np.random.RandomState(SEED); got = []; rows = []
    for name, k, g in groups:
        have = 0
        for i in rs.permutation(len(g)):
            y = g.iloc[i]; t = pd.Timestamp(y.c_break_t)
            if all(abs(t - u) > pd.Timedelta("24h") for u in got):
                got.append(t); have += 1; rows.append(dict(no=f"BL_{len(rows) + 1:02d}", id=y.id, group=name, tf=y.tf, name=y["name"], c_break_t=y.c_break_t))
            if have == k: break
    U = pd.DataFrame(rows)
    USED.write_text(f"# 手順BL の絵の行。乱数の種 {SEED}。線が交わる前に抜けた行から、24時間以上離して。group は入った後の事(絵には描いていない)。\n"); U.to_csv(USED, mode="a", index=False); print(U.to_string(index=False))


def candles(ax, o, h, l, c):
    for i in range(len(o)):
        col = "#0a8a3a" if c[i] >= o[i] else "#c22"
        ax.vlines(i, l[i], h[i], color=col, lw=.6); ax.add_patch(plt.Rectangle((i - .35, min(o[i], c[i])), .7, max(abs(c[i] - o[i]), 2e-4), color=col, lw=0))


def draw(d, m, y, g, no):
    U, Dn, tf = g["U"], g["Dn"], g["tf"]; end = d.end[tf]
    sg = 1 if y["c_side"] == "上" else -1; E = float(y["c_entry_px"]); stop = float(y["c_stop_px"])
    Te = np.datetime64(y["c_entry_t"], "ns"); left_t = min(np.datetime64(y["upper_a_t"], "ns"), np.datetime64(y["lower_a_t"], "ns"))
    fig = plt.figure(figsize=(18, 12))
    fig.text(.006, .993, f"実験・観測専用・入ってよいではない   {no}  {y['id']}  {y['tf']} の{y['name']}  見つけた {jst(y['found_t'], '%Y-%m-%d %H:%M')}(日本時間)  {'上' if sg > 0 else '下'}へ抜けた", fontsize=13, va="top")
    heads = []; labels = {}
    for e, ja in (("c", "終値で抜けた次の足で入る"), ("k", "線に触れた瞬間に入る")):
        if not y.get(e + "_entry_px") or y.get(e + "_stop_ok") != "置ける": heads.append((f"{ja}: 損切りが置けない", "#555")); continue
        s_ = 1 if (y["c_side"] if e == "c" else y["k_side"]) == "上" else -1; px, st = float(y[e + "_entry_px"]), float(y[e + "_stop_px"])
        for t in ("t7", "t10"):
            v = y[f"{e}_{t}_px"]
            if v == "": heads.append((f"{ja}・利確{t}: 利確が無い", "#555")); continue
            h = picture_gate.headline(s_, px, st, float(v)); heads.append((f"{ja}({'買い' if s_ > 0 else '売り'})・{t}: {h}", "#c00" if h.startswith("見送り") else "#0a6"))
            if t == "t7": labels[e] = picture_gate.entry_label(s_, px, st, float(v))
    for k, (txt, col) in enumerate(heads): fig.text(.006 + .5 * (k // 2), .970 - .020 * (k % 2), txt, fontsize=12, color=col, va="top")
    tps = [(float(y["c_t7_px"]), "t7", "#080", "--")] if y["c_t7_px"] else []
    if y["c_t10_px"] and y["c_t10_px"] != y["c_t7_px"]: tps.append((float(y["c_t10_px"]), "t10", "#086", ":"))
    for row, (ptf, rect) in enumerate((("M15", [.045, .50, .88, .41]), ("M5", [.045, .04, .88, .41]))):
        ax = fig.add_axes(rect); e_ = d.end[ptf]; O, H, L, C = d.arr[ptf]
        b = int(np.searchsorted(e_, Te, "right"))                    # 入る時刻までに終わった足だけ
        a = max(0, int(np.searchsorted(e_, left_t, "left")) - 12)
        a = max(a, b - (260 if ptf == "M15" else 220))
        candles(ax, O[a:b], H[a:b], L[a:b], C[a:b]); n = b - a; room = max(8, n // 10)
        xs = np.arange(0, n + room); tt = np.r_[e_[a:b], e_[b - 1] + np.arange(1, room + 1) * np.timedelta64(T.TFMIN[ptf], "m")]
        # 線: 型の足の番号に直して値段を出す(先は線を延ばしただけ)
        N = len(end); idx = np.array([int(np.searchsorted(end, t, "left")) if t <= end[-1] else N for t in tt], float)
        over = idx >= np.searchsorted(end, Te, "right"); base = int(np.searchsorted(end, e_[b - 1], "left"))
        idx[n:] = base + (xs[n:] - (n - 1)) * T.TFMIN[ptf] / T.TFMIN[tf]
        for ln, px_key, col, name in ((U, "upper", "#b8860b", "上の線"), (Dn, "lower", "#6a3d9a", "下の線")):
            sel = idx >= ln[0]; ax.plot(xs[sel], ln[1] + ln[3] * (idx[sel] - ln[0]), color=col, lw=1.6)
            for key in ("a", "b"):
                t = np.datetime64(y[f"{px_key}_{key}_t"], "ns")
                if t > e_[a]: ax.plot(int(np.searchsorted(e_[a:b], t, "left")), float(y[f"{px_key}_{key}_px"]), "o", mfc="none", mec=col, ms=10, mew=1.6)
            ax.text(xs[-1] + .5, ln[1] + ln[3] * (idx[-1] - ln[0]), name, color=col, fontsize=10, va="center")
        marks_px = [float(y[k_]) for k_ in ("c_entry_px", "k_entry_px") if y.get(k_)]      # 入る値段が枠から出ないように
        lo, hi = min([float(L[a:b].min())] + marks_px), max([float(H[a:b].max())] + marks_px); span = hi - lo
        ylo, yhi = min(lo, stop) - .08 * span, max(hi, stop) + .08 * span
        for v, t, col, ls in tps:
            if v - yhi < .35 * span and ylo - v < .35 * span: ylo, yhi = min(ylo, v - .04 * span), max(yhi, v + .04 * span)
        other = y["k_side"] != y["c_side"] and y.get("k_stop_ok") == "置ける"          # 触れた形が逆向きの時は、その損切りと利確も描く
        if other: ylo, yhi = min(ylo, float(y["k_stop_px"]) - .04 * span), max(yhi, float(y["k_stop_px"]) + .04 * span)
        ax.set_ylim(ylo, yhi)
        if other:
            for v, name in ((y["k_stop_px"], "触れた形の損切り"), (y["k_t7_px"], "触れた形の利確 t7")):
                if v == "": continue
                v = float(v)
                if ylo <= v <= yhi: ax.axhline(v, color="#c000c0", lw=1.0, ls="-."); ax.text(len(range(a, b)) * .35, v, f"{name} {v:.3f}", color="#c000c0", fontsize=10, va="bottom")
                else: ax.text(.25, .97 if v > yhi else .03, f"{name} {v:.3f}(枠の{'上' if v > yhi else '下'}の外)", transform=ax.transAxes, color="#c000c0", fontsize=10)
        for v, name, col, ls in [(stop, "損切り s6", "#d00", "--")] + [(v, "利確 " + t, col, ls) for v, t, col, ls in tps]:
            if ylo <= v <= yhi: ax.axhline(v, color=col, lw=1.1, ls=ls); ax.text(-.5, v, f"{name} {v:.3f}", color=col, fontsize=10, va="bottom")
            else: ax.text(.005, .97 if v > yhi else .03, f"{name} {v:.3f}(枠の{'上' if v > yhi else '下'}の外)", transform=ax.transAxes, color=col, fontsize=10)
        for e, mk, col, off in (("c", "^" if sg > 0 else "v", "#1a4fd0", 1), ("k", "D", "#c000c0", -1)):
            if e not in labels: continue
            t = np.datetime64(y[e + ("_entry_t" if e == "c" else "_t")], "ns"); x = int(np.searchsorted(e_[a:b], t, "right")); px = float(y[e + "_entry_px"])
            ax.plot(x, px, mk, color=col, ms=8, mfc="none", mew=1.7)
            ax.annotate(f"{'終値の形' if e == 'c' else '触れた形'}({'買い' if (y[e + '_side'] == '上') else '売り'}) {labels[e]} {px:.3f}", (x, px), xytext=(.62, (.93 if off > 0 else .84) if sg < 0 else (.07 if off > 0 else .16)), textcoords="axes fraction", fontsize=10.5, color=col,
                        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=col), arrowprops=dict(arrowstyle="->", color=col, lw=.8))
        ax.ticklabel_format(axis="y", useOffset=False, style="plain"); ax.set_xlim(-1, n + room + 6); step = max(1, n // 12)
        ax.set_xticks(range(0, n, step)); ax.set_xticklabels([jst(e_[a + i] - np.timedelta64(T.TFMIN[ptf], "m")) for i in range(0, n, step)], fontsize=9)
        ax.text(0, 1.01, f"{'15分足' if ptf == 'M15' else '5分足'}(入る時刻までに終わった足)。○=線を作った2点", transform=ax.transAxes, fontsize=10)
    OUT.mkdir(parents=True, exist_ok=True); p = OUT / f"{no}.png"; fig.savefig(p, dpi=75); plt.close(fig)
    if p.stat().st_size > 300_000:
        from PIL import Image
        Image.open(p).convert("RGB").quantize(128).save(p, optimize=True)
    assert p.stat().st_size <= 300_000; print(p.name, y["id"], p.stat().st_size)


def main(a, b):
    m1, c, d = T.A.load(); m = T.arrays(m1); R = T.read_tab("step_bl_tri.csv.gz").set_index("id", drop=False); tris = T.merged()
    order = sorted(tris.items(), key=lambda kv: (d.end[kv[0][0]][kv[1]["n_found"] - 1], kv[0]))
    for u in pd.read_csv(USED, comment="#", dtype=str).iloc[a - 1:b].itertuples(index=False):
        draw(d, m, R.loc[u.id].to_dict(), order[int(u.id[2:]) - 1][1], u.no)


if __name__ == "__main__":
    if sys.argv[1] == "pick": pick()
    else: main(int(sys.argv[1]), int(sys.argv[2]))
