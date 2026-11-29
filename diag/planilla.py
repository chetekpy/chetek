from collections import Counter
from chetek.collectors import tupi
t = tupi.leer_planilla()
lineas = t.splitlines()
print("lineas", len(lineas))
for l in lineas[:4]:
    print(repr(l[:250]))
os_ = tupi.desde_planilla(t, "tupi", ["celulares", "televisores", "heladeras", "lavarropas", "motos", "sommiers"])
print("productos validos", len(os_), Counter(o.categoria_tienda for o in os_))
print("con cuotas", sum(1 for o in os_ if o.planes))
