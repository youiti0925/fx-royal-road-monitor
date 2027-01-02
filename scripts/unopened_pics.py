"""開いていない絵の枚数を出す(所有者 M676「絵全部見るんだよ どのルートも なんで忘れるの？」)。
係が作った絵(王道の手順 BL 以降、ボリンジャー r59 以降、線と箱 dride35 以降)のうち、AI 本人が「見えた事」を
LOOK*.csv / LOOKED*.csv に 1 枚ずつ書いていない物を数える。毎回の確認(.claude/hooks/every_turn.sh)が呼ぶ。
王道は 2027-01-01 に足した(それまで数えておらず「0 枚」と出ていた。所有者 M742)。BH・BI の答え無しの絵は FIX_HISTORY 154・173 に見た記録がある。
2027-01-01 から、見た後に描き替わった絵(pic_seen.py が控えた指紋と違う絵)も「開いていない」に戻す(FIX_HISTORY 250)。
名前に _after が付く絵(入った後の動き)は、先に「入るか」を書くまでわざと開かない。数だけ横に出す。"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pic_seen
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
ROYAL = "docs/research/v7_scenes/"
def main():
    seen = ""
    for f in glob.glob(R + "research_pdca/**/LOOK*.csv", recursive=True): seen += open(f, encoding="utf-8", errors="ignore").read()
    known = pic_seen.load(R + "docs/research/PIC_SEEN.csv"); out = []
    redrawn = lambda p: os.path.exists(R + "docs/research/PIC_SEEN.csv") and pic_seen.sha(p) not in known.get(p[len(R):], ())
    for base, pat, first in (("docs/research/bb_playbook/", r"r(\d+)$", 59), ("docs/research/v9_maride/", r"dride(\d+)[a-z]?$", 35)):
        for d in sorted(glob.glob(R + base + "*/")):
            name = d.rstrip("/").split("/")[-1]; m = re.match(pat, name)
            if not m or int(m.group(1)) < first: continue
            pics = sorted(glob.glob(d + "*.png")); miss = [p for p in pics if p[len(R):] not in seen or redrawn(p)]
            if miss: out.append((base + name, len(miss), len(pics)))
    for d in sorted(glob.glob(R + ROYAL + "step_*/")):
        name = d.rstrip("/").split("/")[-1]; m = re.match(r"step_([a-z]{2})", name)
        if not m or m.group(1) < "bl": continue
        pics = [p for p in sorted(glob.glob(d + "**/*.png", recursive=True)) if "_after" not in p and not os.path.basename(p).startswith("SETSUMEI")]
        miss = [p for p in pics if redrawn(p) or p[len(R):] not in seen and name + "/" + os.path.basename(p) not in seen and not re.search(r"(^|[\s,])" + re.escape(os.path.basename(p)) + ",", seen, re.M)]
        if miss: out.append((ROYAL + name, len(miss), len(pics)))
    return out
def after(): return sum("_after" in p for p in glob.glob(R + ROYAL + "**/*.png", recursive=True))
if __name__ == "__main__":
    o = main(); print(f"開いていない絵: {sum(x[1] for x in o)} 枚" + ("(" + "、".join(f"{a.split('/')[-1]} {b}/{c}" for a, b, c in o) + ")" if o else "") + (f" / わざと閉じている入った後の絵: {after()} 枚" if after() else ""))
