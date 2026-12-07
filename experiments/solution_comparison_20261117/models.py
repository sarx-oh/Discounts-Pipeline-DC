"""Isolated statistical alternatives. Imports training definitions from extracted ZIP only."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from scipy.special import logsumexp
from scipy.sparse.csgraph import minimum_spanning_tree
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor, IsolationForest
BASE=Path(__file__).resolve().parent/'baseline_zip/Applebees_Fase2'
sys.path.insert(0,str(BASE/'tools'))
from deep_enriched_models import model as zip_model,load
from compare_discount_models import NUM,CAT,class_metrics,ratio_metrics
NUMERIC=NUM+['category_count','dominant_category_share']
CATEGORICAL=CAT+['payment_bits','dominant_category']
FEATURES=NUMERIC+CATEGORICAL
SEED=721

def fractional(train,c=.1):
    m=zip_model(enriched=True);m[-1].set_params(C=c)
    r=train.discount_ratio.clip(0,1).to_numpy()
    m.fit(pd.concat([train,train],ignore_index=True),np.r_[np.ones(len(r)),np.zeros(len(r))],logisticregression__sample_weight=np.r_[r,1-r])
    return m

def occurrence(train,c=.1):
    m=zip_model(enriched=True);m[-1].set_params(C=c)
    return m.fit(train,train.has_discount)

def tree(kind='mean',leaves=15):
    pre=ColumnTransformer([('num',SimpleImputer(strategy='median',keep_empty_features=True),NUMERIC),
       ('cat',OrdinalEncoder(handle_unknown='use_encoded_value',unknown_value=np.nan),CATEGORICAL)])
    params=dict(max_iter=150,max_leaf_nodes=leaves,min_samples_leaf=50,l2_regularization=10,
                learning_rate=.08,early_stopping=False,random_state=SEED,
                categorical_features=[False]*len(NUMERIC)+[True]*len(CATEGORICAL))
    est=HistGradientBoostingClassifier(**params) if kind=='occurrence' else HistGradientBoostingRegressor(**params,**({'loss':'quantile','quantile':.95} if kind=='quantile' else {}))
    return make_pipeline(pre,est)

def isolation(train,seed=SEED):
    pre=ColumnTransformer([('num',make_pipeline(SimpleImputer(strategy='median'),StandardScaler()),NUMERIC+['discount_ratio']),
                           ('cat',OneHotEncoder(handle_unknown='ignore'),CATEGORICAL)])
    m=make_pipeline(pre,IsolationForest(n_estimators=200,max_samples=min(1024,len(train)),contamination='auto',random_state=seed,n_jobs=2))
    return m.fit(train)

class TAN:
    """Discrete tree-augmented Naive Bayes; hierarchical Dirichlet-style smoothing.
    Learns maximum conditional-mutual-information tree in training; posterior exact.
    Outcome is 0=no discount, 1..6=positive bands. This is an associational DAG.
    """
    boundaries=np.array([.1,.2,.35,.5,.75])
    def __init__(self,strength=10,tree_structure=True):self.strength=strength;self.tree_structure=tree_structure
    @classmethod
    def target(cls,df):
        return np.where(df.has_discount.to_numpy()==0,0,1+np.searchsorted(cls.boundaries,df.discount_ratio.to_numpy(),side='left'))
    def encode(self,df,fit=False):
        out=[]
        if fit:self.bins={};self.maps={};self.sizes=[]
        for col in FEATURES:
            if col in NUMERIC:
                vals=pd.to_numeric(df[col],errors='coerce').to_numpy()
                if fit:self.bins[col]=np.unique(np.nanquantile(vals,[.2,.4,.6,.8]))
                arr=np.searchsorted(self.bins[col],np.nan_to_num(vals,nan=-np.inf),side='right')
                arr[np.isnan(vals)]=len(self.bins[col])+1; size=len(self.bins[col])+2
            else:
                vals=df[col].fillna('UNKNOWN').astype(str)
                if fit:self.maps[col]={v:i for i,v in enumerate(sorted(vals.unique()))}
                mp=self.maps[col];arr=vals.map(mp).fillna(len(mp)).to_numpy(dtype=int);size=len(mp)+1
            out.append(arr.astype(int))
            if fit:self.sizes.append(size)
        return np.column_stack(out)
    def fit(self,df):
        x=self.encode(df,True);y=self.target(df);n=len(y);self.k=7
        counts=np.bincount(y,minlength=self.k);self.prior=(counts+1)/(n+self.k)
        self.band_means=np.array([df.loc[y==k,'discount_ratio'].mean() if counts[k] else ([0,.05,.15,.275,.425,.625,.875][k]) for k in range(self.k)])
        self.band_means[0]=0
        d=x.shape[1];mi=np.zeros((d,d));self.parents=[-1]*d
        if self.tree_structure:
            for i in range(d):
                for j in range(i):
                    value=0.
                    for k in range(self.k):
                        rows=x[y==k];nk=len(rows)
                        if not nk:continue
                        joint=np.zeros((self.sizes[i],self.sizes[j]));np.add.at(joint,(rows[:,i],rows[:,j]),1)
                        joint/=nk;den=joint.sum(1)[:,None]*joint.sum(0)[None,:];mask=joint>0
                        value+=nk/n*np.sum(joint[mask]*np.log(joint[mask]/den[mask]))
                    mi[i,j]=mi[j,i]=value
            edges=minimum_spanning_tree(-(mi+1e-12)).toarray();adj=(edges!=0)|(edges.T!=0)
            seen={0};queue=[0]
            for i in queue:
                for j in np.flatnonzero(adj[i]):
                    if int(j) not in seen:self.parents[int(j)]=int(i);seen.add(int(j));queue.append(int(j))
            assert len(seen)==d
        self.cpts=[]
        for j,parent in enumerate(self.parents):
            size=self.sizes[j];base=np.ones((self.k,size))
            np.add.at(base,(y,x[:,j]),1);base/=base.sum(axis=1,keepdims=True)
            if parent<0:self.cpts.append(base[:,None,:]);continue
            table=np.zeros((self.k,self.sizes[parent],size));np.add.at(table,(y,x[:,parent],x[:,j]),1)
            table=(table+self.strength*base[:,None,:])/(table.sum(2,keepdims=True)+self.strength)
            self.cpts.append(table)
        self.mi=mi
        return self
    def log_factors(self,df):
        x=self.encode(df);factors=[]
        for j,parent in enumerate(self.parents):
            pv=np.zeros(len(df),dtype=int) if parent<0 else x[:,parent]
            factors.append(np.log(self.cpts[j][:,pv,x[:,j]].T))
        return np.stack(factors,axis=2)
    def predict_proba(self,df):
        joint=np.log(self.prior)[None,:]+self.log_factors(df).sum(axis=2)
        return np.exp(joint-logsumexp(joint,axis=1,keepdims=True))
    def occurrence(self,df):return 1-self.predict_proba(df)[:,0]
    def predict(self,df):
        p=self.predict_proba(df);return (p[:,1:]@self.band_means[1:])/np.clip(1-p[:,0],1e-12,None)
    def score(self,df):
        p=self.predict_proba(df);bands=self.target(df)
        # Probability of this band or higher, including occurrence. Coarse-tail probability.
        tail=np.cumsum(p[:,::-1],axis=1)[:,::-1]
        return -np.log(np.clip(tail[np.arange(len(df)),bands],1e-12,1))
    def export(self):
        return {'features':FEATURES,'target':'discount_band','bands':['zero','(0,.10]','(.10,.20]','(.20,.35]','(.35,.50]','(.50,.75]','(.75,1]'],
                'context_edges':[[FEATURES[p],FEATURES[j]] for j,p in enumerate(self.parents) if p>=0],
                'class_edges':[['discount_band',f] for f in FEATURES],'prior':self.prior.tolist(),
                'band_means':self.band_means.tolist(),'strength':self.strength,
                'numeric_bins':{k:v.tolist() for k,v in self.bins.items()},'category_counts':{k:len(v) for k,v in self.maps.items()},
                'factorization':'P(band, X)=P(band) product_j P(X_j | band, X_parent(j))',
                'interpretation':'Associational factorization, not causal; bands are coarse; conditional tail is not fraud probability.'}
