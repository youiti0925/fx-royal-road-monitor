"""実験・観測専用。手順FR2: 理由の文(答えは変えない)。K36 の帯が無い ×、K20 の ×、増えた4行の K17・K18。勝ち負けは読まない。
python3 -B code/step_fr2_words.py k36 秒 | table"""
import gzip, importlib.util, pickle, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]; TAB = H / "tables"; S = Path("/tmp/claude-0/s/297670254253/scratchpad"); W = S / "fr/k36.pkl"
def L(n, f):
    s = importlib.util.spec_from_file_location(n, H / "code" / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
import pandas as pd
def rd(f): return pd.read_csv(TAB / f, comment="#", dtype=str, keep_default_na=False)
NEW = ("R0625", "R2410", "R2444", "X5027")
WHY = dict(ア="両端の点の間で、足の終値が線を少し(普段の足の幅の0.3本分未満)越えている", イ="両端の点の間で触れた回数が2回に足りない(触れと触れは4本以上あける決め。この決めを外せば幅の中の山谷は2個以上)",
           両方="終値が線を少し(0.3本分未満)越え、触れも2回に足りない", 端の後="後ろの端の点より後で、終値が線を少し(0.3本分未満)越えた")


def k36_rows():
    x = rd("step_ea_k36.csv.gz"); return x[(x.K36_turn == "×") & (x.band_tf == "")]


def k36(sec):
    t0 = time.time(); K = L("fr2k", "step_cx2_k36.py"); AU = K.AU; np = K.np
    done = pickle.loads(W.read_bytes()) if W.exists() else {}; m1, _c, d = L("fr2cy", "step_cy_build.py").A.load()
    for r in k36_rows().itertuples():
        if r.id in done: continue
        if time.time() - t0 > sec: break
        T = np.datetime64(r.入る時刻_utc[:16], "ns"); sg = 1 if r.向き == "買い" else -1
        new, Ls, rp = AU.A.read_all(d, T, sg)[0:3]; assert rp is None, (r.id, "帯がある")
        now = float(d.arr["M5"][3][d.n_at("M5", T) - 1])
        done[r.id] = (r.向き, now, [(s["tf"], float(s["lo"]), float(s["hi"])) for s in Ls], None)
    W.parent.mkdir(parents=True, exist_ok=True); W.write_bytes(pickle.dumps(done)); print(len(done), "/", len(k36_rows()))


def k36_text(v):
    side, now, Ls, _a = v
    if not Ls: return f"帯が無い: 今の値段(入る時刻の5分足の終値){now:.3f} から4時間足の普段の幅1本分以内に、過去の山谷の帯(4時間足は直近60本、1時間足は直近240本)が1つも無い"
    word = "下(支えになる側)" if side == "買い" else "上(抑えになる側)"
    near = min(Ls, key=lambda s: max(s[1] - now, now - s[2], 0)); tf = dict(H4="4時間足", H1="1時間足")[near[0]]
    return (f"帯が無い: {side}は、今の値段(入る時刻の5分足の終値){now:.3f} の{word}か値段を含む帯が要る。近くの帯 {len(Ls)} 本はどれも反対側だけ"
            f"(一番近いのは {tf} {near[1]:.3f}〜{near[2]:.3f})")


def table():
    out = []
    done = pickle.loads(W.read_bytes()); assert len(done) == len(k36_rows())
    out += [dict(id=i, 項目="K36", 理由=k36_text(done[i])) for i in k36_rows().id]
    for f in ("step_dq2_k20.csv.gz", "step_dq2_k20_tri.csv.gz"):
        for r in rd(f).to_dict("records"):
            if r["K20_need"] != "×": continue
            tf = dict(M5="5分足", M15="15分足", H1="1時間足", H4="4時間足", D="日足")[r["線の足"]]
            t = (f"引けるのに決まりで消した線が、入る値段のそばでまだ抜けていない: {tf}の線 {r['端1_t'].replace('T', ' ')}(UTC) {float(r['端1']):.3f} → {r['端2_t'].replace('T', ' ')} {float(r['端2']):.3f}、"
                 f"今の線の値段 {float(r['今の値段']):.3f}。触れ{r['触れ']}回・幅の中の山谷{r['幅の中の山谷']}個、両端の間の割れの深さ{r['割れの深さ']}本分。消えた訳: {WHY[r['理由']]}。そういう線は{r['本数']}本")
            if f.endswith("tri.csv.gz") or r["形"] != "c_cf": out.append(dict(id=r["id"], 項目="K20", 理由=t))
    ck = pickle.loads((S / "add4/full/ck.pkl").read_bytes()); fa = rd("step_fa2_add4.csv.gz").set_index("id")
    for i in NEW:
        for k in ("K17", "K18"):
            assert fa.at[i, f"{k}_new"] == ck[i]["A"][k], (i, k)
            out.append(dict(id=i, 項目=k, 理由=ck[i]["WY"][k]))
    X = pd.DataFrame(out); assert not X.duplicated(["id", "項目"]).any() and (X.理由 != "").all()
    head = "# 実験・観測専用 / 売買未使用。手順FR2。理由の文だけ(答えは変えていない)。作り方 code/step_fr2_words.py。勝ち負けは無い。\n"
    (TAB / "step_fr2_words.csv.gz").write_bytes(gzip.compress((head + X.to_csv(index=False)).encode(), mtime=0))
    M = rd("step_dw7_main.csv.gz"); main = set(M.id[M.組_合わせ == "主"])
    print(X.項目.value_counts().to_dict(), "主", X[X.id.isin(main)].項目.value_counts().to_dict())
    print("K36 帯0本", sum(not v[2] for v in done.values()), "反対側だけ", sum(bool(v[2]) for v in done.values()))
    for k in ("K36", "K20", "K17"): print(X[X.項目 == k].head(1).to_dict("records"))


if __name__ == "__main__":
    if sys.argv[1] == "k36": k36(float(sys.argv[2]))
    else: table()
