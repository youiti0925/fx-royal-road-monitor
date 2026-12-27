"""Imports scene4 unchanged (read-only). Scratch dir holds the scene pickles."""
import os, sys, pickle
from pathlib import Path
sys.dont_write_bytecode = True
os.environ.setdefault("SCENE_TMP", "/tmp/claude-0/s/297670254253/scratchpad")
ROOT = Path(__file__).resolve().parents[3]
ME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research_pdca/scene4/code"))
from scene import *          # own, np, pd, all_bars, wave_states, detect, history, slant_defs, price_at, Waves
from own import PIP
RT = dict(D="M15", H4="M15", H1="M5", M15="M5")
SIZES = dict(big=("D", "H4"), small=("H1", "M15"))
