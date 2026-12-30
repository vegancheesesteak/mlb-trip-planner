"""Independent check that every itinerary obeys the rules in docs/METHODS.md."""
from tripdata import *
def check_itineraries(IT):
    errs = []; lab = S.vid.tolist(); ld = S.ld.tolist(); tbd = S.tbd.tolist(); loc = S.local.tolist()
    def at(i, leaving): return loc[i].replace(hour=19 if leaving else 13, minute=10) if tbd[i] else loc[i]
    for x in IT.itertuples():
        if tuple(lab[i] for i in x.gi) != tuple(x.vids): errs.append(('park', x.Index))
        lo, hi = (1, 3) if x.spacing == 'Back-to-back OK' else (2, 4); a, b = MONTHS[x.month]
        for i, j, p, q in ((x.gi[0], x.gi[1], x.vids[0], x.vids[1]), (x.gi[1], x.gi[2], x.vids[1], x.vids[2])):
            if not lo <= (ld[j]-ld[i]).days <= hi: errs.append(('gap', x.Index))
            if (at(j, False)-at(i, True)).total_seconds()/3600-3-LEGH[p, q] < -1e-6: errs.append(('drive', x.Index))
        if not all(a <= ld[i].month <= b for i in x.gi): errs.append(('month', x.Index))
    if IT.duplicated(['month', 'spacing']).any() and IT.assign(k=IT.vids.map(lambda v: tuple(sorted(v)))).duplicated(['month', 'spacing', 'k']).any(): errs.append(('duplicate', ''))
    return len(IT), errs
