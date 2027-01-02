"""実験。観測専用 / READY通知不可 / 売買未使用。手順FR4 の数え直し。勝ち負けは読まない。
step_fj_cover.py の読み方(見た記録 LOOK_* → 項目・場面・見た時の答え)をそのまま使い、FR3・FR_K57 の絵を 1 マスずつ足し、今の plan3 の答えと比べる。
python3 -B code/step_fr4_cover.py -> tables/step_fr4_cover.csv(1 行 = 項目 × 場面 × 絵)・step_fr4_need.csv(項目ごと)"""
import csv, sys, time
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
src = (H / "code/step_fj_cover.py").read_text(encoding="utf-8")
src = src[:src.index("# ---- 今の決まり")]
old_v = '"name_match", "eye")'; assert old_v in src; src = src.replace(old_v, '"name_match", "eye", "合うか")')
a = src.index('L = pd.DataFrame(looks, columns=')
EXTRA = '''
# FR3 と FR_K57 は 1 枚に項目がまざるので、絵のマスごとに足す(マスの並びと見せた答えは、絵を開いて写した)
FR3 = {10: "K17:BL0010_cf:○ K17:BL0001_cf:○ K17:X5018:○ K17:X5599:○", 2: "K31:BL0137_cf:○ K31:BL0187_cf:× K31:BL0141_cf:× K31:BL0329_cf:×",
       3: "K56:R0147:× K56:X2490:× K27:BL0014_cf:○ K27:BL0037_cf:×", 4: "K08:R2058:× K08:X0200:× K13:R1757:○ K13:R2686:○", 5: "K09:BL0137_cf:○ K09:R0389:○ K09:BL0137_cf:○ K08:R0955:×",
       6: "K41:BL0001_cf:○ K41:BL0211_cf:○ K24:R0006:○ K24:R0014:×", 7: "K24:R1014:○ K24:R1054:○ K25:R0303:× K25:R0007:○",
       11: "K13:R0315:○ K13:R0135:○ K06:BL0179_cf:× K06:R0016:○", 13: "K06:BL0179_cf:× K06:R0016:○ K01:R0007:× K01:R0776:○"}
mark = {}
for r in csv.DictReader(open(T / "LOOK_STEP_FR_BY_DESIGNER.csv", encoding="utf-8")): mark[stem(r["picture"])] = r["ok"]
looks = [x for x in looks if x[4] != "FR"]
now_t = int(time.time())
for no, cells in FR3.items():
    v = mark.get(f"FR3_{no:02d}", "不明")
    for c in cells.split():
        k, i, a_ = c.split(":"); looks.append((k, i, v, now_t, "FR", f"FR3_{no:02d}", a_))
fr = rd(T / "step_fr_cols.csv.gz").set_index("id")
for i in ("R1279", "R0208", "X0353", "R0014"): looks.append(("K57", i, mark.get("FR_K57_02", "不明"), now_t, "FR", "FR_K57_02", fr.at[i, "K57_main"]))
'''
src = src[:a] + EXTRA + src[a:].replace('.drop_duplicates(["item", "id"], keep="last")', "")
# git の昔の表を読むのが重いので、結果を作業用フォルダに置いて使い回す(1 回で終わらなくても続きから)
src = src.replace("def git(*a): return subprocess.run", "def _git(*a): return subprocess.run")
src = src.replace("kids = lambda s:", "def git(*a):\n    import hashlib\n    f = CACHE / hashlib.sha256(repr(a).encode()).hexdigest()[:24]\n    if not f.exists(): f.write_bytes(_git(*a))\n    return f.read_bytes()\nkids = lambda s:")
CACHE = Path("/tmp/claude-0/s/297670254253/scratchpad/fr4/git"); CACHE.mkdir(parents=True, exist_ok=True)
import pickle
ANS = CACHE.parent / "ans.pkl"                                              # 45 項目をつないだ答え(step_fj3_pics.answers が作る物と同じ)
if not ANS.exists():
    sys.path.insert(0, str(H / "code")); import step_fj3_pics; step_fj3_pics.answers(str(ANS))
assert "got = J.build(T)[2]" in src; src = src.replace("got = J.build(T)[2]", "got = GOT")
g = {"GOT": pickle.loads(ANS.read_bytes())[1], "CACHE": CACHE, "__name__": "fr4", "__file__": str(H / "code/step_fj_cover.py"), "time": time, "csv": csv}
import faulthandler; faulthandler.dump_traceback_later(70)
exec(compile(src, "step_fj_cover(前半)", "exec"), g)
faulthandler.cancel_dump_traceback_later()
pd, L, T, M, cur, ITEMS, count_ids, ID, H_ = (g[k] for k in ("pd", "L", "T", "M", "cur", "ITEMS", "count_ids", "ID", "H"))
final = set(ID.findall(next(x for x in (H_ / "FINAL32.md").read_text(encoding="utf-8").split("\n") if "最後の 20(" in x))); assert len(final) >= 20
WAIT = {"K29", "K30", "K47", "K48", "K49", "K50"}                                   # 答えはつないだ後
FIXING = {"K33": "直している途中(K33・K34・K38・K39)", "K34": "直している途中", "K38": "直している途中", "K39": "直している途中",
          "K24": "三角は直している途中(線だけ描く)", "K41": "三角は直している途中(線だけ描く)", "K42": "三角は直している途中(線だけ描く)"}
L["counted"] = (L.v == "yes") & (L["then"] == L["now"]) & L["now"].isin(["○", "×"]) & ~L["id"].isin(final)
L["how"] = [g["pics"].get((r.set, r.base), ("絵のマス",))[0] for r in L.itertuples()]
L.loc[L.set == "FR", "how"] = "絵のマス"
last = L.drop_duplicates(["item", "id"], keep="last")                               # 同じ場面は一番新しい記録で数える
note = "# 実験。観測専用。手順FR4。勝ち負けは読んでいない。今の答え = step_ck_plan3 の元の列。\n"
out = L.sort_values(["item", "id", "t"])[["item", "base", "id", "then", "now", "v", "counted", "how"]]
out.columns = ["項目", "絵", "場面", "絵が見せた答え", "今の答え", "設計役の印", "数える印(一番新しい記録の時)", "場面の取り方"]
newest = set(last.index); out["数える印(一番新しい記録の時)"] = [("1" if r and ix in newest else "") for ix, r in zip(out.index, out["数える印(一番新しい記録の時)"])]
(T / "step_fr4_cover.csv").write_text(note + out.to_csv(index=False), encoding="utf-8")
rows = []
for k in ITEMS:
    good = last[(last["item"] == k) & last.counted]
    have = {a: int((good.now == a).sum()) for a in ("○", "×")}
    ids = [i for i in count_ids if i not in final]
    tot = {a: sum(cur(k, i) == a for i in ids) for a in ("○", "×")}
    wait = k in WAIT
    short = {a: "" if wait else max(0, min(2, tot[a]) - have[a]) for a in ("○", "×")}
    why = []
    if wait: why.append("つないだ後に答えが出る")
    else:
        for a in ("○", "×"):
            if tot[a] == 0: why.append(f"{a}が主の行に無い")
        if k in FIXING: why.append(FIXING[k])
    sure = {a: int(((good.now == a) & (good.how != "文")).sum()) for a in ("○", "×")}
    rows.append({"項目": k, "○で確かめた場面": have["○"], "×で確かめた場面": have["×"], "足りない○": short["○"], "足りない×": short["×"], "○(文から場面を取った分を除く)": sure["○"], "×(同)": sure["×"],
                 "主の○": "" if wait else tot["○"], "主の×": "" if wait else tot["×"], "理由": " / ".join(why)})
R = pd.DataFrame(rows)
(T / "step_fr4_need.csv").write_text(note + "# 足りない = 2 に届かない数(本物の行が 2 より少なければその数まで)。場面の数で数える。\n" + R.to_csv(index=False), encoding="utf-8")
print(R.to_string(index=False))
