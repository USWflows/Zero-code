# Explicit opt-in export of human-approved examples; no automatic training on user projects.
import argparse,json,pathlib
p=argparse.ArgumentParser(); p.add_argument('approved_json'); p.add_argument('output'); a=p.parse_args(); rows=json.loads(pathlib.Path(a.approved_json).read_text()); out=[]
for r in rows:
 if r.get('approved') is not True: continue
 if not all(isinstance(r.get(k),str) and r[k].strip() for k in ('task','solution')): raise ValueError('Invalid example')
 out.append(json.dumps({'messages':[{'role':'system','content':'You are ZERO CODE, a software engineering assistant.'},{'role':'user','content':r['task']},{'role':'assistant','content':r['solution']}]},ensure_ascii=False))
pathlib.Path(a.output).write_text('\n'.join(out)+'\n' if out else '',encoding='utf8'); print('Approved examples:',len(out))
