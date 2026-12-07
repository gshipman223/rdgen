import json,subprocess,sys,os
C=os.path.expanduser("~/.local/bin/cua-driver")
def steps(s,observe=True,delay=600):
    a={"steps":s,"delay_ms":delay,"foreground_fallback":True}
    if observe: a["observe"]={}
    r=subprocess.run([C,"call","run_steps",json.dumps(a)],capture_output=True,text=True)
    try: d=json.loads(r.stdout)
    except Exception: print(r.stdout[:1500],r.stderr[:300]); return None
    return d
def show(d,n=3500):
    if not d: return
    d2={k:v for k,v in d.items() if k not in("screenshot_png_b64",)}
    print(json.dumps(d2,indent=1)[:n])
