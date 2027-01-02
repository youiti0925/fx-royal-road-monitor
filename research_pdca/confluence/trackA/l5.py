import json, glob, numpy as np
bad = n = 0
for f in sorted(glob.glob('out/cache/pred/*.json') + glob.glob('out/cache/*/pred/*.json')):
    j = json.load(open(f))
    for K, a in j['inner_audit'].items():
        n += 1
        start = np.datetime64(a['test_start'])
        lim = np.busday_offset(start, -5, roll='forward').astype('datetime64[m]')
        bad += not (np.datetime64(a['train_max_latest_exit']) < lim and np.datetime64(a['train_max_actual_exit']) < start.astype('datetime64[m]'))
    for Y, fo in j['folds'].items():
        s = np.datetime64(fo['test_start']).astype('datetime64[m]')
        n += 1
        bad += not (np.datetime64(fo['fit_last_data']) < s and np.datetime64(fo['calib_last_data']) < s)
a = json.load(open('out/cache/pred/GBM_S10_real.json'))['inner_audit']
for K, v in a.items():
    print(f"  train for {K}: rows {v['train_rows']}, latest possible exit {v['train_max_latest_exit']} < purge limit {v['purge_cutoff']} < {v['test_start']}")
print(f'L5 purge audit: {n} model/fold records checked, violations {bad} ->', 'PASS' if bad == 0 else 'FAIL')
