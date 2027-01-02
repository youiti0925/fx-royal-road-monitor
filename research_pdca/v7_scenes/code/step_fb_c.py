"""実験。観測専用 / READY通知不可 / 売買未使用。手順FB の4: 三角の K23 を線の場面と同じ決まりへ(step_cz_k23.one をそのまま使う。役割が変わった線は入る時刻で読む)。勝ち負けは読まない。
平らな辺の4条件は今の答え(step_bn_items2 の決まり)をそのまま使う。  python -B step_fb_c.py(途中から続き)"""
import pickle
import sys
import time
import step_fb_common as C
np, pd = C.np, C.pd
OK, NG, NA = C.OK, C.NG, C.NA


def main(budget=38):
    t0 = time.time(); CZ = C.load("fbcz", "step_cz_k23.py"); B5, AU = CZ.mods()
    p = C.WORK / "k23.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    M = C.main_rows(); rows = [r for r in M[M["形"] != "e2"].to_dict("records") if r["id"] not in done]
    if rows:
        d = B5.B.load(); t1 = time.time()
        for r in rows:
            done[r["id"]] = CZ.one(B5, AU, d, dict(k23_tf="", k23_px="", k23_line_t=""), r["入る時刻_utc"][:16], float(r["入る値段"]), 1 if r["向き"] == "買い" else -1)
            if time.time() - t1 > budget: break
    p.write_bytes(pickle.dumps(done)); print("K23 三角", len(done), "/", int((M["形"] != "e2").sum()), f"{time.time() - t0:.0f}秒")


if __name__ == "__main__":
    main()
