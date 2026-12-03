import os
import tempfile
from pathlib import Path
from urllib.parse import unquote

import pytest

os.environ["SF_DB_PATH"] = str(Path(tempfile.mkdtemp()) / "test.db")

from fastapi.testclient import TestClient  # noqa: E402

from app import db  # noqa: E402
from app.main import app  # noqa: E402
import seed  # noqa: E402


@pytest.fixture(autouse=True)
def base():
    with db.connect() as conn:
        seed.seed(conn)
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
