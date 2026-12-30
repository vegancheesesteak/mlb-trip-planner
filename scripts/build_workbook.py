"""Writes the Excel planner to dist/. Excel fills in the formula results when the file is opened."""
from tripdata import *
import openpyxl
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.formatting.rule import FormulaRule
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.utils import get_column_letter as CL
Q=[(r.ballpark,r.museum,r.whats_odd,r.where,r.before_you_go,r.proof,r.proof_url) for r in MU.itertuples()]; TBDN=int(S.tbd.sum()); SPAN=f'{S.ld.min():%b} {S.ld.min().day} to {S.ld.max():%b} {S.ld.max().day}, {S.ld.max().year}'
D0=min(dt.date(SEASON,6,d) for d in range(8,15) if dt.date(SEASON,6,d).weekday()==3)  # second Thursday of June
IT=pd.read_pickle(BUILD/'itineraries.pkl'); G=list(S.itertuples())
NAVY,INK='17324D','202D3B'
HF=Font(name='Arial',bold=True,color='FFFFFF',size=10); HX=PatternFill('solid',fgColor=NAVY)
def F(**k): k.setdefault('size',10); k.setdefault('color',INK); return Font(name='Arial',**k)
BF=F(); fill=lambda c:PatternFill('solid',fgColor=c)
s=Side(style='thin',color='C9D3DD'); BOX=Border(top=s,bottom=s,left=s,right=s)
CEN=Alignment(horizontal='center',vertical='center',wrap_text=True); TOP=Alignment(wrap_text=True,vertical='top')
lt=lambda g:'TBD' if g.tbd else g.local.strftime('%I:%M %p').lstrip('0')
def hdr(w,r,n,h=33,c0=1):
    for j,x in enumerate(n,c0):
        c=w.cell(r,j,x); c.font=HF; c.fill=HX; c.alignment=CEN
    w.row_dimensions[r].height=h
def wid(w,l):
    for j,x in enumerate(l,1): w.column_dimensions[CL(j)].width=x
LB=sorted(set(LABEL.values())); assert set(LB)=={q[0] for q in Q}, set(LB)-{q[0] for q in Q}
DF='ddd mmm d, yyyy'; wb=openpyxl.Workbook(); wb._sheets=[]
N=['Trip Planner','Quirky Museums','Game Calendar','Verification Log']+list(MONTHS)+['All Itineraries','Games (Local)','Leg Distances','Methodology']
W={n:wb.create_sheet(n) for n in N}
def stops(x):
    v=[]
    for vid,i in zip(x.vids,x.gi): g=G[i]; v+=[g.ld,lt(g),LABEL[vid],g.away]
    return v
for m in MONTHS:
    w=W[m]; hdr(w,1,[f'{a} {i}' if a in('Stadium','Opponent') else f'Game {i} {a}' for i in(1,2,3) for a in('local date','local time','Stadium','Opponent')]+['Leg 1 road miles','Leg 1 drive hours','Leg 2 road miles','Leg 2 drive hours','Total road miles','Total drive hours','Longest leg (hours)','TBD start times','Game spacing'])
    q=IT[IT.month==m].sort_values(['spacing','H','M'])
    for n,x in enumerate(q.itertuples(),2):
        for j,z in enumerate(stops(x)+[x.m1,x.h1,x.m2,x.h2,x.M,x.H,x.maxleg,x.ntbd,x.spacing],1): w.cell(n,j,z)
        for j in(1,5,9): w.cell(n,j).number_format=DF
    wid(w,[17,10,24,20]*3+[9]*7+[8,18]); w.freeze_panes='E2'; w.auto_filter.ref=f'A1:U{len(q)+1}'
# games
w=W['Games (Local)']; hdr(w,1,['Calendar key','Ballpark','Local date','Local start time','Opponent','Calendar label','Venue','Official start (UTC)'])
SS=S.sort_values(['ld','label','gn']).reset_index(drop=True); dh=SS.groupby(['vid','ld']).gn.transform('max')
for g in SS.itertuples():
    r=g.Index+2; first=g.gn==1; two=dh[g.Index]>1
    for j,z in enumerate([f'=B{r}&"|"&C{r}' if first else None,g.label,g.ld,lt(g),g.away,f'vs {ABBR[g.away]}\n'+('DH ' if two and first else '')+lt(g),g.venue,g.utc.strftime('%Y-%m-%d %H:%M')],1): w.cell(r,j,z)
    w.cell(r,3).number_format=DF
GN=len(SS)+1; wid(w,[34,26,18,14,24,14,30,18]); w.freeze_panes='B2'; w.auto_filter.ref=f'A1:H{GN}'
# legs
w=W['Leg Distances']; hdr(w,1,['From ballpark','To ballpark','Road miles (OSRM)','Drive hours (OSRM)','Original workbook miles','Original workbook hours']); r=2
for a in sorted(V,key=LABEL.get):
    for b in sorted(V,key=LABEL.get):
        if a!=b:
            for j,z in enumerate([f'{LABEL[a]} ({VENUE[a]})',f'{LABEL[b]} ({VENUE[b]})',LEGM[a,b],LEGH[a,b],*KNOWN.get(frozenset((a,b)),(None,None))],1): w.cell(r,j,z)
            r+=1
wid(w,[46,46,12,12,12,12]); w.freeze_panes='C2'; w.auto_filter.ref=f'A1:F{r-1}'
w.cell(r+1,1,'Source: OSRM routing on OpenStreetMap road data, queried 21 Nov 2026. Free-flow driving: no traffic, stops or border waits.').font=F(italic=True,size=9)
# all itineraries
w=W['All Itineraries']; TP="'Trip Planner'!"
hdr(w,1,['Month']+[x for i in(1,2,3) for x in(f'Game {i} local date',f'Game {i} time',f'Stadium {i}',f'Opponent {i}')]+['Leg 1 miles','Leg 1 hours','Leg 2 miles','Leg 2 hours','Total miles','Total drive hours','Longest leg (h)','Days at stop 1','Days at stop 2','Trip span (days)','TBD start times','Fits planner?','Running match count','Game spacing'],45)
A=IT.sort_values(['H','M']).reset_index(drop=True); AN=len(A)+1
for x in A.itertuples():
    n=x.Index+2; d=[G[i].ld for i in x.gi]
    v=[x.month]+stops(x)+[x.m1,x.h1,x.m2,x.h2,x.M,x.H,x.maxleg,(d[1]-d[0]).days,(d[2]-d[1]).days,(d[2]-d[0]).days+1,x.ntbd,
     f'=AND(B{n}>={TP}$E$4,J{n}<={TP}$E$5,OR({TP}$E$6="",S{n}<={TP}$E$6),OR({TP}$E$7="",T{n}<={TP}$E$7),OR({TP}$E$8="",D{n}={TP}$E$8,H{n}={TP}$E$8,L{n}={TP}$E$8),OR({TP}$E$9="No",X{n}=0),AA{n}=IF({TP}$E$10="No","Rest day required","Back-to-back OK"))',
     '=N(Y2)' if n==2 else f'=Z{n-1}+N(Y{n})',x.spacing]
    for j,z in enumerate(v,1): w.cell(n,j,z)
    for j in(2,6,10): w.cell(n,j).number_format=DF
wid(w,[12]+[16,10,24,20]*3+[8]*4+[9]*3+[8]*4+[9,9,18]); w.freeze_panes='D2'; w.auto_filter.ref=f'A1:AA{AN}'
# museums
w=W['Quirky Museums']; w.sheet_view.showGridLines=False
w['A1']='Quirky museums near each ballpark'; w['A1'].font=F(bold=True,size=14,color=NAVY)
w['A2']='Feeds the Quirky museums column in the Trip Planner. To add one, fill in columns A and B on the next empty row (through row 400), using the exact ballpark name from column J, and put Yes in column H to show it in the planner.'
w['A3']=f'Every museum here has proof from {MUSEUMS_CHECKED.year}, or a live website of its own. "Own site" and "Article" are stronger; "Listing" (Yelp, Tripadvisor, directories) is weaker, so check those first. Hours change: confirm all of them before you go.'
for c in('A2','A3'): w[c].font=F(italic=True,size=9,color='555555')
hdr(w,5,['Ballpark','Museum','What\'s odd about it','Where','Before you go','Proof it is open (found by '+day(MUSEUMS_CHECKED)+')','Link','In planner?'])
from openpyxl.styles import Border
seen={}
for r,q in enumerate(Q,6):
    for j,z in enumerate(q,1):
        c=w.cell(r,j,z or None); c.font=BF; c.alignment=TOP; c.border=BOX
    seen[q[0]]=seen.get(q[0],0)+1; c=w.cell(r,8,'Yes' if seen[q[0]]<=3 else 'No'); c.font=F(color='0000FF'); c.alignment=CEN; c.border=BOX; c.fill=fill('FFF2CC')
    if q[5].startswith('Listing'): w.cell(r,6).fill=fill('FFF2CC')
    if q[6]: c=w.cell(r,7); c.hyperlink=q[6]; c.value='Open source'; c.font=F(color='0563C1',underline='single')
    w.row_dimensions[r].height=30
hdr(w,5,['Ballpark','Abbr.','Planner text (formula)','Museums'],c0=10)
sh=dict(ABBR); sh.update({'Athletics (Sacramento)':'ATH-SAC','Athletics (Las Vegas)':'ATH-LV'})
for r,l in enumerate(LB,6):
    w.cell(r,10,l); w.cell(r,11,sh[l]); w[f'L{r}']=ArrayFormula(f'L{r}',f'=K{r}&": "&_xlfn.TEXTJOIN("; ",TRUE,IF(($A$6:$A$400=J{r})*($H$6:$H$400="Yes"),$B$6:$B$400,""))&IF(COUNTIF($A$6:$A$400,J{r})>COUNTIFS($A$6:$A$400,J{r},$H$6:$H$400,"Yes")," (+"&(COUNTIF($A$6:$A$400,J{r})-COUNTIFS($A$6:$A$400,J{r},$H$6:$H$400,"Yes"))&" more)","")'); w[f'M{r}']=f'=COUNTIF($A$6:$A$400,J{r})'
    for j in(10,11,12,13): c=w.cell(r,j); c.font=BF; c.alignment=TOP; c.border=BOX
wid(w,[25,38,48,38,44,44,14,11,3,25,10,80,10]); w.freeze_panes='C6'; dv=DataValidation(type='list',formula1='"Yes,No"',allow_blank=True); w.add_data_validation(dv); dv.add('H6:H400'); w.auto_filter.ref=f'A5:H{5+len(Q)}'; QE=5+len(LB)
r=len(Q)+8
# planner
w=W['Trip Planner']; w.sheet_view.showGridLines=False
w['B1']=f'{SEASON} Three-Ballpark Trip Planner: all 30 clubs, full season'; w['B1'].font=F(bold=True,size=16,color=NAVY)
w['B2']='Edit the yellow cells. Lists every itinerary whose three games fall inside your dates (local dates), shortest total drive first. Schedule pulled '+day(PULLED)+'.'; w['B2'].font=F(italic=True,color='555555')
for k,(a,v,n) in enumerate([('Trip start date',D0,'Season: '+SPAN),('Trip end date',D0+dt.timedelta(10),'Your last available day'),('Max total drive hours',None,'Blank = no limit'),('Max drive hours per leg',None,'Blank = no limit (6 keeps every leg to a half-day drive)'),('Must include ballpark',None,'Pick from the list, or leave blank'),('Only fully-timed itineraries?','No','"Yes" hides itineraries with any start time still TBD'),('Allow games on consecutive days?','Yes','"No" = at least one free day between games')],4):
    w.merge_cells(start_row=k,start_column=2,end_row=k,end_column=4); w.cell(k,2,a).font=F(bold=True)
    c=w.cell(k,5,v); c.font=F(bold=True,size=11,color='0000FF'); c.fill=fill('FFF2CC'); c.border=BOX; c.alignment=CEN
    w.cell(k,6,n).font=F(italic=True,size=9,color='777777')
for c,f in(('E4',DF),('E5',DF),('E6','0.0'),('E7','0.0')): w[c].number_format=f
for d,r in[(DataValidation(type='date',operator='between',formula1=f'DATE({SEASON},3,1)',formula2=f'DATE({SEASON},10,31)',showErrorMessage=True,error=f'Enter a {SEASON} date'),'E4:E5'),(DataValidation(type='decimal',operator='greaterThan',formula1='0',allow_blank=True),'E6:E7'),(DataValidation(type='list',formula1=f"'Quirky Museums'!$J$6:$J${QE}",allow_blank=True),'E8'),(DataValidation(type='list',formula1='"Yes,No"'),'E9:E10')]: w.add_data_validation(d); d.add(r)
for r,(a,f) in enumerate([('Window length (days)','=E5-E4+1'),('Matching itineraries',f"='All Itineraries'!Z{AN}"),('Showing','=IF(J5>150,"First 150 (shortest drives)","All")')],4):
    w.cell(r,9,a).font=F(bold=True); c=w.cell(r,10,f); c.font=F(bold=True,size=12 if r<6 else 10,color=NAVY); c.alignment=Alignment(horizontal='left')
w['E11']='=IF(E5<E4,"End date is before start date",IF(J5=0,"No itineraries fit - widen the dates or relax filters",""))'; w['E11'].font=F(bold=True,color='C00000')
w['B12']='"Days at stop" = days between games. Spare days = unused days in your window. Green = 2+ days. Long legs assume continuous driving. Museums: top picks per city; "+N more" and hours are on the Quirky Museums tab.'; w['B12'].font=F(italic=True,size=9,color='555555')
R0=13; hdr(w,R0,['#','Drive hrs (total)','Longest leg (h)','Miles','Game 1','Stop 1 (time · opp)','Game 2','Stop 2 (time · opp)','Game 3','Stop 3 (time · opp)','Spare days before G1','Days at stop 1','Days at stop 2','Spare days after G3','Spare days total','Quirky museums'],40,2)
AI="'All Itineraries'!"; QM="'Quirky Museums'!"
for k in range(1,151):
    r=R0+k; w.cell(r,2,k); w.cell(r,19,f'=IF($B{r}>$J$5,"",MATCH($B{r},{AI}$Z$2:$Z${AN},0))')
    ix=lambda c:f'INDEX({AI}${c}$2:${c}${AN},$S{r})'; g=lambda x:f'=IF($S{r}="","",{x})'
    st=lambda a,b,c:g(f'{ix(a)}&CHAR(10)&{ix(b)}&" · vs "&{ix(c)}'); mu=lambda c:f'INDEX({QM}$L$6:$L${QE},MATCH({ix(c)},{QM}$J$6:$J${QE},0))'
    f=[g(ix('S')),g(ix('T')),g(ix('R')),g(ix('B')),st('D','C','E'),g(ix('F')),st('H','G','I'),g(ix('J')),st('L','K','M'),g(f'F{r}-$E$4'),g(f'H{r}-F{r}'),g(f'J{r}-H{r}'),g(f'$E$5-J{r}'),g(f'L{r}+O{r}'),g(mu('D')+'&CHAR(10)&'+mu('H')+'&CHAR(10)&'+mu('L'))]
    for j,z in enumerate(f,3): w.cell(r,j,z)
    for j in range(2,18):
        c=w.cell(r,j); c.font=F(size=9) if j in(2,17) else BF; c.alignment=Alignment(wrap_text=True,vertical='center',horizontal='left' if j in(7,9,11,17) else 'center')
        c.number_format='ddd mmm d' if j in(6,8,10) else '0.0' if j in(3,4) else '#,##0' if j==5 else 'General'
    w.row_dimensions[r].height=40
w.column_dimensions['S'].hidden=True; L=R0+150
w.conditional_formatting.add(f'B14:Q{L}',FormulaRule(formula=['AND($F14<>"",MOD($B14,2)=0)'],fill=PatternFill('solid',bgColor='F4F7FA')))
w.conditional_formatting.add(f'L14:P{L}',FormulaRule(formula=['AND($F14<>"",L14>=2)'],font=Font(bold=True,color='1F7A3A')))
wid(w,[2,9,13,12,24,13,31,13,31,13,31,10,9,9,10,10,102]); w.freeze_panes='A14'
w.page_setup.orientation='landscape'; w.page_setup.fitToWidth=1; w.page_setup.fitToHeight=0; w.sheet_properties.pageSetUpPr=openpyxl.worksheet.properties.PageSetupProperties(fitToPage=True); w.print_area=f'A1:Q{L}'
# calendar
w=W['Game Calendar']; w.sheet_view.showGridLines=False
w['A1']='Home games by ballpark, starting at the Trip Planner start date'; w['A1'].font=F(bold=True,size=14,color=NAVY)
w['A2']=f'Full official {SEASON} schedule. Local dates and times. Grey columns fall after your end date. DH = doubleheader.'; w['A2'].font=F(italic=True,size=9,color='555555')
hdr(w,4,['Ballpark','Home games in window']+[f'={TP}$E$4+{d}' for d in range(21)],32)
GL="'Games (Local)'!"
for j in range(3,24): w.cell(4,j).number_format='ddd mmm d'
for r,l in enumerate(LB,5):
    w.cell(r,1,l).font=F(bold=True); w.cell(r,2,f'=COUNTIFS({GL}$B$2:$B${GN},$A{r},{GL}$C$2:$C${GN},">="&{TP}$E$4,{GL}$C$2:$C${GN},"<="&{TP}$E$5)').alignment=CEN
    for j in range(3,24):
        c=w.cell(r,j,f'=IFERROR(INDEX({GL}$F$2:$F${GN},MATCH($A{r}&"|"&{CL(j)}$4,{GL}$A$2:$A${GN},0)),"")'); c.font=F(size=9); c.alignment=CEN; c.border=BOX
    w.row_dimensions[r].height=28
w.conditional_formatting.add('C5:W35',FormulaRule(formula=[f'C$4>{TP}$E$5'],fill=PatternFill('solid',bgColor='E7E7E7'),font=Font(color='9A9A9A'),stopIfTrue=True))
w.conditional_formatting.add('C5:W35',FormulaRule(formula=['C5<>""'],fill=PatternFill('solid',bgColor='D9EFE3')))
wid(w,[26,10]+[10.5]*21); w.freeze_panes='C5'
# log
w=W['Verification Log']; w.sheet_view.showGridLines=False; w['A1']='Data sources and verification'; w['A1'].font=F(bold=True,size=14,color=NAVY)
hdr(w,3,['Check','Result','Status']); b=IT.spacing=='Back-to-back OK'; cnt=lambda p:sum(q[5].startswith(p) for q in Q); nc=cnt('Listing'); assert cnt('Own site')+cnt('Article')+nc==len(Q)
for r,(a,t,z) in enumerate([
('Schedule',f'MLB Stats API (statsapi.mlb.com), pulled {day(PULLED)} and not refreshed since. {len(S):,} games, {SPAN}. Start times may have been set or changed since then; confirm on MLB.com.','NOTE'),
*([('Labor contract','The players\' contract was due to expire 1 Dec 2026. Check for any effect on the 2027 season before booking.','CAUTION')] if SEASON==2027 else []),
('Venues','; '.join(f'{LABEL[v]}: {len(x)} games at {VENUE[v]}, {x.ld.min():%b} {x.ld.min().day} to {x.ld.max():%b} {x.ld.max().day}' for v in V if (PK.team_id==PK.set_index("venue_id").team_id[v]).sum()>1 for x in [S[S.vid==v]] if len(x))+'. Each is a separate stop.','NOTE'),
('Start times',f'{TBDN} of {len(S):,} games were still TBD when the schedule was pulled.','NOTE'),
('Road distances','OSRM routing on OpenStreetMap roads, all 930 directed legs. No traffic, stops or border waits.','OK'),
('Drive cap',f'None in the data; set it in the Trip Planner. {int((IT[b].maxleg<=6).sum())} back-to-back itineraries keep every leg to 6 h or less.','NOTE'),
('Itineraries',f'{len(IT):,} total: {int(b.sum()):,} with games 1-3 days apart and {int((~b).sum()):,} with at least one free day between games. One set of dates per 3-ballpark combination, per month, per spacing option.','OK'),
('Feasibility rule','Game start + 3 h + drive <= next game start. TBD treated as 7:10 PM when leaving and 1:10 PM when arriving. No overnight rest is assumed.','CAUTION'),
('Quirky museums',f'{len(Q)} museums across all {len(LB)} ballparks, researched to {day(MUSEUMS_CHECKED)}. Each has {MUSEUMS_CHECKED.year}-dated proof or a live site: {cnt("Own site")} from the museum itself, {cnt("Article")} from articles or guides, {nc} from listings only (the weakest kind). None was phoned or visited, and {SEASON} hours are not confirmed.','CAUTION')]+[('Museums left out: '+a.lower(),t,'NOTE') for a,t in LEFT],4):
    w.cell(r,1,a).font=F(bold=True); w.cell(r,2,t).font=BF; c=w.cell(r,3,z); c.font=F(bold=True); c.fill=fill({'OK':'E2F0D9','NOTE':'DDEBF7','CAUTION':'FFF2CC'}[z]); c.alignment=CEN
    w.cell(r,1).alignment=w.cell(r,2).alignment=TOP; w.row_dimensions[r].height=46 if len(t)>270 else 32
wid(w,[34,130,12])
w=W['Methodology']
for r,t in enumerate(['Dates and times are each ballpark\'s local time. "TBD" = start time not set by MLB when the schedule was pulled ('+day(PULLED)+').','Date choice for each combination: lowest total drive time (best stop order), then shortest span, then earliest date. All three games fall in the same month tab.','Game spacing: "Back-to-back OK" = games 1-3 days apart. "Rest day required" = 2-4 days apart. The planner switch picks which set to show.','Drive times are OSRM free-flow estimates. Check routes in a mapping service before booking.','Quirky museums: chosen for odd subjects near each ballpark\'s city; some are in suburbs. The planner column looks them up from the Quirky Museums tab, so edits there flow through.'],1):
    c=w.cell(r,1,t); c.font=BF; c.alignment=TOP
wid(w,[140]); wb.active=0; wb.calculation.fullCalcOnLoad=True; wb.save(WORKBOOK); print(AN,len(Q),nc)
