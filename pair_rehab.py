import sys, os, numpy as np
from scipy.optimize import linear_sum_assignment
root=sys.argv[1]
lab=np.load(os.path.join(root,'Label.npy')); n=len(lab); tot=lab.sum(1)
raw=os.path.join(root,'d01_raw_data'); ids=sorted(os.listdir(raw))
print('ids', ids[:5], ids[-5:], len(ids))
print('total FMA-UE(27 items*2=54) mean', tot.mean(), 'zeros', (tot==0).sum())
def dist(a,b): return np.abs(lab[a]-lab[b]).sum()
for off in (1,111):
    d=[dist(i,i+off) for i in range(0,n-off)]
    print('offset',off,'mean L1',np.mean(d))
rng=np.random.default_rng(0); print('random pairs mean L1', np.mean([dist(*rng.choice(n,2,replace=False)) for _ in range(5000)]))
# adjacent pair (2k,2k+1)
d=[dist(2*k,2*k+1) for k in range(n//2)]; print('pairs (2k,2k+1) mean L1',np.mean(d))
dt=[tot[2*k+1]-tot[2*k] for k in range(n//2)]; print('delta 2k->2k+1 mean',np.mean(dt),'pos frac',np.mean(np.array(dt)>0))
# glove all-zero fraction per sample
z=[]
for s in ids:
    a=np.concatenate([np.load(os.path.join(raw,s,f'{i:03d}_3.npy')).ravel() for i in range(27)])
    z.append(np.all(a==0))
print('glove all-zero samples', sum(z))
# nearest neighbor structure: is each label's NN distance much smaller than random?
D=np.abs(lab[:,None,:]-lab[None,:,:]).sum(-1).astype(float); np.fill_diagonal(D,1e9)
print('NN L1 median', np.median(D.min(1)))
# duplicates
print('exact duplicate label rows', int((D==0).sum()//2))
