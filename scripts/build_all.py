"""Rebuilds everything from data/: checks the data, finds itineraries, then writes the web page data, workbook and zip."""
import shutil, subprocess, sys, zipfile
from tripdata import DIST, ROOT, SITE
def run(name): print('\n==', name); subprocess.run([sys.executable, ROOT/'scripts'/name], check=True)
for s in ('tripdata.py', 'itineraries.py', 'web_data.py', 'build_workbook.py'): run(s)
z = DIST/'2027-ballpark-road-trip.zip'
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
    for p in sorted(SITE.rglob('*')):
        if p.is_file(): f.write(p, 'ballpark-road-trip/'+str(p.relative_to(SITE)))
print('\nWrote', z.name)
run('verify.py')
