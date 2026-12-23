import re,sys,gzip,io; from pathlib import Path
from playwright.sync_api import sync_playwright; from PIL import Image
D=Path(sys.argv[1]); TOL=float(sys.argv[2])
num=lambda v:('%.1f'%v).rstrip('0').rstrip('.').replace('-0.','-.') if abs(v)>=.05 else '0'
num=lambda v:re.sub(r'^(-?)0\.',r'\1.',('%.1f'%(v+0)).rstrip('0').rstrip('.')) if abs(v)>=.05 else '0'
def rdp(p):
    if len(p)<3: return p
    (ax,ay),(bx,by)=p[0],p[-1]; dx,dy=bx-ax,by-ay; L=(dx*dx+dy*dy)**.5; m,i=0,0
    for k in range(1,len(p)-1):
        x,y=p[k]; d=abs(dx*(ay-y)-(ax-x)*dy)/L if L>1e-6 else ((x-ax)**2+(y-ay)**2)**.5
        if d>m: m,i=d,k
    return rdp(p[:i+1])[:-1]+rdp(p[i:]) if m>TOL else [p[0],p[-1]]
from shapely.geometry import Point,Polygon
from shapely.ops import unary_union
N=r'-?\d*\.?\d+'
def tubo(d):
    g=[Point(float(x)+float(r),float(y)).buffer(float(r),24) for x,y,r in re.findall(rf'M({N}) ({N}) a ({N}) ',d)]
    for sub in re.findall(r'M[^MZ]*Z',d):
        if ' a ' in sub: continue
        n=list(map(float,re.findall(N,sub))); q=Polygon(list(zip(n[::2],n[1::2]))); g.append(q if q.is_valid else q.buffer(0))
    u=unary_union(g); u=u if u.geom_type=='Polygon' else max(u.geoms,key=lambda a:a.area)
    return 'M'+'L'.join(f'{x} {y}' for x,y in list(u.simplify(TOL).exterior.coords)[:-1])+'Z'
def camino(d):
    if re.search(rf'M{N} {N} a ',d) and d.count(' a ')>4: d=tubo(d)
    if re.search('[a-zCQAHV]',d.replace('Z','')): return d      # curvas de verdad: quedan
    out='';
    for sub in re.findall(r'M[^M]*',d):
        z='Z' in sub; n=list(map(float,re.findall(r'-?\d*\.?\d+',sub))); p=list(zip(n[::2],n[1::2]))
        if len(p)>8:
            h=len(p)//2; p=rdp(p[:h+1])[:-1]+rdp(p[h:])
            # curva suave por los puntos medios (los picos se conservan)
        x0=round(p[0][0],1);y0=round(p[0][1],1); out+=f'M{num(x0)},{num(y0)}l'; q=[]
        for x,y in p[1:]:
            a,b=round(x-x0,1),round(y-y0,1); x0=round(x0+a,1);y0=round(y0+b,1); a,b=num(a),num(b); q.append(a+(b if b[0]=='-' else ' '+b))
        t=q[0]
        for s in q[1:]: t+=s if s[0]=='-' else ' '+s
        out+=t+('z' if z else '')
    return out
def fino(s):
    s=re.sub(r' d="([^"]*)"',lambda m:f' d="{camino(m[1])}"',s).replace(' stroke-width="1"','')
    # el mismo trazo se dibuja dos veces (contorno y relleno): la segunda lo repite con <use>
    cont={}; 
    for d in re.findall(r' d="([^"]{60,})"',s): cont[d]=cont.get(d,0)+1
    pre=re.search(r'id="(o\w)',s)[1]; ids={d:f'{pre}{i}' for i,d in enumerate(k for k,v in cont.items() if v>1)}
    defs=''.join(f'<path id="{i}" d="{d}"/>' for d,i in ids.items())
    for d,i in ids.items(): s=re.sub(r'<path([^>]*?) d="'+re.escape(d)+r'"([^>]*?)>(</path>)?',lambda m:f'<use href="#{i}"{m[1]}{m[2].rstrip("/")}/>',s)
    s=re.sub(r'></(path|circle|ellipse|rect)>','/>',s)
    return f'<defs>{defs}</defs>'+s
caja={'saluda':(-304,-994,690,1013),'olfatea':(-305,-995,738,1014),'festeja':(-296,-1066,675,1048),'sorprendida':(-304,-994,690,1013)}
with sync_playwright() as pw:
    n=pw.chromium.launch(channel='msedge'); pg=n.new_page(viewport=dict(width=2000,height=900)); h=''
    for k,(x,y,w,hh) in caja.items():
        f=(D/f'{k}.frag').read_text(encoding='utf-8'); s=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{hh}" viewBox="{x} {y} {w} {hh}">{fino(f)}</svg>'
        (D/f'{k}.svg').write_text(s,encoding='utf-8',newline='\n')
        im=[]
        for z in(s,f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{hh}" viewBox="{x} {y} {w} {hh}">{f}</svg>'):
            pg.set_viewport_size(dict(width=w,height=hh)); pg.set_content('<body style="margin:0;background:#ffd23f">'+z.replace('<svg ','<svg style="display:block" ',1)+'<style>.o-cerrados{display:none}</style>'); im.append(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'))
        a,b=(i.resize((w//2,hh//2),Image.LANCZOS).tobytes() for i in im); print(k,len(s),'gz',len(gzip.compress(s.encode(),9)),'dif %.2f%%'%(100*sum(abs(p-q)>40 for p,q in zip(a,b))/len(a)))
        im[0].save(D/f'{k}.png')
    n.close()
