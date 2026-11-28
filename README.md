# Chetek

Comparador de precios de grandes minoristas de Paraguay, **al contado y en cuotas**.
Esta es la parte técnica (recolección, normalización y matching). La app para el usuario final viene después.

## Estado del prototipo

Categorías: celulares, televisores, heladeras, lavarropas, motos y sommiers.

| Tienda | Plataforma | Fuente | Cuotas |
|---|---|---|---|
| Bristol | Fenicio | sitemap + JSON en la página | propias |
| Tienda Gonzalito | Fenicio | sitemap + JSON en la página | propias |
| Alex | Porta Agencia Web | sitemap + `<ficha-producto :skus>` | propias |
| Electroban | Porta Agencia Web | sitemap + `<add-to-cart-with-input>` | propias |
| González Giménez | Porta Agencia Web | sitemap + `<ficha-producto>` | propias (usa la cuota promocional) |
| Olier, Sueñolar, Koala | Porta Agencia Web | API de listado `/get-productos` (no tienen sitemap) | propias |
| Nissei | Magento 2 | GraphQL público | con tarjetas bancarias (no propias) |
| Inverfin | Shopify | `products.json` + HTML de colecciones | propias |
| Electrojet | Next.js propio | sitemap + HTML | propias |
| Chacomer | Magento | recolector listo, **desactivado**: su robots.txt bloquea `/media/` (sitemaps) y la paginación | propias |
| Electrofácil | ? | el sitio no responde (28/11/2026) | ? |

## Uso

```bash
pip install -r requirements.txt
python -m chetek recolectar                       # todas las tiendas y categorías (una base)
# o en paralelo, una base por tienda:
for t in bristol alex nissei inverfin; do python -m chetek --db data/$t.db recolectar --tiendas $t & done; wait
python -m chetek --db "data/*.db" comparar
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
