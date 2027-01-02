"""実験。観測専用 / READY通知不可 / 売買未使用。手順FB の1: K33 に三角・ウェッジ・旗の抜け(所有者の決定 M162 Q4)。K29・K30 の軸B も同じ。勝ち負けは読まない。
抜け = read.state_of(K28 の決まり)の はっきり抜けた・抜けた後に線へ戻った・戻って返した。次の足待ち・終値で抜けた は まだ。反対へ抜けた物は数えない。
python -B step_fb_a.py [CUT]   (途中で止まっても続きから)"""
import pickle
import sys
import time
import step_fb_common as C
np, pd = C.np, C.pd


def one(d, r, tf):
    """入る時刻の型の2本。-> dict(型, 状態, 線の今の値段, 抜けた足, 決めた足, 2本の線)"""
    T, s = C.when(r)
    name, u, l = C.pattern_lines(d, T, tf)
    o = dict(pat=name, tf=tf, state="", line_px="", brk_t="", dec_t="", back_t="", ln=None, other_ln=None)
    if u is None or not C.isline(name):
        return o
    e, x = (u, l) if s > 0 else (l, u)
    o.update(state=e["state"], line_px=e["now_px"], brk_t=e["brk_t"], dec_t=e["dec_t"], back_t=e["back_t"], ln=e["ln"], other_ln=x["ln"], other_state=x["state"])
    return o


def run(budget=45):
    t0 = time.time(); p = C.WORK / "a.pkl"; done = pickle.loads(p.read_bytes()) if p.exists() else {}
    d, _d2 = C.DN.load(); M = C.main_rows(); TF = C.tfs()
    rows = [r for r in M[M["形"] == "e2"].to_dict("records") if r["id"] not in done]
    for r in rows:
        tf = TF[r["id"]] if TF[r["id"]] in ("M15", "M5") else "M15"
        done[r["id"]] = one(d, r, tf)
        if time.time() - t0 > budget: break
    p.write_bytes(pickle.dumps(done))
    print("K33 の型の線", len(done), "/", int((M["形"] == "e2").sum()), f"{time.time() - t0:.0f}秒")


if __name__ == "__main__":
    run()
