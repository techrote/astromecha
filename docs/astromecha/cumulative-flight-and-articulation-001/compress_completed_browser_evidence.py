"""Losslessly compress stable completed prior browser JSON evidence only."""
from pathlib import Path
import datetime,gzip,hashlib,json,os,shutil,subprocess,time
base=Path('/workspace/scratch/db9bd5c0137d/evidence').resolve()
index_path=Path('/workspace/scratch/d38eda49f78b/prior-browser-evidence-compression-index.json')
target_reclaimed=1_400_000_000
index={'schema':1,'scope':'Completed prior browser-44086ac and browser-485c1d2 evidence only; no Git checkout, source, commits, recordings or already-compressed files touched','authorization':'Root technical director authorised bounded verified lossless compression during cumulative integration','started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'target_reclaimed_bytes':target_reclaimed,'reclaimed_bytes':0,'files':[],'skipped':[]}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write_index():
 tmp=index_path.with_suffix('.json.next')
 with tmp.open('w') as f:
  json.dump(index,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 tmp.replace(index_path)
paths=sorted([p for group in ('browser-44086ac','browser-485c1d2') for p in (base/group).glob('*/evidence/run.json')],key=lambda p:p.stat().st_size)
for p in paths:
 if index['reclaimed_bytes']>=target_reclaimed:break
 p=p.resolve();s=p.stat();dst=p.with_suffix('.json.gz');tmp=p.with_suffix('.json.gz.incomplete')
 if p.is_symlink() or base not in p.parents or dst.exists() or tmp.exists() or time.time()-s.st_mtime<1800:
  index['skipped'].append({'path':str(p),'reason':'not eligible stable uncompressed prior evidence'});continue
 active=subprocess.run(['lsof','--',str(p)],capture_output=True,text=True)
 if active.returncode==0:
  index['skipped'].append({'path':str(p),'reason':'currently open by a process'});continue
 original_hash=hashlib.sha256()
 try:
  with p.open('rb') as src,tmp.open('wb') as raw:
   with gzip.GzipFile(filename='',mode='wb',fileobj=raw,compresslevel=6,mtime=0) as compressed:
    while chunk:=src.read(4*1024*1024):
     if shutil.disk_usage(base).free<20*1024*1024:raise RuntimeError('Not enough free space for safe bounded compression')
     original_hash.update(chunk);compressed.write(chunk)
   raw.flush();os.fsync(raw.fileno())
  digest=original_hash.hexdigest();roundtrip=hashlib.sha256()
  with gzip.open(tmp,'rb') as src:
   while chunk:=src.read(4*1024*1024):roundtrip.update(chunk)
  after=p.stat()
  stable=(s.st_ino,s.st_size,s.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns)
  if not stable or sha(p)!=digest or roundtrip.hexdigest()!=digest:raise RuntimeError('Source changed or gzip roundtrip failed; raw evidence retained')
  compressed_hash=sha(tmp);tmp.replace(dst)
  row={'original_path':str(p),'original_bytes':s.st_size,'original_mtime_ns':s.st_mtime_ns,'original_mtime_utc':datetime.datetime.fromtimestamp(s.st_mtime,datetime.timezone.utc).isoformat(),'original_sha256':digest,'compressed_path':str(dst),'compressed_bytes':dst.stat().st_size,'compressed_sha256':compressed_hash,'roundtrip_sha256':roundtrip.hexdigest(),'roundtrip_matches_original':True,'source_unchanged_during_compression':stable,'source_rehashed_before_removal':True,'lsof_found_no_active_open_handles':True,'raw_duplicate_removed':False}
  index['files'].append(row);write_index()
  # Source is deleted only after verified replacement and durable index exist.
  p.unlink();row['raw_duplicate_removed']=True;row['completed_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
  index['reclaimed_bytes']+=s.st_size-row['compressed_bytes'];write_index()
  print(json.dumps({'path':str(p),'compressed_bytes':row['compressed_bytes'],'reclaimed_total_bytes':index['reclaimed_bytes']}),flush=True)
 except Exception as e:
  if tmp.exists():tmp.unlink()
  index['error']=repr(e);write_index();raise
index['completed_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();index['free_bytes_after']=shutil.disk_usage(base).free;write_index()
print(json.dumps({'status':'COMPLETE','files':len(index['files']),'reclaimed_bytes':index['reclaimed_bytes'],'free_bytes':index['free_bytes_after'],'index':str(index_path)}),flush=True)
