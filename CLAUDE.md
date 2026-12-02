# CLAUDE.md - San Francisco Huaraches (Operación & Crecimiento)

## 1. Contexto y Regla de Oro (CERO FRICCIÓN)
- **Negocio:** San Francisco Huaraches (Av. José María Castorena, Cuajimalpa, CDMX).
- **Horario:** Lun-Vie 09:00 - 19:00 | Sáb-Dom 10:00 - 18:00.
- **Regla de Oro:** NO reemplazar las comandas de papel carbón en mesa ni el control de caja. Todo debe operar por detrás para:
  1. Eliminar el caos telefónico en pedidos *para llevar* (liberando a la mesera para atender mejor las mesas).
  2. Filtrar reseñas post-venta mediante QR (4-5 estrellas a Google Maps; 1-3 estrellas a buzón privado en tiempo real).
  3. Gestionar mantenimiento preventivo y directorio de emergencia (campana/trampa de grasa, cortinas, gas, luz, agua).
  4. Reactivar clientes en días tranquilos (Lunes, Martes, Miércoles).

## 2. Diccionario de Abreviaciones en Comanda (Output para WhatsApp)
Cuando se genere un pedido para llevar, el mensaje dirigido al restaurante debe traducirse al formato exacto que usa la cocina/meseras:
- `H / [Carne]` = Huarache (ej. `H / B` Bistec, `H / Cost` Costilla, `H / Q` Queso, `H / Hawai` Hawaiano, `H / Champ` Champiñón, `H / Arr` Arrachera)
- `T / [Carne]` = Torta
- `Tac / [Carne]` = Taco
- `G / [Carne]` = Gordita
- `Q / [Carne]` = Quesadilla
- **Modificadores:** `c/t` (con todo), `sin ceb` (sin cebolla), `V` (salsa verde), `R` (salsa roja), `R/V` (campechana), `(R y V aparte)`, `(TODO POR SEPARADO)`, `bien cocido` / `dorado`.

## 3. Catálogo Oficial y Precios (MXN)
- **Huaraches** (base: masa rellena de frijol con salsa, cebolla y queso rallado):
  Sencillo $50 | Nopal $78 | Huevo $88 | Jamón $88 | Pierna Española $95 | Champiñón $95 | Queso Oaxaca $100 | Salchicha $105 | Milanesa $105 | Longaniza $107 | Chuleta $110 | Chicharrón $112 | Bistec $115 | Hawaiano $130 | Pollo $130 | Pierna Horneada $130 | Campechano $140 | Costilla $145 | Arrachera $180 | Rib-Eye $180.
- **Tortas** (pan con frijol, mayonesa, aguacate, cebolla, jitomate y chiles):
  Jamón $88 | Huevo $88 | Pierna Española $95 | Salchicha $105 | Milanesa $105 | Bistec $115 | Hawaiana $130 | Pierna Horneada $130 | Pollo $130 | Cubana $145 | Arrachera $180.
- **Tacos** (doble tortilla, cebolla, cilantro y salsa):
  Bistec $41 | Longaniza $41 | Chuleta $45 | Campechano $45.
- **Gorditas** (cilantro, cebolla y queso rallado):
  Sencilla $45 | Nopal $52 | Queso Oaxaca $55 | Bistec $62 | Longaniza $62 | Bistec y Longaniza $67.
- **Quesadillas** (tortilla hecha a mano):
  Queso $41 | Chicharrón $41 | Champiñón $41 | Longaniza $55 | Bistec $55 | Campechana $62.
- **Bebidas:** Agua natural 1L $48 / 750ml $43 | Refresco lata $40 / vidrio $35 | Agua mineral $40 (preparada $55) | Sangría $40 (preparada $55) | Café $30 | Jugo Naranja $45 | Jugo Verde $55 | Agua embotellada 500ml $20 / 1L $23 | Té $25 | Licuado $50.
- **Cervezas y Extras Bebida:** Corona/Victoria $45 | Modelo Especial/Negra Modelo/Pacífico $47 | Escarchado $15 | Cubana $25 | Clamato $25.
- **Adicionales y Complementos (Regla explícita en carta):**
  Adicionales Huaraches/Tortas (Queso, Nopal, etc.) +$28 | Adicionales Tacos/Gorditas/Quesadillas +$18 | Orden de limón +$15 | Salsa extra / Desechables por separado (configurable).

## 4. Stack Técnico
- **Backend:** Python (FastAPI) + SQLite (`app.db`).
- **Frontend:** HTML5 + Tailwind CSS + Alpine.js (Mobile-First, carga instantánea).
- **Integración MVP:** Generación de orden en SQLite + redirección a WhatsApp (`https://wa.me/...`) con el resumen estructurado para el cliente y la comanda abreviada para la mesera.
