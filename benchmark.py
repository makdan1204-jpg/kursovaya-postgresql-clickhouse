import argparse,csv,json,time,statistics,hashlib,os
from pathlib import Path
from datetime import date
import psycopg,clickhouse_connect
QUERIES=["SELECT event_day,count(*) FROM events WHERE event_day >= '2026-11-01' GROUP BY event_day ORDER BY event_day", "SELECT event_day,count(DISTINCT user_id) FROM events WHERE event_day >= '2026-11-01' GROUP BY event_day ORDER BY event_day", "SELECT event_day,event_type,count(*) FROM events WHERE event_day >= '2026-11-24' GROUP BY event_day,event_type ORDER BY event_day,event_type", "SELECT country,count(*),sum(duration_ms) FROM events GROUP BY country ORDER BY country", "SELECT event_day,sum(revenue_cents) FROM events WHERE event_type='purchase' GROUP BY event_day ORDER BY event_day", "SELECT event_id,event_day,event_type FROM events WHERE user_id=1 ORDER BY event_day DESC,event_id DESC LIMIT 50"]
def timed(fn):
    t=time.perf_counter(); result=fn();return result,time.perf_counter()-t
def main():
    p=argparse.ArgumentParser();p.add_argument('--csv',default='data/events.csv');p.add_argument('--out',default='results');p.add_argument('--repeats',type=int,default=5);x=p.parse_args();out=Path(x.out);out.mkdir(parents=True,exist_ok=True)
    pg=psycopg.connect(os.getenv('PG_DSN','host=127.0.0.1 port=55432 dbname=bench user=bench password=bench_local_only'),autocommit=True)
    ch=clickhouse_connect.get_client(host=os.getenv('CH_HOST','127.0.0.1'),port=int(os.getenv('CH_PORT','8123')),database='bench',username='bench',password=os.getenv('CH_PASSWORD','bench_local_only'),settings={'max_threads':2,'use_query_cache':0})
    def pq(q):return pg.execute(q).fetchall()
    def cq(q):return ch.query(q).result_rows
    pg.execute('DROP TABLE IF EXISTS events');ch.command('DROP TABLE IF EXISTS events SYNC');pg.execute(Path('sql/postgres.sql').read_text());ch.command(Path('sql/clickhouse.sql').read_text())
    def loadpg():
        with pg.cursor() as c, c.copy('COPY events FROM STDIN WITH CSV') as copy,open(x.csv,'rb') as f:
            while block:=f.read(1048576):copy.write(block)
    def loadch():
        with open(x.csv,encoding='utf8',newline='') as f:
            batch=[]
            for r in csv.reader(f):
                batch.append([int(r[0]),date.fromisoformat(r[1]),int(r[2]),*r[3:6],int(r[6]),int(r[7]),r[8]])
                if len(batch)==20000:ch.insert('events',batch);batch=[]
            if batch:ch.insert('events',batch)
    _,pt=timed(loadpg);_,ct=timed(loadch)
    def indexes():
        for q in ['CREATE UNIQUE INDEX events_id ON events(event_id)','CREATE INDEX events_user_day ON events(user_id,event_day DESC,event_id DESC)','CREATE INDEX events_day ON events USING BRIN(event_day)','ANALYZE events']:pg.execute(q)
    _,it=timed(indexes)
    n=pq('SELECT count(*) FROM events')[0][0];assert n==cq('SELECT count(*) FROM events')[0][0] and n>0
    raw=[];summary=[]
    for i,q in enumerate(QUERIES,1):
        h=q.replace('count(DISTINCT user_id)','uniqExact(user_id)');assert pq(q)==cq(h),(i,'different results')
        times={'postgresql':[],'clickhouse':[]}
        for j in range(x.repeats):
            for name,fn,sql in [('postgresql',pq,q),('clickhouse',cq,h)]:
                _,s=timed(lambda:fn(sql));times[name].append(s*1000);raw.append([i,name,j+1,s*1000])
        for name,v in times.items():summary.append([i,name,statistics.median(v),statistics.stdev(v) if len(v)>1 else 0])
    def save(name,header,rows):
        with (out/name).open('w',newline='') as f:wr=csv.writer(f);wr.writerow(header);wr.writerows(rows)
    save('raw.csv',['query','db','repeat','ms'],raw);save('summary.csv',['query','db','median_ms','stdev_ms'],summary)
    ch.command('OPTIMIZE TABLE events FINAL');pgsize=pq("SELECT pg_table_size('events'),pg_indexes_size('events'),pg_total_relation_size('events')")[0];chs=cq("SELECT sum(bytes_on_disk),sum(data_compressed_bytes),sum(data_uncompressed_bytes) FROM system.parts WHERE database='bench' AND table='events' AND active")[0]
    digest=hashlib.sha256()
    with open(x.csv,'rb') as f:
        while block:=f.read(1048576):digest.update(block)
    meta=dict(rows=n,sha256=digest.hexdigest(),pg_copy_s=pt,pg_indexes_s=it,pg_ready_s=pt+it,ch_insert_s=ct,pg_rows_per_s=n/pt,ch_rows_per_s=n/ct,pg_table_bytes=pgsize[0],pg_index_bytes=pgsize[1],pg_total_bytes=pgsize[2],ch_disk_bytes=chs[0],ch_compressed_bytes=chs[1],ch_uncompressed_bytes=chs[2],ch_compression_ratio=chs[2]/chs[1] if chs[1] else None)
    (out/'metadata.json').write_text(json.dumps(meta,indent=2))
    changes=[]
    original=pq('SELECT device FROM events WHERE event_id=1')[0][0]
    assert cq('SELECT device FROM events WHERE event_id=1') == [(original,)]
    new_device='desktop' if original == 'tablet' else 'tablet'
    for label,p_sql,c_sql,check,expected in [('update',f"UPDATE events SET device='{new_device}' WHERE event_id=1",f"ALTER TABLE events UPDATE device='{new_device}' WHERE event_id=1 SETTINGS mutations_sync=2",f"SELECT count(*) FROM events WHERE event_id=1 AND device='{new_device}'",1),('delete','DELETE FROM events WHERE event_id=1','ALTER TABLE events DELETE WHERE event_id=1 SETTINGS mutations_sync=2','SELECT count(*) FROM events WHERE event_id=1',0)]:
        for name,fn,sql,read in [('postgresql',pg.execute,p_sql,pq),('clickhouse',ch.command,c_sql,cq)]:
            _,s=timed(lambda:fn(sql));assert read(check)[0][0]==expected;changes.append([label,name,s*1000])
    save('mutations.csv',['operation','db','ms'],changes);pg.close();ch.close()
if __name__=='__main__':main()
