# Estado Actual del Proyecto
- **Fase:** Fase 1 (MVP Armador de Huaraches Para Llevar) — **construida y probada en local** (2026-12-02). Falta configurar el número real de WhatsApp y validar abreviaciones con las meseras.

## Completado
- Diagnóstico operativo, diccionario de abreviaciones y menú oficial en `CLAUDE.md`.
- **Backend FastAPI + SQLite** (`app/`):
  - `GET /api/menu` — categorías, productos, modificadores y precio de limón.
  - `POST /api/pedidos` — valida, **recalcula precios en servidor** (el total del navegador es sólo vista previa), guarda pedido + teléfono + renglones en `app.db` y devuelve el mensaje y el enlace `wa.me`.
  - `app/comanda.py` — arma el mensaje con dos bloques: resumen claro para el cliente y **COMANDA** abreviada para la mesera (`2 H / Cost c/t V + extra Q`, `3 Tac / B sin ceb (R y V aparte)`, `+ 1 limón`, `(TODO POR SEPARADO)`).
- **`seed.py`** — carga 67 productos (7 categorías) y 12 modificadores. Idempotente; nunca borra pedidos.
- **Frontend móvil** (`static/index.html`, Tailwind compilado local + Alpine por CDN): pestañas de categoría, hoja para configurar cada platillo (sin cebolla, salsa V/R/campechana/aparte, bien cocido/dorado, extra queso/nopal con precio según categoría, extras de cerveza), carrito con cantidades, orden de limón, todo por separado, nombre, teléfono, nota, total en tiempo real y carrito guardado en el navegador.
- **Horario de pedidos** (`app/horario.py`, hora CDMX): se aceptan pedidos Lun–Vie 9:00–18:45 y Sáb–Dom 10:00–17:45 (corte 15 min antes del cierre). Fuera de esa ventana el cliente puede ver el menú y armar el carrito, pero el botón de envío se deshabilita y aparece un aviso con la próxima apertura ("mañana jueves a las 9:00"). `POST /api/pedidos` también rechaza con **409** fuera de horario. Las ventanas viven sólo en `horario.py` y se entregan al navegador vía `/api/menu`.
- **Tailwind compilado localmente** → `static/tailwind.css` (~14 KB, minificado, versionado en git). Ya no se usa el CDN de desarrollo. Node sólo se necesita para recompilar tras cambiar clases en el HTML (`npm install` y luego `npm run build:css`); el servidor no lo necesita.
- **Pruebas** (`tests/test_pedidos.py`, 17 pasan): menú completo, total y comanda, extra según categoría, rechazos de modificadores/teléfono inválidos, bordes de la ventana de pedidos (8:59, 9:00, 18:44, 18:45, sábado 17:44/17:45), rechazo 409 sin guardar pedido y texto de próxima apertura. Las pruebas fijan la hora, no dependen del reloj. Flujo probado en navegador a 375 px (abierto y cerrado).

## Cómo correrlo
```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
$env:SF_WHATSAPP_NUMERO="521XXXXXXXXXX"; .venv\Scripts\python seed.py
.venv\Scripts\python -m uvicorn app.main:app --port 8000
.venv\Scripts\python -m pytest -q
npm install; npm run build:css   # sólo si cambias clases de Tailwind en static/index.html
```

## Pendientes antes de usarlo con clientes
1. **Número de WhatsApp del restaurante:** hoy es un marcador (`5210000000000`). Correr `seed.py` con `SF_WHATSAPP_NUMERO` (formato `521` + 10 dígitos).
2. **Validar abreviaciones propuestas** con las meseras. Sólo B, Cost, Q, Hawai, Champ y Arr vienen de `CLAUDE.md`; el resto (Senc, Nop, Hvo, Jam, P Esp, Salch, Mila, Long, Chul, Chich, Pollo, P Horn, Camp, Rib, Cubana, B/Long) está marcado `# (propuesta)` en `seed.py`. También confirmar el formato de extras (`+ extra Q`) y de limón (`+ 1 limón`).
3. **Pendiente de definir:** salsa extra y desechables por separado (CLAUDE.md los marca "configurable"; no están en el MVP).
4. **Despliegue:** hosting con HTTPS + QR en mostrador/bolsas apuntando a la URL.
5. Alpine.js aún se carga desde jsDelivr (CDN de producción, versión fija 3.14.8). Opcional: copiarlo a `static/` para no depender de terceros.
6. Días festivos / cierres especiales: hoy el horario es fijo por día de la semana.

## Siguiente paso
- Configurar número real, validar abreviaciones y desplegar. Después: vista simple de pedidos del día para la caja, y Fase 2 (filtro de reseñas por QR).
