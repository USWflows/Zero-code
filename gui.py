import tkinter as tk
from tkinter import filedialog, ttk
import threading, queue, json, shlex
from evolution import Engine

def main():
 root=tk.Tk(); root.title('ZERO CODE 2.0 | APEX EVOLUTION'); root.geometry('1000x720'); root.configure(bg='#101722')
 q=queue.Queue(); cancel=threading.Event(); fields={}
 tk.Label(root,text='ZERO CODE / EVOLUTION',font=('Arial',24,'bold'),bg='#101722',fg='#65dcff').pack(pady=12)
 panel=ttk.Frame(root,padding=12); panel.pack(fill='x'); panel.columnconfigure(1,weight=1)
 for i,label in enumerate(['Source folder','New output folder','Task','Test command']):
  ttk.Label(panel,text=label).grid(row=i,column=0,sticky='w'); e=ttk.Entry(panel); e.grid(row=i,column=1,sticky='ew',pady=4); fields[label]=e
  if i<2:
   def browse(entry=e):
    v=filedialog.askdirectory(); entry.delete(0,'end'); entry.insert(0,v)
   ttk.Button(panel,text='Browse',command=browse).grid(row=i,column=2)
 fields['Test command'].insert(0,'python -m unittest discover')
 game=tk.BooleanVar(); ttk.Checkbutton(panel,text='Game engineering review',variable=game).grid(row=4,column=1,sticky='w')
 log=tk.Text(root,bg='#080d15',fg='#c6e9ff',wrap='word'); log.pack(fill='both',expand=True,padx=15,pady=8)
 controls=ttk.Frame(root); controls.pack(pady=10)
 def start():
  v=[e.get() for e in fields.values()]; g=game.get(); cancel.clear(); btn.config(state='disabled'); stop.config(state='normal'); log.delete('1.0','end')
  def work():
   try: q.put(('log',Engine(emit=lambda e:q.put(('log',e)),cancel=cancel).run(v[2],v[0],v[1],shlex.split(v[3]) or None,game=g)))
   except Exception as e: q.put(('log',{'error':str(e)}))
   finally: q.put(('done',None))
  threading.Thread(target=work,daemon=True).start()
 def poll():
  try:
   while True:
    typ,v=q.get_nowait()
    if typ=='done': btn.config(state='normal'); stop.config(state='disabled')
    else: log.insert('end',json.dumps(v,indent=2)+'\n'); log.see('end')
  except queue.Empty: pass
  root.after(100,poll)
 btn=ttk.Button(controls,text='Start engineering',command=start); btn.pack(side='left'); stop=ttk.Button(controls,text='Request cancellation',command=cancel.set,state='disabled'); stop.pack(side='left'); poll(); root.mainloop()
if __name__=='__main__': main()
