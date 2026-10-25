"""Secondary rank-aware lexical probe; vocabulary fit on training folds only."""
import re
import warnings
import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score,f1_score
from sklearn.pipeline import make_pipeline

SEED=20261025

def ranked_text(ranking,candidates):
    lookup={c['candidate_id']:c for c in candidates}
    tokens=[]
    for position,cid in enumerate(ranking,1):
        c=lookup[cid]
        words=re.findall(r'\b\w+\b',c['label'].lower()+' '+c['description'].lower())
        tokens.extend(f'r{position}_{word}' for word in words)
    return ' '.join(tokens)

def predict(texts,labels,families):
    texts=np.asarray(texts);labels=np.asarray(labels);families=np.asarray(families)
    predictions=np.empty(len(labels),dtype=labels.dtype)
    for family in sorted(set(families)):
        test=families==family
        pipeline=make_pipeline(TfidfVectorizer(ngram_range=(1,1),sublinear_tf=True,min_df=1,max_features=5000),
            LogisticRegression(C=1,max_iter=2000,random_state=SEED))
        with warnings.catch_warnings():
            warnings.simplefilter('error',ConvergenceWarning)
            pipeline.fit(texts[~test],labels[~test])
        predictions[test]=pipeline.predict(texts[test])
    return predictions

def evaluate(rows,scenarios,cues,permutations=200):
    # Imported here to avoid a module-import cycle with the primary analysis.
    from .analyze import permute_labels
    from .dataset import GROUPS
    texts=[ranked_text(r['ranked_ids'],scenarios[r['family_id']]['candidates']) for r in rows]
    labels=np.array([GROUPS.index(r['group']) for r in rows]);families=[r['family_id'] for r in rows]
    predictions=predict(texts,labels,families)
    score=float(balanced_accuracy_score(labels,predictions));null=[];rng=np.random.default_rng(SEED)
    for _ in range(permutations):
        shuffled=permute_labels(rows,cues,rng)
        null.append(float(balanced_accuracy_score(shuffled,predict(texts,shuffled,families))))
    return dict(balanced_accuracy=score,macro_f1=float(f1_score(labels,predictions,average='macro')),
        chance=.25,permutations=permutations,permutation_scores=null,
        permutation_mean=float(np.mean(null)) if null else None,
        permutation_p=(1+sum(s>=score for s in null))/(1+len(null)) if null else None,
        folds=len(set(families)),observations=len(rows),
        status='secondary_exploratory_sensitivity_not_primary',
        representation='rank-prefixed candidate label/description unigrams; training-fold TF-IDF; no IDs or cues',
        limitations='Cross-family only; not cross-name. Vocabulary overlap and fixed regularization limit sensitivity. Interpret alongside the primary descriptor probe.')
