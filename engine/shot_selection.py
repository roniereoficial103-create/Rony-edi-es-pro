"""Select non-overlapping B-roll candidates; never use to trim speech."""
import math

def select(candidates, budget, minimum=1.5):
    if not math.isfinite(budget) or budget<minimum: raise ValueError("Invalid budget")
    valid=[]
    for c in candidates:
        a,b,q=map(float,(c["start"],c["end"],c["score"]))
        if not all(map(math.isfinite,(a,b,q))) or a<0 or b<=a: raise ValueError("Invalid candidate")
        if b-a>=minimum: valid.append({**c,"start":a,"end":b,"score":q})
    chosen=[]
    for c in sorted(valid,key=lambda x:x["score"],reverse=True):
        if budget<minimum: break
        end=min(c["end"],c["start"]+budget)
        if any(x["source"]==c["source"] and x["start"]<end and c["start"]<x["end"] for x in chosen): continue
        chosen.append({**c,"end":end})
        budget-=end-c["start"]
    return chosen
