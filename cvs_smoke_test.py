import sys; sys.path.insert(0,'/Users/gf/Desktop/撰写的论文/第八十九篇/06_代码')
import cvs_analysis as cv
orig=cv.load_main
def small(raw,cohorts):
    M=orig(raw,cohorts); keep=M[(M.cvs_d==1)].pid.drop_duplicates().head(5); return M[M.pid.isin(keep)]
if __name__=='__main__':
    cv.load_main=small
    PV=cv.build('/Users/gf/wearable89_data/MobiliseD_CVS/raw',['PD'],5,2)
    print('PV shape', PV.shape, 'participants', PV.pid.nunique(), 'visits', PV.visit.value_counts().sort_index().to_dict())
    print('NaN fraction per DMO:', PV[[f"D{i}" for i in range(1,11)]].isna().mean().round(2).to_dict())
    print('s2 NaN fraction:', PV[[f"s2_D{i}" for i in range(1,11)]].isna().mean().round(2).to_dict())
    print('t==0 at visit 1:', bool((PV[PV.visit==1].t.abs()<1e-9).all()), '| t range ok:', bool(PV.t.between(0,3).all()))
