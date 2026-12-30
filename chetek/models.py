"""Modelos de datos comunes a todos los recolectores."""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from typing import Optional


_OUTLET_RE = re.compile(r"\b(outlet|exhibici[oó]n)\b", re.I)
_ULTIMAS_RE = re.compile(r"\b[uú]ltimas?\s+unidad(es)?\b", re.I)
_DETALLES_RE = re.compile(r"\bcon\s+detalles?\b(?!\s+[a-záéíóúñ])", re.I)  # no "con detalles blancos", que es el diseño


@dataclass
class PlanCuotas:
    """Un plan de financiación: n cuotas de monto_cuota guaraníes."""
    n_cuotas: int
    monto_cuota: int
    tipo: str = "propia"  # "propia" (financiación de la tienda) o "tarjeta"

    @property
    def total(self) -> int:
        return self.n_cuotas * self.monto_cuota


@dataclass
class Oferta:
    """Un producto tal como lo publica una tienda, con su precio."""
    tienda: str
    sku_tienda: str
    titulo: str
    url: str
    precio_contado: int
    precio_lista: Optional[int] = None  # precio "antes" si hay descuento
    marca: Optional[str] = None
    categoria_tienda: Optional[str] = None
    ean: Optional[str] = None
    en_stock: Optional[bool] = None
    imagen: Optional[str] = None
    planes: list[PlanCuotas] = field(default_factory=list)
    nota_cuotas: Optional[str] = None
    # "outlet", "detalles" (con detalles), "ultimas" (últimas unidades) "pedido" (a pedido, no se compra directo), "bloqueado" (celular que viene con SIM lock de la operadora)
    # o "confirmar" (la tienda publica precios contradictorios del mismo producto),
    # o "sincontado" (solo publica cuotas: compite por la cuota, no por el contado): se muestra con su aviso, pero nunca gana (21/12/2026)
    aviso: Optional[str] = None

    def __post_init__(self):
        if not self.aviso:  # hay tiendas que lo ponen en el nombre ("SILLA FIJA ... OUTLET")
            avisos = (("outlet", _OUTLET_RE), ("detalles", _DETALLES_RE), ("ultimas", _ULTIMAS_RE))
            self.aviso = next((a for a, patron in avisos if patron.search(self.titulo or "")), None)

    @property
    def sin_contado(self) -> bool:
        """La tienda publica solo las cuotas: precio_contado es el total financiado y no se muestra (Tigo, 29/12/2026)."""
        return self.aviso == "sincontado"

    def plan(self, n: int) -> Optional[PlanCuotas]:
        return next((p for p in self.planes if p.n_cuotas == n), None)

    @property
    def cuota_minima(self) -> Optional[PlanCuotas]:
        return min(self.planes, key=lambda p: p.monto_cuota, default=None)

    def recargo(self, plan: PlanCuotas) -> float:
        """Recargo del plan sobre el precio contado (0.25 = 25 %)."""
        return plan.total / self.precio_contado - 1 if self.precio_contado else 0.0

    def to_dict(self) -> dict:
        return asdict(self)
