"""San Francisco Huaraches — API del Armador de Pedidos Para Llevar (Fase 1)."""
from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from . import db, horario
from .comanda import PedidoInvalido, calcular, formatear_mensaje, wa_url

STATIC = Path(__file__).resolve().parent.parent / "static"

app = FastAPI(title="San Francisco Huaraches — Pedidos Para Llevar")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


# ---------- Modelos de entrada ----------
class ItemIn(BaseModel):
    producto: str
    cantidad: int = Field(ge=1, le=50)
    modificadores: list[str] = Field(default_factory=list, max_length=12)


class PedidoIn(BaseModel):
    nombre: str = Field(min_length=1, max_length=60)
    telefono: str
    items: list[ItemIn] = Field(min_length=1, max_length=40)
    todo_por_separado: bool = False
    limones: int = Field(default=0, ge=0, le=20)
    nota: str | None = Field(default=None, max_length=200)

    @field_validator("nombre", "nota")
    @classmethod
    def limpiar(cls, v):
        if v is None:
            return v
        v = " ".join(v.split())
        return v or None

    @field_validator("telefono")
    @classmethod
    def validar_tel(cls, v: str) -> str:
        digitos = re.sub(r"\D", "", v)
        if len(digitos) == 12 and digitos.startswith("52"):
            digitos = digitos[2:]
        elif len(digitos) == 13 and digitos.startswith("521"):
            digitos = digitos[3:]
        if len(digitos) != 10:
            raise ValueError("El teléfono debe tener 10 dígitos")
        return digitos


# ---------- Rutas ----------
@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/menu")
def menu():
    with db.connect() as conn:
        cats = [dict(r) for r in conn.execute("SELECT * FROM categorias ORDER BY orden")]
        prods = [dict(r) for r in conn.execute(
            "SELECT clave, categoria, nombre, abrev, precio FROM productos WHERE activo = 1 ORDER BY orden")]
        mods = [dict(r) for r in conn.execute("SELECT * FROM modificadores ORDER BY orden")]
        config = {r["clave"]: r["valor"] for r in conn.execute("SELECT * FROM config")}
    for c in cats:
        c["productos"] = [p for p in prods if p["categoria"] == c["clave"]]
    return {
        "categorias": cats,
        "modificadores": mods,
        "precio_limon": int(config.get("precio_limon", 15)),
        "horario": horario.para_cliente(),
    }


@app.post("/api/pedidos", status_code=201)
def crear_pedido(pedido: PedidoIn):
    ahora = horario.ahora()
    if not horario.acepta_pedidos(ahora):
        raise HTTPException(status_code=409, detail=horario.aviso_cerrado(ahora))
    with db.connect() as conn:
        try:
            calc = calcular(conn, [i.model_dump() for i in pedido.items],
                            pedido.limones, pedido.todo_por_separado, pedido.nota)
        except PedidoInvalido as e:
            raise HTTPException(status_code=422, detail=str(e))

        numero = conn.execute("SELECT valor FROM config WHERE clave = 'whatsapp_numero'").fetchone()
        if not numero:
            raise HTTPException(status_code=500, detail="Falta configurar whatsapp_numero (corre seed.py)")

        cur = conn.execute(
            "INSERT INTO pedidos (creado_en, nombre, telefono, todo_por_separado, limones, nota, total, mensaje)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, '')",
            (ahora.isoformat(timespec="seconds"), pedido.nombre, pedido.telefono,
             int(calc.todo_por_separado), calc.limones, calc.nota, calc.total),
        )
        pedido_id = cur.lastrowid
        mensaje = formatear_mensaje(calc, pedido_id, pedido.nombre, pedido.telefono, ahora.strftime("%H:%M"))
        conn.execute("UPDATE pedidos SET mensaje = ? WHERE id = ?", (mensaje, pedido_id))
        conn.executemany(
            "INSERT INTO pedido_items (pedido_id, producto, descripcion, cantidad, precio_unitario,"
            " subtotal, modificadores, comanda) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [(pedido_id, l.producto, l.descripcion, l.cantidad, l.precio_unitario, l.subtotal,
              json.dumps(l.modificadores), l.comanda) for l in calc.lineas],
        )

    return {
        "id": pedido_id,
        "total": calc.total,
        "mensaje": mensaje,
        "wa_url": wa_url(numero["valor"], mensaje),
    }
