#!/bin/bash
# one synthetic job: build (serialised for memory), then S10 LOG and GBM
cd /home/user/fx-royal-road-monitor/research_pdca/confluence/trackA
export OMP_NUM_THREADS=1
kind=$1; seed=$2; name=$kind$seed
if [ ! -f out/cache/$name/X.npy ]; then
  if [ $kind = rw ]; then flock out/synth.lock .venv/bin/python synth.py rw $seed > out/log/synth_$name.txt 2>&1
  else flock out/synth.lock .venv/bin/python synth.py plant $seed 0.001 > out/log/synth_$name.txt 2>&1; fi
fi
for m in LOG GBM; do
  [ -f out/cache/$name/pred/${m}_S10_real.json ] || .venv/bin/python wf.py $m S10 real --cache out/cache/$name > out/log/${name}_$m.txt 2>&1
done
rm -f out/cache/$name/X.npy
echo done $name
