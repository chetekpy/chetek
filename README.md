# Chetek

Comparador de precios de grandes minoristas de Paraguay, **al contado y en cuotas**.
Esta es la parte técnica (recolección, normalización y matching). La app para el usuario final viene después.

## Estado del prototipo

| Tienda | Plataforma | Fuente | Contado | Cuotas |
|---|---|---|---|---|
| Bristol | Fenicio | sitemap + JSON en la página | sí | sí (financiación propia) |
| Alex | Porta Agencia Web | sitemap + JSON `<ficha-producto :skus>` | sí | sí (2 a N cuotas) |
| Nissei | Magento 2 | GraphQL público | sí | no propia (tarjetas bancarias) |
| Inverfin | Shopify | `products.json` + HTML de colecciones | sí | sí |

Listas para sumar con el mismo código: Tienda Gonzalito (Fenicio), Electroban, Olier, Sueñolar, Koala (Porta).

## Uso

```bash
pip install -r requirements.txt
python -m chetek recolectar                       # 4 tiendas, celulares y televisores
python -m chetek recolectar --tiendas alex --limite 20
python -m chetek comparar                         # genera reporte/comparacion.html y .csv
python -m pytest -q
```

## Cómo funciona

1. **Recolectores** (`chetek/collectors/`): uno por plataforma. Se identifican como `ChetekBot`,
   respetan `robots.txt`, esperan 1,5 s entre pedidos a la misma tienda y **no evaden** protecciones anti-bot.
2. **Base de datos** (`chetek/db.py`): SQLite en el prototipo (`ofertas` + `historial_precios`), mismo esquema para PostgreSQL.
3. **Normalización** (`chetek/normalize.py`): marca, modelo, almacenamiento, RAM, pulgadas, código de modelo.
4. **Matching** (`chetek/match.py`): EAN si existe; si no, marca + capacidad + modelo (celulares) o
   marca + código de modelo / pulgadas (TV). Conservador: prefiere no unir antes que unir mal.
5. **Comparación** (`chetek/report.py`): contado más barato, cuota mensual más baja, total financiado y recargo
   (total en cuotas / contado − 1).
