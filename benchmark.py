import argparse,json,pathlib,tempfile,time
from apex import run
p=argparse.ArgumentParser(); p.add_argument('manifest'); p.add_argument('--output',default='benchmark-results.json'); a=p.parse_args(); manifest=pathlib.Path(a.manifest).resolve(); results=[]
with tempfile.TemporaryDirectory() as d:
 for i,c in enumerate(json.loads(manifest.read_text())):
  r=run(c['task'],manifest.parent/c['project'],pathlib.Path(d)/str(i),c['test'],image=c.get('image','python:3.12-slim')); results.append({'id':c['id'],'status':r['verification']['status'],'seconds':r['seconds'],'calls':r['model_calls'],'error':r.get('error')})
pathlib.Path(a.output).write_text(json.dumps({'cases':results,'passed':sum(r['status']=='passed' for r in results),'total':len(results)},indent=2))
