"""実験。観測専用 / READY通知不可 / 売買未使用。手順BG: 公式の公開ページだけを取る。
取ってよい所: www.mof.go.jp・www.boj.or.jp・www.federalreserve.gov(2回目に www.fsa.go.jp を足した。調整役の指示 2027-01-01)。robots.txt で禁じられた所は取らない。1回ごとに1.1秒以上。
転送(3xx)は、行き先が同じ4つの中の時だけ追う。403・429・認証が出たら止まる。控えは SPEECH_CACHE(リポジトリの外)。
python3 -I -B step_bg_fetch.py URL [URL ...]"""
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.robotparser

HOSTS = ("www.mof.go.jp", "www.boj.or.jp", "www.federalreserve.gov", "www.fsa.go.jp")
UA = "Mozilla/5.0"
CACHE = os.environ.get("SPEECH_CACHE", "/tmp/claude-0/s/297670254253/scratchpad/speech_bg")
_ROBOTS = {}


def _curl(url, out):
    r = subprocess.run(["curl", "-sS", "--compressed", "-m", "40", "-A", UA, "-o", out, "-w", "%{http_code}\t%{redirect_url}", url], capture_output=True, text=True)
    time.sleep(1.1)
    code, _, loc = r.stdout.partition("\t")
    return code or "000", loc.strip(), r.stderr.strip()[:150]


def _log(code, url, note=""):
    with open(os.path.join(CACHE, "_log.tsv"), "a") as f:
        f.write(f"{code}\t{url}\t{note}\n")


def allowed(url):
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https" or u.hostname not in HOSTS:
        return False
    if u.hostname not in _ROBOTS:
        p = os.path.join(CACHE, f"robots_{u.hostname}.txt")
        if not os.path.exists(p):
            code, _, err = _curl(f"https://{u.hostname}/robots.txt", p)
            _log(code, f"https://{u.hostname}/robots.txt", err)
            if code == "404":
                open(p, "w").close()
            elif code != "200":
                sys.exit(f"STOP robots {code} {u.hostname} {err}")
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(open(p, encoding="utf-8", errors="replace").read().splitlines())
        _ROBOTS[u.hostname] = rp
    return _ROBOTS[u.hostname].can_fetch(UA, url)


def name_of(url):
    return re.sub(r"[^A-Za-z0-9._-]", "_", url.split("://", 1)[1])


def get(url, hop=0):
    """-> (状態の文字, 控えの道 or None)"""
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, name_of(url))
    if os.path.exists(p):
        return "200", p
    if os.path.exists(p + ".no"):
        return open(p + ".no").read(), None
    if not allowed(url):
        _log("robots/対象外", url)
        return "robots", None
    code, loc, err = _curl(url, p)
    _log(code, url, loc or err)
    if code == "200":
        return code, p
    if os.path.exists(p):
        os.remove(p)
    if code in ("401", "403", "407", "429"):
        sys.exit(f"STOP {code} {url}")
    if code.startswith("3") and loc and hop < 2 and urllib.parse.urlsplit(loc).hostname in HOSTS:
        return get(loc, hop + 1)
    if code in ("404", "410") or code.startswith("3"):
        open(p + ".no", "w").write(code)
    return code, None


if __name__ == "__main__":
    for u in sys.argv[1:]:
        code, p = get(u)
        print(code, os.path.getsize(p) if p else 0, u)
