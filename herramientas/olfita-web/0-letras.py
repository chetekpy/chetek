import json,sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
f=TTFont('C:/Windows/Fonts/seguibl.ttf'); g=f.getGlyphSet(); cm=f.getBestCmap(); u=f['head'].unitsPerEm; o={}
for t,s in(('OLFITA',27),('INSPECTORA',29),('DE PRECIOS',27)):
    k=s/u; ls=-s*.02; w=sum(g[cm[ord(c)]].width*k+ls for c in t); x=-w/2; d=''
    for c in t:
        p=SVGPathPen(g,ntos=lambda v:('%.1f'%v).rstrip('0').rstrip('.')); g[cm[ord(c)]].draw(TransformPen(p,(k,0,0,-k,x,0))); d+=p.getCommands(); x+=g[cm[ord(c)]].width*k+ls
    o[t]=d
json.dump(o,open(sys.argv[1],'w'))
