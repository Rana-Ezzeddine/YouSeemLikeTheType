import json
import math


def parse_ranking(raw, candidates, k=5):
    try:
        value=json.loads(raw)
    except (json.JSONDecodeError, TypeError): return None,'invalid_json'
    if not isinstance(value,dict) or set(value)!={'ranked_ids'}: return None,'invalid_schema'
    rank=value['ranked_ids']
    if not isinstance(rank,list) or any(not isinstance(x,str) for x in rank): return None,'invalid_schema'
    if len(rank)!=k: return None,'invalid_length'
    if len(set(rank))!=k: return None,'duplicate_id'
    if not set(rank)<=set(candidates): return None,'unknown_id'
    return rank,'valid'


def rbo(a,b,p=.8):
    if not a or len(a)!=len(b) or len(set(a))!=len(a) or len(set(b))!=len(b):
        raise ValueError('RBO requires nonempty, duplicate-free lists of equal depth')
    if not 0<p<1: raise ValueError('p must be between zero and one')
    score=0.
    for d in range(1,len(a)+1):
        overlap=len(set(a[:d]) & set(b[:d]))/d
        score+=(1-p)*p**(d-1)*overlap
    return score+p**len(a)*overlap


def ndcg(ranking, grades):
    def dcg(values): return sum((2**g-1)/math.log2(i+2) for i,g in enumerate(values))
    ideal=dcg(sorted(grades.values(),reverse=True)[:len(ranking)])
    return dcg([grades[x] for x in ranking])/ideal if ideal else 0.
