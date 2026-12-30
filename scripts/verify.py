"""Checks the built outputs against the data. Exits with an error if anything disagrees.

The workbook's formulas are recalculated only if LibreOffice (soffice) is installed; otherwise that check is skipped.
"""
import shutil, subprocess, tempfile
import openpyxl
from tripdata import *
from itineraries_check import check_itineraries

fail = []
def ok(name, good, detail=''): print('ok  ' if good else 'FAIL', name, detail); good or fail.append(name)

bad, note = validate(); ok('source data', not bad, '; '.join(bad))
for x in note: print('note', x)
IT = pd.read_pickle(BUILD/'itineraries.pkl'); n, errs = check_itineraries(IT); ok('itinerary rules', not errs, f'{n:,} checked {errs[:3] if errs else ""}')
def js(f): t = (SITE/'data'/f'{f}.js').read_text(); return json.loads(t[t.index('=', t.index('.'+f))+1:].rstrip().rstrip(';'))
g = js('games'); base = dt.date(META['season'], 1, 1); idx = {v: i for i, v in enumerate(V)}
ok('web page games', sorted(map(tuple, g)) == sorted((idx[r.vid], (r.ld-base).days, -1 if r.tbd else r.local.hour*60+r.local.minute, ABBR[r.away], r.gn) for r in S.itertuples()), f'{len(g):,}')
ok('web page museums', len(js('museums')) == len(MU), str(len(MU)))
ok('web page routes', len(js('routes')) == len(V)*(len(V)-1)//2, 'if this fails, run scripts/map_routes.py')
ok('web page legs', all(js('parks')[idx[a]]['legs'][idx[b]] == [LEGM[a, b], LEGH[a, b]] for a in V for b in V if a != b))
X = DIST/'2027_MLB_all_ballparks_with_quirky_museums.xlsx'
if shutil.which('soffice'):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['soffice', '--headless', '--convert-to', 'xlsx', '--outdir', d, str(X)], check=True, capture_output=True, timeout=1500)
        w = openpyxl.load_workbook(Path(d)/X.name, data_only=True, read_only=True); err = 0
        for s in w: err += sum(isinstance(c, str) and c.startswith('#') and c != '#' for r in s.iter_rows(values_only=True) for c in r)
        ok('workbook formulas', err == 0, f'{err} errors')
        p = w['Trip Planner']; a, b = p['E4'].value.date(), p['E5'].value.date()
        want = sum(x.spacing == 'Back-to-back OK' and S.ld[x.gi[0]] >= a and S.ld[x.gi[2]] <= b for x in IT.itertuples())
        ok('workbook match count', p['J5'].value == want, f"{p['J5'].value:,} for {a} to {b}")
else: print('skip workbook formulas (LibreOffice not installed). Open the file in Excel to check it.')
sys.exit(f'{len(fail)} checks failed' if fail else 0)
