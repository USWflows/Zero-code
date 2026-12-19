import argparse, ast, concurrent.futures, difflib, hashlib, json, os, pathlib, re, shutil, sqlite3, tempfile, threading, time
from apex import Client, isolated, excluded, Memory
from genesis import safe

EXT={'.py','.js','.ts','.tsx','.jsx','.html','.css','.json','.md','.rs','.go','.java','.cpp','.h','.cs','.toml','.yaml','.yml','.sql','.glsl','.wgsl'}
TEST=re.compile(r'(^|/)(tests?|__tests__)(/|$)|(^|/)(test_.*|.*[._](test|spec)\..*|.*_test\..*)$',re.I)
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def scan(root):
    result={}
    for folder, dirs, files in os.walk(root,followlinks=False):
        dirs[:]=[d for d in dirs if not excluded(pathlib.Path(d)) and not (pathlib.Path(folder)/d).is_symlink()]
        for f in files:
            p=pathlib.Path(folder)/f; rel=p.relative_to(root).as_posix()
            if excluded(pathlib.Path(rel)) or p.is_symlink() or p.suffix not in EXT or p.stat().st_size>2_000_000: continue
            try: result[rel]=p.read_text(encoding='utf8')
            except (OSError,UnicodeError): pass
    return result

def symbols(name,s):
    if name.endswith('.py'):
        try: return [n.name for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))]
        except SyntaxError: return []
    return re.findall(r'\b(?:class|function|interface|struct|fn)\s+(\w+)',s)

def retrieve(files,task,budget=100000):
    terms=set(re.findall(r'\w+',task.lower())); chunks=[]; manifest=[]
    for name,s in files.items():
        sy=symbols(name,s); manifest.append(name+' '+', '.join(sy[:30]))
        lines=s.splitlines(keepends=True)
        for i in range(0,len(lines),100):
            block=''.join(lines[max(0,i-10):i+110]); words=set(re.findall(r'\w+',block.lower())); score=4*len(terms & set(re.findall(r'\w+',name.lower())))+len(terms & words)+3*len(terms & set(x.lower() for x in sy))
            chunks.append((score,name,i,block))
    out='MANIFEST\n'+'\n'.join(manifest)[:budget//4]
    for _,name,i,block in sorted(chunks,key=lambda x:(-x[0],x[1],x[2])):
        piece=f'\nFILE {name} around line {i+1}\n{block}'
        if len(out)+len(piece)>budget: continue
        out+=piece
    return out

def validate(name,content):
    if name.endswith('.py'): ast.parse(content,filename=name)
    if name.endswith('.json'): json.loads(content)

def transaction(root,changes,protected):
    if not isinstance(changes,dict) or len(changes)>100: raise ValueError('Invalid edit batch')
    staged=[]; seen=set()
    for name,content in changes.items():
        if not isinstance(name,str) or '\\' in name or ':' in name or excluded(pathlib.Path(name)) or not isinstance(content,str) or len(content)>2_000_000: raise ValueError('Invalid edit')
        p=safe(root,name); key=p.relative_to(root).as_posix()
        if key in seen or key in protected or p.is_symlink(): raise ValueError('Duplicate or protected path: '+name)
        seen.add(key); validate(name,content); staged.append((p,content,p.read_bytes() if p.exists() else None))
    done=[]
    try:
        for p,s,old in staged:
            p.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f: f.write(s.encode()); tmp=f.name
            try: os.replace(tmp,p)
            finally:
                if os.path.exists(tmp): os.unlink(tmp)
            done.append((p,old))
    except Exception:
        for p,old in reversed(done):
            if old is None: p.unlink(missing_ok=True)
            else: p.write_bytes(old)
        raise

class Engine:
    def __init__(self,client=None,runner=isolated,emit=lambda e:None,cancel=None,max_calls=18):
        self.client=client or Client(); self.runner=runner; self.emit=emit; self.cancel=cancel or threading.Event(); self.max_calls=max_calls; self.calls=0; self.lock=threading.Lock()
    def ask(self,role,context):
        with self.lock:
            if self.cancel.is_set(): raise RuntimeError('Cancelled')
            if self.calls>=self.max_calls: raise RuntimeError('Model call budget exhausted')
            self.calls+=1
        self.emit({'role':role,'status':'running'})
        result=self.client.ask(role,context)
        self.emit({'role':role,'status':'finished','summary':str(result.get('summary',''))[:4000]})
        return result
    def run(self,task,source,dest,command=None,rounds=3,game=False,image='python:3.12-slim'):
        source=pathlib.Path(source).resolve(); dest=pathlib.Path(dest).resolve()
        if not task.strip() or not source.is_dir() or dest.exists() or dest.is_relative_to(source) or (dest.parent/(dest.name+'.zero-audit')).exists(): raise ValueError('Use a task, existing source and new external output')
        shutil.copytree(source,dest,symlinks=True,ignore=lambda p,n:[x for x in n if excluded(pathlib.Path(x))])
        for p in dest.rglob('*'):
            if p.is_symlink(): p.unlink()
        before=scan(dest); protected={n for n in before if TEST.search(n) or pathlib.Path(n).name in {'pytest.ini','pyproject.toml','package.json','conftest.py','tox.ini'}}
        report={'version':'2.0','task':task,'status':'incomplete','baseline':None,'verification':None,'protected':sorted(protected),'events':[]}; start=time.monotonic()
        def ctx(extra=''): return 'TASK: '+task+'\n'+extra+'\nProtected files (do not edit): '+json.dumps(sorted(protected))+'\n'+retrieve(scan(dest),task)
        def edit(role,extra=''):
            r=self.ask(role,ctx(extra)); transaction(dest,r.get('files',{}),protected); report['events'].append({'role':role,'summary':r.get('summary','')})
        try:
            if command: report['baseline']=self.runner(dest,command,image)
            plan=self.ask('architect',ctx()); edit('developer',str(plan.get('summary','')))
            roles=['reviewer','security','performance']+(['game'] if game else [])
            context=ctx()
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: reviews=list(pool.map(lambda r:self.ask(r,context),roles))
            report['reviews']=[{'role':r,'summary':v.get('summary','')} for r,v in zip(roles,reviews)]
            edit('developer','Resolve review findings: '+json.dumps(report['reviews'])[:20000]); edit('tester','Add new tests only. Do not modify existing tests.')
            if command:
                for i in range(max(1,min(rounds,6))):
                    if self.cancel.is_set(): raise RuntimeError('Cancelled')
                    result=self.runner(dest,command,image); report['verification']=result
                    if result['status']=='passed': report['status']='tests_passed'; break
                    if result['status'] not in ('failed','timeout') or i+1>=min(max(rounds,1),6): break
                    edit('debugger',json.dumps(result))
            else: report['status']='unverified'
        except Exception as e: report['error']=str(e)
        after=scan(dest); report['changes']=[{'path':n,'before':digest(before[n]) if n in before else None,'after':digest(after[n]) if n in after else None} for n in sorted(before.keys()|after.keys()) if before.get(n)!=after.get(n)]
        report['seconds']=round(time.monotonic()-start,2); report['calls']=self.calls
        audit=dest.parent/(dest.name+'.zero-audit'); audit.mkdir(exist_ok=False)
        (audit/'report.json').write_text(json.dumps(report,indent=2)); (audit/'changes.diff').write_text(''.join(''.join(difflib.unified_diff(before.get(n['path'],'').splitlines(True),after.get(n['path'],'').splitlines(True),fromfile='a/'+n['path'],tofile='b/'+n['path'])) for n in report['changes']))
        return report

def main():
    p=argparse.ArgumentParser(); p.add_argument('task'); p.add_argument('--project',required=True); p.add_argument('--output',required=True); p.add_argument('--game',action='store_true'); p.add_argument('--rounds',type=int,default=3); p.add_argument('--image',default='python:3.12-slim'); p.add_argument('--test',nargs=argparse.REMAINDER); a=p.parse_args(); r=Engine(emit=lambda e:print(json.dumps(e),flush=True)).run(a.task,a.project,a.output,a.test,a.rounds,a.game,a.image); print(json.dumps(r,indent=2)); return 0 if r['status']=='tests_passed' else 1
if __name__=='__main__': raise SystemExit(main())
