"""Cálculo de precios y formato de mensajes (cliente + comanda abreviada).

Todo precio se recalcula aquí, en el servidor, a partir del catálogo en SQLite:
el total que muestra el navegador es sólo una vista previa.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from urllib.parse import quote

# Orden en que se escriben los modificadores en la comanda: c/t | sin ceb, salsa, cocción, extras.
ORDEN_GRUPOS = ["preparacion", "salsa", "coccion", "extra", "cerveza"]


class PedidoInvalido(ValueError):
    pass


@dataclass
class Linea:
    producto: str
    descripcion: str          # 'Huarache Costilla'
    cantidad: int
    precio_unitario: int
    subtotal: int
    modificadores: list[str]  # claves
    detalle_cliente: list[str] = field(default_factory=list)  # ['Con todo', 'Salsa verde', 'Extra queso (+$28)']
    comanda: str = ""         # '2 H / Cost c/t V + extra Q'


@dataclass
class PedidoCalculado:
    lineas: list[Linea]
    limones: int
    precio_limon: int
    todo_por_separado: bool
    nota: str | None
    total: int


def cargar_catalogo(conn: sqlite3.Connection):
    cats = {r["clave"]: dict(r) for r in conn.execute("SELECT * FROM categorias")}
    prods = {r["clave"]: dict(r) for r in conn.execute("SELECT * FROM productos WHERE activo = 1")}
    mods = {r["clave"]: dict(r) for r in conn.execute("SELECT * FROM modificadores")}
    config = {r["clave"]: r["valor"] for r in conn.execute("SELECT * FROM config")}
    return cats, prods, mods, config


def precio_modificador(mod: dict, cat: dict) -> int:
    return mod["precio"] if mod["precio"] is not None else cat["precio_adicional"]


def mxn(n: int) -> str:
    return f"${n:,}"


def calcular(conn: sqlite3.Connection, items: list[dict], limones: int,
             todo_por_separado: bool, nota: str | None) -> PedidoCalculado:
    cats, prods, mods, config = cargar_catalogo(conn)
    precio_limon = int(config.get("precio_limon", 15))
    lineas: list[Linea] = []

    for item in items:
        prod = prods.get(item["producto"])
        if not prod:
            raise PedidoInvalido(f"Producto no disponible: {item['producto']}")
        cat = cats[prod["categoria"]]

        claves = list(dict.fromkeys(item.get("modificadores") or []))  # sin duplicados
        elegidos = []
        grupos_radio: set[str] = set()
        for c in claves:
            mod = mods.get(c)
            if not mod or mod["aplica"] != cat["tipo"]:
                raise PedidoInvalido(f"'{c}' no aplica a {cat['singular']} {prod['nombre']}")
            if mod["seleccion"] == "radio":
                if mod["grupo"] in grupos_radio:
                    raise PedidoInvalido(f"Sólo se permite una opción de {mod['grupo']}")
                grupos_radio.add(mod["grupo"])
            elegidos.append(mod)
        elegidos.sort(key=lambda m: (ORDEN_GRUPOS.index(m["grupo"]), m["orden"]))

        cantidad = int(item["cantidad"])
        unit = prod["precio"] + sum(precio_modificador(m, cat) for m in elegidos)
        desc = f"{cat['singular']} {prod['nombre']}" if cat["tipo"] == "platillo" else prod["nombre"]

        # --- Texto cliente
        detalle: list[str] = []
        if cat["tipo"] == "platillo" and not any(m["clave"] == "sin_ceb" for m in elegidos):
            detalle.append("Con todo")
        for m in elegidos:
            p = precio_modificador(m, cat)
            detalle.append(f"{m['nombre']} (+{mxn(p)})" if p else m["nombre"])

        # --- Comanda abreviada
        base = f"{cat['abrev']} / {prod['abrev']}" if cat["abrev"] else prod["abrev"]
        partes = [f"{cantidad} {base}"]
        if cat["tipo"] == "platillo" and not any(m["clave"] == "sin_ceb" for m in elegidos):
            partes.append("c/t")
        partes += [m["abrev"] for m in elegidos]

        lineas.append(Linea(
            producto=prod["clave"], descripcion=desc, cantidad=cantidad,
            precio_unitario=unit, subtotal=unit * cantidad,
            modificadores=[m["clave"] for m in elegidos],
            detalle_cliente=detalle, comanda=" ".join(partes),
        ))

    total = sum(l.subtotal for l in lineas) + limones * precio_limon
    return PedidoCalculado(lineas, limones, precio_limon, todo_por_separado, nota or None, total)


def formatear_mensaje(p: PedidoCalculado, pedido_id: int, nombre: str, telefono: str, hora: str) -> str:
    tel = f"{telefono[:2]} {telefono[2:6]} {telefono[6:]}"
    out = [
        f"*PEDIDO PARA LLEVAR #{pedido_id}*",
        f"Cliente: {nombre}",
        f"Tel: {tel}",
        f"Hora: {hora}",
        "",
        "*Tu pedido:*",
    ]
    for l in p.lineas:
        out.append(f"• {l.cantidad} x {l.descripcion} — {mxn(l.subtotal)}")
        if l.detalle_cliente:
            out.append(f"   {' · '.join(l.detalle_cliente)}")
    if p.limones:
        out.append(f"• {p.limones} x Orden de limón — {mxn(p.limones * p.precio_limon)}")
    if p.todo_por_separado:
        out.append("• Empacar todo por separado")
    if p.nota:
        out.append(f"Nota: {p.nota}")
    out += ["", f"*TOTAL: {mxn(p.total)}*", "", "------------------", "*COMANDA*"]
    for l in p.lineas:
        out.append(l.comanda)
    if p.limones:
        out.append(f"+ {p.limones} limón")
    if p.todo_por_separado:
        out.append("(TODO POR SEPARADO)")
    if p.nota:
        out.append(f"Nota: {p.nota}")
    out.append(f"Total {mxn(p.total)} · #{pedido_id}")
    return "\n".join(out)


def wa_url(numero: str, mensaje: str) -> str:
    return f"https://wa.me/{numero}?text={quote(mensaje, safe='')}"
