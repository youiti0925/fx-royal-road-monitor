## step_cx2_facts.py の使い方(線の項目の係も使う)
- `CX2_DIR=<自分の置き場> python3 -B code/step_cx2_facts.py id id ..`。読む表は上の TRADES / TIME の 2 行。読み込みに約 3 分、そのあと 1 場面約 1 秒なので、id はまとめて 1 回で渡す。
- 出る物 `facts_<TIME>.pkl`(id ごと): A=45 項目の作り直し、wy=項目ごとの控えの文(step_ck_build)、ln・ev・ltf=場面の線の端と触れた点と抜け・戻りの時刻、F=元の関数の戻り値(one, k20, k22, k25, k27, bf2, bb6, k23 など)、lost=K20 の消えた線。
- 読むには sys.path に research_pdca/v7_reading/code, v6/code, v5/code を足す。CX2_DIR を分けないと同時に走らせた時に上書きし合う。step_ck_build.py は別の係が直しているので、○× は表の値を使い、A と違ったら絵に「違う」と書く。
