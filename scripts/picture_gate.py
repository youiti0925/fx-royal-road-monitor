"""入る絵を描く前の確かめ(所有者 M342・M343・M347・M543・M544)。
利確が損切りの 2 倍に届かない場面を「入る」と描かせない(CORE K56: 2.0 未満は入らない)。
絵を描くスクリプトは headline() の文を絵の一番上に出し、entry_label() を値段の線の名前に使う。
観測専用 / READY通知不可 / 売買未使用。"""
MIN_RR = 2.0


def check(sg, entry, stop, target):
    """-> (入ってよいか, 損切りpips, 利確pips, 倍率)。値段の側が逆なら止まる。"""
    risk = round(100 * sg * (entry - stop), 1)
    if not risk > 0:
        raise ValueError(f"損切りが入る値段の反対側にない: 入る {entry} 損切り {stop}")
    gain = round(100 * sg * (target - entry), 1)
    rr = gain / risk
    return rr >= MIN_RR - 1e-9, risk, gain, rr


def headline(sg, entry, stop, target):
    ok, risk, gain, rr = check(sg, entry, stop, target)
    if ok:
        return f"倍率は合格(損切り {risk} / 利確 {gain} pips = {rr:.1f}倍)"
    shown = f"{rr:.1f}" if f"{rr:.1f}" != "2.0" else f"{int(rr * 100) / 100:.2f}"  # 1.96 を「2.0倍」と出さない
    return f"見送り(損切り {risk} / 利確 {gain} pips = {shown}倍。2倍に足りない)"


def entry_label(sg, entry, stop, target):
    return "入る" if check(sg, entry, stop, target)[0] else "見送り(抜けた後の値段)"
