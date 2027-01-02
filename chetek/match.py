"""Matching: agrupa ofertas de distintas tiendas que son el mismo producto.

Reglas (conservadoras, para no mezclar productos distintos):
1. Mismo EAN -> mismo producto.
2. Televisores: misma marca + mismo código de modelo (ignorando sufijos regionales),
   o misma marca + pulgadas + mismos tokens de modelo.
   Tokyo: además, el modelo del catálogo oficial (ver referencias.py), aunque cada tienda lo escriba distinto.
3. Celulares: misma marca + misma capacidad + mismas palabras de variante (pro, max, 5g...)
   + tokens de modelo iguales o muy parecidos (rapidfuzz >= 95). El color se ignora.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from rapidfuzz import fuzz

from .cocinas import atributos_cocina, nombre_cocina, unir_cocinas
from .iphones import nombre as nombre_iphone
from .models import Oferta
from .normalize import IPHONE, Atributos, atributos, categoria_para_mostrar
from .hogar import TIPOS_HOGAR
from .pequenos import atributos_pequeno, nombre_pequeno, unir_pequenos
from .referencias import modelo_oficial, nombre as nombre_oficial


@dataclass
class Grupo:
    clave: str
    categoria: str
    nombre: str
    ofertas: list[Oferta] = field(default_factory=list)

    @property
    def tiendas(self) -> set[str]:
        return {o.tienda for o in self.ofertas}

    def mejor_por_tienda(self) -> dict[str, Oferta]:
        """Si una tienda tiene varios colores, se queda con el más barato que tenga en stock; a igual contado, el de
        cuota más baja. Uno agotado, outlet o de últimas unidades solo queda si la tienda no tiene otro."""
        def orden(o: Oferta):
            return o.en_stock is False, bool(o.aviso), o.precio_contado, o.cuota_minima.monto_cuota if o.cuota_minima else float("inf")
        out: dict[str, Oferta] = {}
        for o in self.ofertas:
            if o.tienda not in out or orden(o) < orden(out[o.tienda]):
                out[o.tienda] = o
        return out


class _UF:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)


def _codigo_base(c: str | None) -> str | None:
    if not c:
        return None
    # UN55DU7000GXPR -> UN55DU7000 ; L32M66ARG se mantiene
    for suf in ("GXPR", "GXZS", "GXPE", "PSA", "AWF", "ARG", "LA", "BR"):
        if c.endswith(suf) and len(c) - len(suf) >= 6:
            return c[: -len(suf)]
    return c


def _mismo_celular(a: Atributos, b: Atributos) -> bool:
    if IPHONE in (a.codigo_modelo, b.codigo_modelo):
        return a.codigo_modelo == b.codigo_modelo and a.modelo_tokens == b.modelo_tokens
    if a.variantes != b.variantes:
        return False
    ca = " ".join(t for t in a.modelo_tokens if t not in a.variantes)
    cb = " ".join(t for t in b.modelo_tokens if t not in b.variantes)
    if not ca or not cb:
        return False
    return ca == cb or fuzz.token_sort_ratio(ca, cb) >= 95


def _mismo_tv(a: Atributos, b: Atributos) -> bool:
    ka, kb = _codigo_base(a.codigo_modelo), _codigo_base(b.codigo_modelo)
    if ka and kb:
        return ka == kb or (len(ka) >= 8 and len(kb) >= 8 and (ka.startswith(kb) or kb.startswith(ka)))
    if a.pulgadas != b.pulgadas or a.variantes != b.variantes:
        return False
    return bool(a.modelo_tokens) and set(a.modelo_tokens) == set(b.modelo_tokens)


def _mismo_audio(a: Atributos, b: Atributos) -> bool:
    """Audio: el código de modelo manda (HW-B450, SRS-XB100, 520BT); si falta, los mismos tokens (Flip 6, Go 4)."""
    ka, kb = _codigo_base(a.codigo_modelo), _codigo_base(b.codigo_modelo)
    if ka and kb:
        return ka == kb
    if ka or kb:  # uno con código y otro sin: el código tiene que estar entre los tokens del otro
        cod, otro = (ka, b) if ka else (kb, a)
        return cod.lower() in "".join(otro.modelo_tokens)
    return bool(a.modelo_tokens) and set(a.modelo_tokens) == set(b.modelo_tokens)


def _mismos_tokens(a: Atributos, b: Atributos) -> bool:
    if a.variantes != b.variantes or not a.modelo_tokens or not b.modelo_tokens:
        return False
    return set(a.modelo_tokens) == set(b.modelo_tokens)


def _mismo_electro(a: Atributos, b: Atributos) -> bool:
    """Heladeras y lavarropas: el código de modelo manda; si falta, capacidad + tokens iguales."""
    ka, kb = a.codigo_modelo, b.codigo_modelo
    if ka and kb:
        return ka == kb or (min(len(ka), len(kb)) >= 5 and (ka.startswith(kb) or kb.startswith(ka)))
    return a.capacidad is not None and a.capacidad == b.capacidad and _mismos_tokens(a, b)


def _mismo_congelador(a: Atributos, b: Atributos) -> bool:
    """Congeladores: una sola letra al final es otra versión (TCON230DF y TCON230DFI inverter; JAMS197B y JAMS197C)."""
    ka, kb = a.codigo_modelo, b.codigo_modelo
    if ka and kb:
        if a.marca == "tokyo":  # "TCON160" a secas puede ser el DF o el DFI: no se une con ninguno
            return ka == kb
        corto, largo = sorted((ka, kb), key=len)
        return ka == kb or (len(corto) >= 5 and largo.startswith(corto) and len(largo) - len(corto) >= 2)
    return _mismo_electro(a, b)


def _mismo_por_tokens(a: Atributos, b: Atributos) -> bool:
    """Motos (marca + cc ya en el bloque) y sommiers (marca + medida ya en el bloque)."""
    if not _mismos_tokens(a, b):
        ca, cb = " ".join(sorted(a.modelo_tokens)), " ".join(sorted(b.modelo_tokens))
        # Números distintos = productos distintos (ropero NT5005 y NT5020, comedor de 4 y de 6 sillas), aunque el
        # resto del nombre sea igual. Sí vale que una sola tienda agregue el código (3 o más cifras: "Aconchego I724").
        na, nb = set(re.findall(r"\d+", ca)), set(re.findall(r"\d+", cb))
        if na and nb and ((na - nb and nb - na) or any(len(x) < 3 for x in na ^ nb)):
            return False
        return bool(ca and cb) and a.variantes == b.variantes and fuzz.ratio(ca, cb) >= 92
    return True


def _mismo_aire(a: Atributos, b: Atributos) -> bool:
    """Aires: marca + BTU + tipo + inverter/on-off ya en el bloque. Si las dos tiendas dan el código de modelo,
    tiene que coincidir; si alguna no lo da (lo más común), se comparan como la misma clase de aire."""
    ka, kb = a.codigo_modelo, b.codigo_modelo
    if ka and kb:
        return ka == kb or (min(len(ka), len(kb)) >= 6 and (ka.startswith(kb) or kb.startswith(ka)))
    return True


COMPARADORES = {"cel": _mismo_celular, "tv": _mismo_tv, "electro": _mismo_electro, "congelador": _mismo_congelador, "tokens": _mismo_por_tokens,
                "aire": _mismo_aire, "audio": _mismo_audio}
NOMBRE_TIPO_AIRE = {"split": "Split", "split-artcool": "Split Artcool", "split-windfree": "Split WindFree", "dusb": "DUSB", "piso-techo": "Piso Techo", "cassette": "Cassette", "ducto": "Ducto",
                    "portatil": "Portátil", "ventana": "Ventana", "multi-split": "Multi Split"}


def falta_para_comparar(a: Atributos) -> str | None:
    """Qué dato le falta a un título para poder compararlo con otra tienda (None si no le falta nada).
    Debe seguir las mismas condiciones que los bloques de agrupar()."""
    if not a.marca:
        return "marca"
    if a.categoria == "celulares" and not a.almacenamiento_gb:
        return "almacenamiento"
    if a.categoria == "sommiers" and not a.medida:
        return "medida"
    if a.categoria == "aires" and not a.capacidad and a.tipo not in TIPOS_HOGAR:
        return "capacidad (BTU)"
    return None


def agrupar(ofertas: list[Oferta]) -> list[Grupo]:
    attrs = [atributos(o.titulo, o.marca, o.categoria_tienda) for o in ofertas]
    uf = _UF(len(ofertas))

    por_ean = defaultdict(list)
    for i, o in enumerate(ofertas):
        if o.ean:
            por_ean[o.ean].append(i)
    for idx in por_ean.values():
        for j in idx[1:]:
            uf.union(idx[0], j)

    # Mismo modelo del catálogo oficial de la marca (Tokyo): se unen aunque cada tienda lo escriba distinto
    oficial = [modelo_oficial(o.titulo, a.marca, a.categoria) for o, a in zip(ofertas, attrs)]
    por_oficial = defaultdict(list)
    for i, k in enumerate(oficial):
        if k:
            por_oficial[k].append(i)
    for idx in por_oficial.values():
        for j in idx[1:]:
            uf.union(idx[0], j)

    bloques = defaultdict(list)
    for i, a in enumerate(attrs):
        if a.categoria == "celulares" and a.marca and a.almacenamiento_gb:
            bloques[("cel", a.marca, a.almacenamiento_gb)].append(i)
        elif a.categoria == "televisores" and a.marca:
            bloques[("tv", a.marca, a.pulgadas)].append(i)
        elif a.categoria in ("heladeras", "lavarropas") and a.marca:
            bloques[("electro", a.categoria, a.marca)].append(i)
        elif a.categoria == "congeladores" and a.marca:
            bloques[("congelador", a.marca)].append(i)
        elif a.categoria == "motos" and a.marca:
            bloques[("tokens", "motos", a.marca, a.capacidad)].append(i)
        elif a.categoria == "sommiers" and a.marca and a.medida:
            bloques[("tokens", "sommiers", a.marca, a.medida)].append(i)
        elif a.categoria == "aires" and a.marca and a.capacidad:
            bloques[("aire", a.marca, a.capacidad, a.medida)].append(i)
        elif a.categoria == "muebles" and a.marca:
            bloques[("tokens", "muebles", a.marca)].append(i)
        elif a.categoria == "audio" and a.marca:
            bloques[("audio", a.marca, a.tipo)].append(i)

    cocinas = {i: atributos_cocina(o.titulo, o.marca) for i, (o, a) in enumerate(zip(ofertas, attrs)) if a.categoria == "cocinas"}
    unir_cocinas(list(cocinas), cocinas, {i: ofertas[i].precio_contado for i in cocinas}, uf.union)
    pequenos = {i: atributos_pequeno(o.titulo, o.marca) for i, (o, a) in enumerate(zip(ofertas, attrs))
                if a.categoria == "pequenos" or a.tipo in TIPOS_HOGAR}
    unir_pequenos(list(pequenos), pequenos, {i: ofertas[i].precio_contado for i in pequenos}, uf.union)

    for (tipo, *_), idx in bloques.items():
        cmp = COMPARADORES[tipo]
        for x in range(len(idx)):
            for y in range(x + 1, len(idx)):
                i, j = idx[x], idx[y]
                if oficial[i] and oficial[j] and oficial[i] != oficial[j]:
                    continue  # dos modelos oficiales distintos
                if uf.find(i) != uf.find(j) and cmp(attrs[i], attrs[j]):
                    uf.union(i, j)

    miembros = defaultdict(list)
    for i in range(len(ofertas)):
        miembros[uf.find(i)].append(i)

    grupos = []
    for raiz, idx in miembros.items():
        a = attrs[idx[0]]
        claves = Counter(oficial[i] for i in idx if oficial[i])
        nombre = nombre_oficial(claves.most_common(1)[0][0]) if claves else None  # del catálogo de la marca
        if nombre:
            pass
        elif a.categoria == "celulares":
            # Los celulares de Apple se buscan como "iPhone 16", no "Apple 16" (22/12). La marca interna sigue siendo apple.
            marca = "iPhone" if a.marca == "apple" else (a.marca or "").title()
            nombre = f"{marca} {' '.join(a.modelo_tokens).upper()} {a.almacenamiento_gb}GB".strip()
            if a.codigo_modelo == IPHONE and a.almacenamiento_gb:
                nombre = nombre_iphone(ofertas[idx[0]].titulo, a.almacenamiento_gb)
        elif a.categoria == "televisores":
            cod = _codigo_base(a.codigo_modelo)
            nombre = f"TV {(a.marca or '').title()} {a.pulgadas or ''}\" {cod or ' '.join(a.modelo_tokens)}".strip()
        elif a.categoria in ("heladeras", "congeladores", "lavarropas"):
            unidad = "kg" if a.categoria == "lavarropas" else "L"
            tipo = "Congelador" if a.categoria == "congeladores" else a.categoria[:-1].title()
            cap = f" {a.capacidad}{unidad}" if a.capacidad else ""
            nombre = f"{tipo} {(a.marca or '').title()} {a.codigo_modelo or ' '.join(a.modelo_tokens).upper()}{cap}"
        elif a.categoria == "motos":
            cc = f" {a.capacidad}cc" if a.capacidad else ""
            modelo = " ".join(t for t in a.modelo_tokens if t != a.marca).upper()
            nombre = f"Moto {(a.marca or '').title()} {modelo}{cc}"
        elif a.categoria == "sommiers":
            med = a.medida or ""
            tipo = "Colchón" if med.endswith("-solo-colchon") else "Base" if med.endswith("-solo-base") else "Sommier"
            med = med.replace("-solo-colchon", "").replace("-solo-base", "")
            nombre = f"{tipo} {(a.marca or '').title()} {' '.join(a.modelo_tokens).title()} {med}"
        elif a.categoria == "aires" and a.marca and a.capacidad:  # sin marca o sin BTU: queda el título de la tienda
            medida = a.medida or "split-on-off"
            tipo = medida.removesuffix("-inverter").removesuffix("-on-off")
            clase = "Inverter" if medida.endswith("-inverter") else "On/Off"
            marca = {"hdplay": "HD Play", "jet": "JET", "vcp": "VCP", "lg": "LG", "tcl": "TCL"}.get(a.marca, a.marca.title())
            nombre = f"Aire {marca} {NOMBRE_TIPO_AIRE.get(tipo, tipo.title())} {a.capacidad} BTU {clase}"
        elif a.categoria == "audio" and a.marca:
            marca = {"jbl": "JBL", "lg": "LG"}.get(a.marca, a.marca.title())
            modelo = a.codigo_modelo or " ".join(a.modelo_tokens).title()
            nombre = f"{a.tipo} {marca} {modelo}"
        elif a.categoria == "cocinas" and (n := nombre_cocina([cocinas[i] for i in idx if i in cocinas])):
            nombre = n
        elif (a.categoria == "pequenos" or a.tipo in TIPOS_HOGAR) and (n := nombre_pequeno([pequenos[i] for i in idx if i in pequenos])):
            nombre = n
        else:
            nombre = Counter(ofertas[i].titulo for i in idx).most_common(1)[0][0]
        g = Grupo(clave=f"g{raiz}", categoria=categoria_para_mostrar(a.categoria, [ofertas[i].titulo for i in idx]), nombre=" ".join(nombre.split()),
                  ofertas=[ofertas[i] for i in idx])
        grupos.append(g)
    return grupos
