"""usage: python score.py answers.jsonl [owner_labels.csv]  Promotion: yes on fakes <=10%, yes on real >=90%,
kappa with the owner >= 0.6."""
import json
import sys
from pathlib import Path

KEY = Path(__file__).resolve().parents[2] / "out" / "vision2" / "key_do_not_show.json"


def main():
    key = json.loads(KEY.read_text())
    ans = {}
    for line in Path(sys.argv[1]).read_text().splitlines():
        if line.strip().startswith("{"):
            a = json.loads(line.strip().rstrip(","))
            ans[str(a["image"]).replace(".png", "")] = str(a["answer"]).lower() == "yes"
    for truth, name in ((True, "yes_rate_on_real"), (False, "yes_rate_on_fake")):
        v = [ans[k] for k, x in key.items() if x["valid"] == truth and k in ans]
        print(name, round(sum(v) / len(v), 3) if v else None, "n", len(v))
    print("answered", len(ans), "of", len(key), "(kappa with the owner needs owner labels on the same images)")


if __name__ == "__main__":
    main()
