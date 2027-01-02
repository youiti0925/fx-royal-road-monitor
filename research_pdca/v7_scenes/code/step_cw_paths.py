"""手順CW: 読む表の場所はここだけ(D67 の直しで数える表が tables/step_cv_trades.csv.gz になったら TRADES を差し替える)。
TRADES からは id と 形 の 2 列だけ読む。WAYS と WORDS は表し方の表(step_cq_build / step_cs_near words が作る)。"""
TRADES = "step_cd_trades.csv.gz"
WAYS = "step_cq_ways.csv.gz"
WORDS = "step_cs_words.csv.gz"
