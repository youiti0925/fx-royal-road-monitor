"""開いていない絵の枚数を出す(所有者 M676「絵全部見るんだよ どのルートも なんで忘れるの？」)。
係が作った絵(ボリンジャー r59 以降、別ルート dride35 以降)のうち、AI 本人が「見えた事」を
LOOK*.csv / LOOKED*.csv に 1 枚ずつ書いていない物を数える。毎回の確認(.claude/hooks/every_turn.sh)が呼ぶ。"""
import glob, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
def main():
    seen = ""
    for f in glob.glob(R + "research_pdca/**/LOOK*.csv", recursive=True): seen += open(f, encoding="utf-8", errors="ignore").read()
    out = []
    for base, pat, first in (("docs/research/bb_playbook/", r"r(\d+)$", 59), ("docs/research/v9_maride/", r"dride(\d+)[a-z]?$", 35)):
        for d in sorted(glob.glob(R + base + "*/")):
            name = d.rstrip("/").split("/")[-1]; m = re.match(pat, name)
            if not m or int(m.group(1)) < first: continue
            pics = sorted(glob.glob(d + "*.png")); miss = [p for p in pics if p[len(R):] not in seen]
            if miss: out.append((base + name, len(miss), len(pics)))
    return out
if __name__ == "__main__":
    o = main(); print(f"開いていない絵: {sum(x[1] for x in o)} 枚" + ("(" + "、".join(f"{a.split('/')[-1]} {b}/{c}" for a, b, c in o) + ")" if o else ""))
