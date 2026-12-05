import sys, os, numpy as np
root = sys.argv[1]
lab = np.load(os.path.join(root,'Label.npy'), allow_pickle=False)
print('Label', lab.shape, lab.dtype, np.unique(lab))
print('sum per sample (first 10):', lab.sum(1)[:10])
raw = os.path.join(root,'d01_raw_data')
lens = {}
for s in sorted(os.listdir(raw))[:3]:
    for f in sorted(os.listdir(os.path.join(raw,s)))[:6]:
        a = np.load(os.path.join(raw,s,f), allow_pickle=False)
        print(s,f,a.shape,a.dtype, np.round(a[:2,:6],3).tolist())
# length distribution across reps
L=[]
for s in sorted(os.listdir(raw)):
    for it in range(27):
        row=[]
        for r in (1,2,3):
            p=os.path.join(raw,s,f'{it:03d}_{r}.npy')
            row.append(np.load(p,mmap_mode='r').shape[0] if os.path.exists(p) else -1)
        L.append(row)
L=np.array(L); print('len stats per rep', L.min(0), np.median(L,0), L.max(0), 'missing', (L<0).sum(0))
print('identical rep lengths frac', np.mean((L[:,0]==L[:,1])&(L[:,1]==L[:,2])))
proc = os.path.join(root,'d02_processed_data'); print(os.listdir(proc)[:3]); s0=sorted(os.listdir(proc))[0]
fs=sorted(os.listdir(os.path.join(proc,s0))); print(len(fs), fs[:4]); print(np.load(os.path.join(proc,s0,fs[0])).shape)
