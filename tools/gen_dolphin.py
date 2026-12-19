import re,json,sys,glob
d=sys.argv[1]; out=sys.argv[2]
FILE={"Main":"Dolphin.ini","GFX":"GFX.ini","Logger":"Logger.ini","Debugger":"Debugger.ini","SYSCONF":None,"GCPad":"GCPadNew.ini","WiiPad":"WiimoteNew.ini","GBA":"Dolphin.ini","Achievements":"Dolphin.ini","FreeLook":"FreeLookNew.ini"}
rx=re.compile(r'Info<([^>]+(?:<[^>]*>)?)>\s+(\w+)\s*\{\{\s*System::(\w+)\s*,\s*"([^"]*)"\s*,\s*"([^"]*)"\s*\}\s*,\s*([^;]*?)\}\s*;',re.S)
res=[]
for f in glob.glob(d+"/*.cpp"):
    for m in rx.finditer(open(f,encoding="utf-8",errors="ignore").read()):
        t,name,sysn,sec,key,dflt=m.groups()
        fn=FILE.get(sysn)
        if not fn: continue
        t=t.strip(); dflt=" ".join(dflt.split())
        kind="bool" if t=="bool" else "int" if re.fullmatch(r"u?(int|s)?\d*(_t)?|int|u32|s32|u16|u8",t) else "float" if t=="float" else "string" if "string" in t else "text"
        res.append(dict(file="Config/"+fn,section=sec,key=key,kind=kind,default=dflt.strip('"')))
res.sort(key=lambda r:(r["file"],r["section"],r["key"]))
json.dump(res,open(out,"w"),indent=0)
print(len(res))
