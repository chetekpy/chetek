"""Modelos de datos comunes a todos los recolectores."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional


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
