"""Jog the open Iteration 8 assembly. Windows + Python + pywin32. No disk saves."""
from pathlib import Path
import math
import tkinter as tk
from tkinter import ttk, messagebox
import pythoncom
from win32com.client.dynamic import Dispatch as D

ASSEMBLY = Path(__file__).resolve().parent / 'solidworks' / 'Hand Iteration 8.SLDASM'
LABELS = ['Index curl','Middle curl','Ring curl','Little curl','Thumb curl','Thumb roll']
MAX = (75,75,75,66,65,90)
MIN = (0,0,0,3,3,0)
OPEN = (5,5,5,5,5,0)
PINCH = (34.5,5,5,5,28,78)

def distance(i, degrees):
    # Local pin separation minus 45 mm closed length, plus face offset.
    a = math.radians(degrees)
    if i == 5:
        b = math.radians(135)-a
        x,y = 51.8+9.5*math.cos(b), 9.5*math.sin(b)-8.7
    else:
        x = 50.04-5.06*math.cos(a)+10.37*math.sin(a)
        y = -9+5.06*math.sin(a)+10.37*math.cos(a)
    return (math.hypot(x,y)-45+1.6)/1000

def connect():
    rot = pythoncom.GetRunningObjectTable()
    for m in rot:
        try:
            if not m.GetDisplayName(pythoncom.CreateBindCtx(0),None).startswith('SolidWorks_PID_'):
                continue
            app = D(rot.GetObject(m).QueryInterface(pythoncom.IID_IDispatch))
            doc = D(app.ActiveDoc)
            if Path(doc.GetPathName).resolve() == ASSEMBLY:
                return app,doc
        except (pythoncom.com_error,AttributeError):
            continue
    raise RuntimeError('Open Hand Iteration 8.SLDASM from this folder and make it the active document.')

def controls(doc):
    items = []
    for label in LABELS:
        m = D(doc.FeatureByName('Travel - '+label))
        if m.IsSuppressed:
            raise RuntimeError('Switch to Default and reopen this panel.')
        items.append(D(D(m.GetFirstDisplayDimension).GetDimension2(0)))
    return items

def update(doc, items, changes):
    if D(doc.ConfigurationManager).ActiveConfiguration.Name != 'Default':
        raise RuntimeError('Use the Default configuration for the sliders.')
    for i,angle in changes:
        val = distance(i, min(MAX[i], max(MIN[i],angle)))
        if items[i].SetSystemValue3(val-1e-10,1,None) != 0:
            raise RuntimeError('Could not drive '+LABELS[i])
    if not doc.EditRebuild3:
        raise RuntimeError('Rebuild failed. Check the mates before continuing.')
    doc.GraphicsRedraw2()

def main():
    root = tk.Tk()
    root.title('Iteration 8   |   SolidWorks')
    root.attributes('-topmost', True)
    root.resizable(False,False)
    try:
        app,doc = connect()
        if D(doc.ConfigurationManager).ActiveConfiguration.Name != 'Default':
            raise RuntimeError('Select Default in ConfigurationManager and open the panel again.')
        items = controls(doc)
    except Exception as exc:
        messagebox.showerror('Iteration 8',str(exc),parent=root)
        root.destroy()
        return
    frame = ttk.Frame(root,padding=16)
    frame.pack()
    ttk.Label(frame,text='Hand motion   /   degrees',font=('Segoe UI',13,'bold')).grid(row=0,columnspan=2,sticky='w')
    pending,values = {},[]
    status = tk.StringVar(value='Move the thumb clear before curling fingers.')
    def flush():
        if pending:
            try:
                if Path(D(app.ActiveDoc).GetPathName).resolve()!=ASSEMBLY:
                    raise RuntimeError('Make the hand assembly active.')
                update(doc,items,list(pending.items()))
                status.set('Pose changed in memory. Check contact before saving.')
            except Exception as exc:
                status.set(str(exc))
            pending.clear()
        root.after(80,flush)
    def move(i,v):
        pending[i]=float(v)
    for i,label in enumerate(LABELS):
        ttk.Label(frame,text=label).grid(row=i+1,column=0,sticky='w')
        angle=min((k/2 for k in range(MIN[i]*2,MAX[i]*2+1)),key=lambda x,v=items[i].SystemValue:abs(distance(i,x)-v))
        value=tk.DoubleVar(root,angle)
        values.append(value)
        tk.Scale(frame,from_=MIN[i],to=MAX[i],resolution=.5,orient='horizontal',length=260,variable=value,command=lambda v,j=i:move(j,v)).grid(row=i+1,column=1)
    def preset(target):
        for i,v in enumerate(target):
            values[i].set(v)
            move(i,v)
    ttk.Button(frame,text='Open',command=lambda:preset(OPEN)).grid(row=7,column=0,sticky='ew')
    ttk.Button(frame,text='Index pinch',command=lambda:preset(PINCH)).grid(row=7,column=1,sticky='ew')
    ttk.Label(frame,textvariable=status,wraplength=335).grid(row=8,columnspan=2,sticky='w',pady=8)
    ttk.Label(frame,text='No collision stop. No automatic save.').grid(row=9,columnspan=2,sticky='w')
    import json,win32gui
    points=json.loads((ASSEMBLY.parent.parent/'source'/'handle_paths.json').read_text())
    handles=[]
    drag={}
    visible=tk.BooleanVar(root,True)
    def project():
        view=D(doc.ActiveView)
        hwnd=view.GetViewHWnd
        if not win32gui.IsWindowVisible(hwnd) or win32gui.IsIconic(win32gui.GetAncestor(hwnd,2)):
            return None
        x,y=win32gui.ClientToScreen(hwnd,(0,0))
        scale=win32gui.GetClientRect(hwnd)[2]/view.FrameWidth
        t=D(view.Transform).ArrayData
        def xy(p):
            return tuple(o+scale*(t[k+9]+t[12]*sum(v*t[j*3+k] for j,v in enumerate(p))/1000) for k,o in enumerate((x,y)))
        return xy
    def path(i):
        if i!=4:return points[i]
        a=math.radians(values[5].get())
        return [(x,y*math.cos(a)+(z+11.4)*math.sin(a),-11.4-y*math.sin(a)+(z+11.4)*math.cos(a)) for x,y,z in points[i]]
    def press(e,i):
        xy=project()
        if xy:
            track=[xy(p) for p in path(i)]
            start=track[round(values[i].get()*2)]
            drag.update(i=i,track=track,dx=e.x_root-start[0],dy=e.y_root-start[1])
    def pull(e):
        if not drag:return
        i=drag['i']
        x,y=e.x_root-drag['dx'],e.y_root-drag['dy']
        k=min(range(2*MIN[i],2*MAX[i]+1),key=lambda j:(drag['track'][j][0]-x)**2+(drag['track'][j][1]-y)**2)
        values[i].set(k/2)
        move(i,k/2)
        locate(i,*drag['track'][k])
    def locate(i,x,y):
        handles[i].geometry('26x26%+d%+d'%(round(x)-13,round(y)-13))
    def refresh():
        try:
            xy=project() if visible.get() and Path(D(app.ActiveDoc).GetPathName).resolve()==ASSEMBLY and D(doc.ConfigurationManager).ActiveConfiguration.Name=='Default' else None
            for i,h in enumerate(handles):
                if not xy:
                    h.withdraw()
                elif not drag:
                    locate(i,*xy(path(i)[round(2*values[i].get())]))
                    h.deiconify()
        except Exception:
            for h in handles:h.withdraw()
        root.after(450,refresh)
    for i,label in enumerate(('I','M','R','L','T','↻')):
        h=tk.Toplevel(root)
        h.overrideredirect(True)
        h.attributes('-topmost',True)
        h.attributes('-transparentcolor','#ff00ff')
        h.withdraw()
        canvas=tk.Canvas(h,width=26,height=26,bg='#ff00ff',highlightthickness=0,cursor='hand2')
        canvas.pack()
        canvas.create_oval(1,1,24,24,fill='#0b6695' if i<4 else '#c64916',outline='white',width=2)
        canvas.create_text(13,13,text=label,font=('Segoe UI',10,'bold'),fill='white')
        canvas.bind('<Button-1>',lambda e,j=i:press(e,j))
        canvas.bind('<B1-Motion>',pull)
        canvas.bind('<ButtonRelease-1>',lambda e:drag.clear())
        handles.append(h)
    ttk.Checkbutton(frame,text='Show drag handles on the SolidWorks model',variable=visible).grid(row=10,columnspan=2,sticky='w')
    root.geometry('+12+165')
    root.after(200,refresh)
    root.after(80,flush)
    root.mainloop()

if __name__=='__main__':
    main()
