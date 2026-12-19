import tempfile, pathlib, unittest, threading
from evolution import *
class Fake:
 def ask(self,role,ctx): return {'summary':role,'files':{'calc.py':'def add(a,b): return a+b\n'} if role=='developer' else {}}
class Tests(unittest.TestCase):
 def test_retrieval(self): self.assertIn('def target',retrieve({'a.py':'def target(): pass'},'target'))
 def test_symbols(self): self.assertEqual(symbols('a.py','class A: pass'),['A'])
 def test_protect(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError): transaction(pathlib.Path(d),{'test_a.py':'pass'},{'test_a.py'})
 def test_traversal(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError): transaction(pathlib.Path(d),{'../x.py':'pass'},set())
 def test_invalid_atomic(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)
   with self.assertRaises(SyntaxError): transaction(p,{'a.py':'pass','b.py':'def'},set())
   self.assertFalse((p/'a.py').exists())
 def test_run(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d); src=p/'src'; src.mkdir(); (src/'calc.py').write_text('pass'); r=Engine(Fake(),lambda *a:{'status':'passed'}).run('fix',src,p/'out',['python']); self.assertEqual(r['status'],'tests_passed'); self.assertEqual((src/'calc.py').read_text(),'pass'); self.assertTrue((p/'out.zero-audit'/'changes.diff').exists())
 def test_cancel(self):
  e=threading.Event(); e.set()
  with self.assertRaises(RuntimeError): Engine(Fake(),cancel=e).ask('developer','')
 def test_budget(self):
  with self.assertRaises(RuntimeError): Engine(Fake(),max_calls=0).ask('developer','')
if __name__=='__main__': unittest.main()
