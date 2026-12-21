"""Refresh public, aggregated GB Capacity Market intelligence from the NESO CMU register."""
import argparse, json, hashlib, re
from datetime import date
from pathlib import Path
from urllib.request import urlopen, Request
from io import BytesIO
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESOURCE = '25a5fa2e-873d-41c5-8aaf-fbc2b06d79e6'
PORTAL = 'https://www.neso.energy/data-portal/capacity-market-register/capacity_market_unit_cmu'
A,E,M,F,Y,C,D,I,T,S,V,L = (
 'Capacity Agreement Awarded','CMU confirmed entry into Auction','Auction Acquired Capacity Obligation',
 'Primary Fuel Type','Delivery Year','Connection or DSR Capacity','De Rated Capacity',
 'Unique Agreement Identifier','Capacity Agreement has been Terminated','Has Capacity Agreement been Suspended',
 'Delivery Years for which Agreement Valid','Duration of Capacity Agreement Awarded')
def get(url):
    with urlopen(Request(url,headers={'User-Agent':'GB-Capacity-Market-Tracker/1.0'}),timeout=120) as r:
        return r.read()
def fetch():
    meta=json.loads(get('https://api.neso.energy/api/3/action/resource_show?id='+RESOURCE))
    if not meta.get('success'): raise ValueError('NESO resource metadata unavailable')
    url=meta['result']['url']
    match=re.search(r'cmu_(\d{8})\.csv',url,re.I)
    if not match: raise ValueError('Cannot establish source snapshot date: '+url)
    stamp=match[1]; return get(url), f'{stamp[:4]}-{stamp[4:6]}-{stamp[6:]}'
def analyse(blob, snapshot):
    raw=pd.read_csv(BytesIO(blob),low_memory=False)
    required=[A,E,M,F,Y,C,D,I,T,S,V,L,'Type','CMU ID','Application ID','Auction Name']
    if not set(required)<=set(raw) or len(raw)<1000: raise ValueError('Incomplete or changed source schema')
    df=raw[required].copy()
    for col in df.select_dtypes(include=['object','string']):
        df[col]=df[col].str.strip().replace('',None)
    for col in [M,C,D,L,Y]: df[col]=pd.to_numeric(df[col],errors='raise')
    if not df[Y].notna().all(): raise ValueError('Missing delivery year')
    df['fuel']=df[F].fillna('Unknown')
    primary=df[df.Type.ne('ST')].copy()
    awards=primary[primary[A].eq('Yes')].copy()
    assert awards[I].notna().all() and awards[I].is_unique
    assert awards[M].notna().all() and awards[M].ge(0).all()
    assert not primary[primary.Type.eq('T-4')].duplicated(['Auction Name','Application ID']).any()
    primary['entered']=primary[E].eq('Yes')
    primary['known']=primary.entered & primary[A].isin(['Yes','No'])
    primary['success']=primary.entered & primary[A].eq('Yes')
    primary['award_mw']=primary[M].where(primary[A].eq('Yes'),0)
    primary['pair']=primary.entered & primary[C].gt(0) & primary[D].notna()
    primary['declared_mw']=primary[C].where(primary.pair,0)
    primary['derated_mw']=primary[D].where(primary.pair,0)
    metrics=primary.groupby(['Type',Y,'fuel'],dropna=False).agg(
      records=(A,'size'),entrants=('entered','sum'),known=('known','sum'),successful=('success','sum'),
      awarded_mw=('award_mw','sum'),pairs=('pair','sum'),declared_mw=('declared_mw','sum'),derated_mw=('derated_mw','sum')).reset_index().rename(columns={'Type':'auction',Y:'year'})
    scheduled=awards.assign(year=awards[V].str.findall(r'\d{4}/\d{4}'))
    mismatch=scheduled.year.str.len().ne(scheduled[L])
    expanded=scheduled.explode('year').dropna(subset=['year']).copy()
    assert not expanded.duplicated([I,'year']).any()
    expanded['unflagged_mw']=expanded[M].where(~expanded[T].eq('Yes') & expanded[S].isna(),0)
    forward=expanded.groupby(['year','fuel']).agg(original_mw=(M,'sum'),unflagged_mw=('unflagged_mw','sum')).reset_index()
    assert abs(metrics.awarded_mw.sum()-awards[M].sum())<1e-5
    known=int(primary.known.sum()); successes=int(primary.success.sum())
    zero=int(awards[M].eq(0).sum()); entry_no=awards[awards[E].eq('No')]
    quality=dict(records=len(raw),attributes=len(raw.columns),distinct_cmus=int(raw['CMU ID'].nunique()),distinct_applications=int(raw['Application ID'].nunique()),identical_rows=int(raw.duplicated().sum()),secondary_records=int(df.Type.eq('ST').sum()),primary_records=len(primary),primary_awards=len(awards),award_entry_no=len(entry_no),award_entry_no_mw=float(entry_no[M].sum()),zero_mw_awards=zero,duration_mismatches=int(mismatch.sum()),unknown_outcomes=int(primary[A].isna().sum()),confirmed_known=known,confirmed_successful=successes,success_pct=100*successes/known,positive_mw_success_pct=100*int((primary.success & primary[M].gt(0)).sum())/known)
    def rows(frame): return json.loads(frame.to_json(orient='records',double_precision=9))
    return dict(schema_version=1,snapshot=snapshot,source=PORTAL,source_sha256=hashlib.sha256(blob).hexdigest(),quality=quality,metrics=rows(metrics),forward=rows(forward))
def main():
    p=argparse.ArgumentParser();p.add_argument('--csv',type=Path);p.add_argument('--snapshot');a=p.parse_args()
    if a.csv:
        if not a.snapshot: p.error('--snapshot required with --csv')
        date.fromisoformat(a.snapshot);blob=a.csv.read_bytes();snapshot=a.snapshot
    else: blob,snapshot=fetch()
    result=analyse(blob,snapshot)
    target=ROOT/'data'; archive=target/'snapshots';archive.mkdir(parents=True,exist_ok=True)
    latest=target/'latest.json'
    if latest.exists() and json.loads(latest.read_text())['snapshot']>snapshot: raise ValueError('Refusing to replace newer snapshot')
    prior=sorted(x for x in archive.glob('*.json') if x.stem<snapshot)
    if prior:
        old=json.loads(prior[-1].read_text())
        oldq=old['quality'];newq=result['quality']
        def total(d,key): return sum(r[key] for r in d['metrics'])
        result['comparison']={'previous_snapshot':old['snapshot'],'records_change':newq['records']-oldq['records'],'primary_awards_change':newq['primary_awards']-oldq['primary_awards'],'original_awards_mw_change':round(total(result,'awarded_mw')-total(old,'awarded_mw'),6),'success_pp_change':round(newq['success_pct']-oldq['success_pct'],6)}
    body=json.dumps(result,indent=2,allow_nan=False)+'\n'
    path=archive/(snapshot+'.json')
    if path.exists() and path.read_text()!=body: raise ValueError('Existing dated snapshot differs; investigate before replacing archive')
    path.write_text(body);latest.write_text(body)
    print(json.dumps(result['quality'],indent=2))
if __name__=='__main__': main()
