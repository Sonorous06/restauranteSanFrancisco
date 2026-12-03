import os
import tempfile
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

import pytest

os.environ["SF_DB_PATH"] = str(Path(tempfile.mkdtemp()) / "test.db")

from fastapi.testclient import TestClient  # noqa: E402

from app import db, horario  # noqa: E402
from app.main import app  # noqa: E402
import seed  # noqa: E402

# 2026-12-02 es miércoles; 2026-12-05 sábado.
MIERCOLES_MEDIODIA = datetime(2026, 12, 2, 13, 0, tzinfo=horario.TZ)


def fijar_hora(monkeypatch, dt):
    monkeypatch.setattr(horario, "ahora", lambda: dt)


@pytest.fixture(autouse=True)
def base(monkeypatch):
    with db.connect() as conn:
        seed.seed(conn)
    fijar_hora(monkeypatch, MIERCOLES_MEDIODIA)  # abierto por defecto, sin depender del reloj
    return TestClient(app)


def pedir(client, **kw):
    body = {"nombre": "Ana", "telefono": "55 1234 5678", "items": [], **kw}
    return client.post("/api/pedidos", json=body)


def test_menu_completo(base):
    d = base.get("/api/menu").json()
    claves = {c["clave"]: len(c["productos"]) for c in d["categorias"]}
    assert claves == {"huaraches": 20, "tortas": 11, "tacos": 4, "gorditas": 6,
                      "quesadillas": 6, "bebidas": 15, "cervezas": 5}


def test_comanda_y_total(base):
    r = pedir(base, limones=1, todo_por_separado=True, items=[
        {"producto": "h-costilla", "cantidad": 2, "modificadores": ["salsa_v", "extra_queso"]},
        {"producto": "tac-bistec", "cantidad": 3, "modificadores": ["sin_ceb", "salsa_aparte"]},
        {"producto": "cer-corona", "cantidad": 1, "modificadores": ["escarchado"]},
    ])
    assert r.status_code == 201, r.text
    d = r.json()
    # 2*(145+28) + 3*41 + (45+15) + 15
    assert d["total"] == 346 + 123 + 60 + 15
    m = d["mensaje"]
    assert "2 H / Cost c/t V + extra Q" in m
    assert "3 Tac / B sin ceb (R y V aparte)" in m
    assert "1 Corona escarchada" in m
    assert "(TODO POR SEPARADO)" in m
    assert "+ 1 limón" in m
    assert "2 x Huarache Costilla — $346" in m
    assert d["wa_url"].startswith("https://wa.me/")
    assert unquote(d["wa_url"].split("text=")[1]) == m

    with db.connect() as conn:
        row = conn.execute("SELECT telefono, total FROM pedidos WHERE id = ?", (d["id"],)).fetchone()
        assert (row["telefono"], row["total"]) == ("5512345678", d["total"])
        assert conn.execute("SELECT COUNT(*) FROM pedido_items WHERE pedido_id = ?", (d["id"],)).fetchone()[0] == 3


def test_extra_precio_segun_categoria(base):
    d = pedir(base, items=[{"producto": "g-bistec", "cantidad": 1, "modificadores": ["extra_nopal"]}]).json()
    assert d["total"] == 62 + 18


@pytest.mark.parametrize("items,err", [
    ([{"producto": "h-costilla", "cantidad": 1, "modificadores": ["salsa_v", "salsa_r"]}], "una opción"),
    ([{"producto": "beb-cafe", "cantidad": 1, "modificadores": ["sin_ceb"]}], "no aplica"),
    ([{"producto": "no-existe", "cantidad": 1}], "no disponible"),
])
def test_rechaza_invalidos(base, items, err):
    r = pedir(base, items=items)
    assert r.status_code == 422 and err in r.json()["detail"]


def test_telefono_invalido(base):
    r = pedir(base, telefono="123", items=[{"producto": "h-bistec", "cantidad": 1}])
    assert r.status_code == 422


@pytest.mark.parametrize("dt,acepta", [
    (datetime(2026, 12, 2, 8, 59), False),   # miércoles antes de abrir
    (datetime(2026, 12, 2, 9, 0), True),
    (datetime(2026, 12, 2, 18, 44), True),
    (datetime(2026, 12, 2, 18, 45), False),  # corte 15 min antes de las 19:00
    (datetime(2026, 12, 5, 9, 30), False),   # sábado abre 10:00
    (datetime(2026, 12, 5, 17, 44), True),
    (datetime(2026, 12, 5, 17, 45), False),  # corte 15 min antes de las 18:00
])
def test_ventana_de_pedidos(dt, acepta):
    assert horario.acepta_pedidos(dt.replace(tzinfo=horario.TZ)) is acepta


def test_rechaza_fuera_de_horario(base, monkeypatch):
    def contar():
        with db.connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]

    antes = contar()
    fijar_hora(monkeypatch, datetime(2026, 12, 4, 18, 50, tzinfo=horario.TZ))  # viernes
    r = pedir(base, items=[{"producto": "h-bistec", "cantidad": 1}])
    assert r.status_code == 409
    assert "mañana sábado a las 10:00" in r.json()["detail"]
    assert contar() == antes


def test_aviso_antes_de_abrir():
    dt = datetime(2026, 12, 6, 7, 0, tzinfo=horario.TZ)  # domingo temprano
    assert "hoy a las 10:00" in horario.aviso_cerrado(dt)


def test_menu_expone_horario(base):
    assert base.get("/api/menu").json()["horario"] == {
        "entre_semana": [540, 1125], "fin_de_semana": [600, 1065]}
