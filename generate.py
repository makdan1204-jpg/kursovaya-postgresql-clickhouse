import argparse,csv,random
from datetime import date,timedelta
from pathlib import Path
def generate(n,path):
    rng=random.Random(20261216); path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf8') as f:
        out=csv.writer(f)
        for i in range(1,n+1):
            typ=rng.choices(['view','search','cart','purchase'],[60,25,10,5])[0]
            out.writerow([i,date(2026,9,2)+timedelta(days=rng.randrange(90)),rng.randint(1,max(1,n//100)),typ,rng.choice(['RU','US','PL','DE','FR','GB','KZ','TR']),rng.choice(['mobile','desktop','tablet']),rng.randint(20,5000),rng.randint(199,9999) if typ=='purchase' else 0,'source='+rng.choice(['search','direct','ads'])])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rows',type=int,default=1000000);p.add_argument('--out',default='data/events.csv');x=p.parse_args();generate(x.rows,x.out)
