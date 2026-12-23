"""Conservative cut planning from word-level speech timestamps."""
import math

def plan(words, duration, gap=0.85, padding=0.20):
    if not math.isfinite(duration) or duration <= 0 or padding < 0 or gap <= 2*padding:
        raise ValueError("Invalid timeline settings")
    spans = []
    for word in words:
        a,b = float(word["start"]),float(word["end"])
        if not (0 <= a < b <= duration):
            raise ValueError("Invalid word timestamps")
        spans.append((a,b))
    if not spans:
        return [{"start":0,"end":duration}]
    spans.sort()
    cuts = []
    start,end = spans[0]
    for a,b in spans[1:]:
        if a-end > gap:
            cuts.append({"start":max(0,start-padding),"end":min(duration,end+padding)})
            start,end = a,b
        else:
            end = max(end,b)
    cuts.append({"start":max(0,start-padding),"end":min(duration,end+padding)})
    return cuts

def remap(words,cuts):
    result=[]
    offset=0.0
    for cut in cuts:
        a,b=cut["start"],cut["end"]
        for word in words:
            s,e=word["start"],word["end"]
            if s>=a and e<=b:
                result.append(dict(word,start=offset+s-a,end=offset+e-a))
            elif s<b and e>a:
                raise ValueError("Cut intersects a spoken word")
        offset+=b-a
    return result
