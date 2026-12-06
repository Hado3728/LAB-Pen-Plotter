import re, sexpdata as S
LIB='/usr/share/kicad/symbols/'
_cache={}
def load_lib(lib):
    if lib not in _cache:
        txt=open(LIB+lib+'.kicad_sym').read()
        _cache[lib]=S.loads(txt)
    return _cache[lib]
def sym(name):
    tag=lambda e: isinstance(e,list) and e and isinstance(e[0],S.Symbol) and e[0].value()
    return tag
def find(lib,name):
    tree=load_lib(lib)
    for e in tree[1:]:
        if isinstance(e,list) and e and getattr(e[0],'value',lambda:None)()=='symbol' and e[1]==name:
            return e
    raise KeyError(name)
def pins(e):
    out=[]
    def walk(x,unit=None):
        if isinstance(x,list) and x and getattr(x[0],'value',lambda:None)()=='symbol' and isinstance(x[1],str):
            m=re.match(r'.*_(\d+)_(\d+)$',x[1]); u=int(m.group(1)) if m else None
            for c in x[2:]: walk(c,u)
        elif isinstance(x,list) and x and getattr(x[0],'value',lambda:None)()=='pin':
            d={'type':x[1].value(),'unit':unit}
            for c in x[2:]:
                if isinstance(c,list):
                    k=c[0].value()
                    if k=='at': d['at']=c[1:]
                    if k=='length': d['len']=c[1]
                    if k=='name': d['name']=c[1]
                    if k=='number': d['num']=c[1]
            out.append(d)
        elif isinstance(x,list):
            for c in x: walk(c,unit)
    walk(e); return out
if __name__=='__main__':
    import sys
    for spec in sys.argv[1:]:
        lib,n=spec.split(':'); e=find(lib,n)
        ext=[c for c in e if isinstance(c,list) and c and c[0].value()=='extends']
        print('==',spec,'extends' if ext else '', ext[0][1] if ext else '')
        for p in pins(e): print('  ',p)
