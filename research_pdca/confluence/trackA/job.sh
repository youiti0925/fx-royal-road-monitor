#!/bin/bash
cd /home/user/fx-royal-road-monitor/research_pdca/confluence/trackA
export OMP_NUM_THREADS=1
model=$1; shape=$2; ctl=$3; kind=$4
tag=${model}_${shape}_$kind
x=X.npy; [ $kind = shift1 ] && x=X_shift1.npy; [ $kind = shift30 ] && x=X_shift30.npy
[ -f out/cache/pred/$tag.json ] || .venv/bin/python wf.py $model $shape $ctl --xfile $x --tag $tag > out/log/$tag.txt 2>&1
[ -f out/cache/pred/$tag.json ] && echo ok $tag || echo FAILED $tag
