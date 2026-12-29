# eye_test (EXPERIMENT / 実験)
Blind chart pictures -> a labeler answers buy/sell/wait -> scored against simple baselines. Rules: PREREG.md.

- Pictures + instructions: ../../docs/research/round148/blind/
- Secret key: /tmp/claude-0/s/297670254253/scratchpad/eye_test_key.csv (not in the repo; `python -B code/make.py` rebuilds it
  exactly, so the labeler must see only the blind folder. Best: copy that folder outside the repo before labeling.)
- Score: `python -B code/score.py ANSWERS.csv` -> tables/ (after labeling only; the tables contain the real dates).
