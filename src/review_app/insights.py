"""Descriptive investigation groups; no causal or fraud-probability inference.

Inputs are full-population SQL aggregates at location/week/exclusive signal level.
Each current flagged ticket belongs to one group. No workflow state is mutated.
"""
from math import sqrt
from collections import defaultdict


def wilson(k, n):
    if not n:
        return (0., 1.)
    z = 1.96
    p = k / n
    center = (p + z*z/(2*n)) / (1 + z*z/n)
    radius = z * sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1+z*z/n)
    return max(0., center-radius), min(1., center+radius)


def build_insights(rows):
    locations = defaultdict(lambda: {'total': 0, 'flagged': 0, 'excess': 0., 'weeks': set()})
    denominators = defaultdict(int)
    normalized = []
    for raw in rows:
        r = dict(raw)
        for key in ('total','flagged','estimated','closed','follow_up','active_days'):
            r[key] = int(r.get(key) or 0)
        r['excess'] = float(r.get('excess') or 0)
        normalized.append(r)
        denominators[r['location'], r['week']] += r['total']
        loc = locations[r['location']]
        for key in ('total','flagged','excess'):
            loc[key] += r[key]
        if r['flagged']:
            loc['weeks'].add(r['week'])
    total = sum(r['total'] for r in locations.values())
    flagged = sum(r['flagged'] for r in locations.values())
    excess = sum(r['excess'] for r in locations.values())
    comparisons = []
    for location, r in locations.items():
        rest_n, rest_k = total-r['total'], flagged-r['flagged']
        rate = r['flagged']/r['total'] if r['total'] else 0.
        rest_rate = rest_k/rest_n if rest_n else None
        # Conservative descriptive screening, not a multiple-comparison test.
        sufficient = r['total'] >= 200 and r['flagged'] >= 5 and rest_n >= 200 and rest_k >= 5
        elevated = sufficient and wilson(r['flagged'],r['total'])[0] > wilson(rest_k,rest_n)[1]
        comparisons.append({'location':location,'total':r['total'],'flagged':r['flagged'],
            'rate':rate,'peerTotal':rest_n,'peerFlagged':rest_k,'peerRate':rest_rate,
            'ratio':rate/rest_rate if sufficient and rest_rate else None,
            'elevated':elevated,'excess':r['excess'],
            'share':r['excess']/excess if excess else 0.,'weeks':len(r['weeks'])})
    comparisons.sort(key=lambda r:(not r['elevated'],-r['excess'],r['location']))
    buckets = {}
    for r in normalized:
        if not r['flagged']:
            continue
        key=(r['location'],r['classification'])
        if key not in buckets:
            buckets[key]={**r,'weeks':set()}
        else:
            g=buckets[key]
            for metric in ('total','flagged','excess','estimated','closed','follow_up','active_days'):
                g[metric]+=r[metric]
            g['first_date']=min(g['first_date'],r['first_date'])
            g['last_date']=max(g['last_date'],r['last_date'])
        buckets[key]['weeks'].add(r['week'])
    groups=[]
    for r in buckets.values():
        n=locations[r['location']]['total']
        groups.append({**r,'week':None,'weeks':len(r['weeks']),'population':n,
            'rate':r['flagged']/n if n else 0.,
            'pending':r['flagged']-r['closed']-r['follow_up'],
            'open':r['flagged']-r['closed'], 'unestimated':r['flagged']-r['estimated']})
    groups.sort(key=lambda r:(r['open']==0,-r['excess'],-r['flagged'],r['location'],r['week'],r['classification']))
    return {'groups':groups,'locations':comparisons,'totalGroups':len(groups),
            'totalFlagged':flagged,'totalTickets':total,
            'trackedUnflagged':sum(int(r.get('tracked_unflagged') or 0) for r in normalized),
            'method':'Observed signal rates, compared with other locations in the selected period. Unadjusted for ticket mix; not fraud probabilities.',
            'employeeAnalysis':'Employee attribution is not available in the serving contract.'}
