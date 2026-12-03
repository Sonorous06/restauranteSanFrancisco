"""Acceso a SQLite (app.db). Sin ORM: consultas directas y un esquema único."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("SF_DB_PATH", ROOT / "app.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS categorias (
    clave             TEXT PRIMARY KEY,           -- 'huaraches'
    nombre            TEXT NOT NULL,              -- 'Huaraches'
    singular          TEXT NOT NULL,              -- 'Huarache' (texto para el cliente)
    abrev             TEXT,                       -- 'H' (comanda); NULL en bebidas
    tipo              TEXT NOT NULL,              -- 'platillo' | 'bebida' | 'cerveza'
    descripcion       TEXT,
    precio_adicional  INTEGER NOT NULL DEFAULT 0, -- extra queso/nopal: 28 H/T, 18 Tac/G/Q
    orden             INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS productos (
    clave      TEXT PRIMARY KEY,                  -- 'h-costilla'
    categoria  TEXT NOT NULL REFERENCES categorias(clave),
    nombre     TEXT NOT NULL,                     -- 'Costilla'
    abrev      TEXT NOT NULL,                     -- 'Cost'
    precio     INTEGER NOT NULL,                  -- MXN enteros
    activo     INTEGER NOT NULL DEFAULT 1,
    orden      INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS modificadores (
    clave    TEXT PRIMARY KEY,                    -- 'sin_ceb'
    nombre   TEXT NOT NULL,                       -- 'Sin cebolla' (cliente)
    abrev    TEXT NOT NULL,                       -- 'sin ceb' (comanda)
    grupo    TEXT NOT NULL,                       -- 'preparacion' | 'salsa' | 'coccion' | 'extra' | 'cerveza'
    seleccion TEXT NOT NULL,                      -- 'toggle' | 'radio' (radio = máx. 1 por grupo)
    aplica   TEXT NOT NULL,                       -- tipo de categoría: 'platillo' | 'cerveza'
    precio   INTEGER,                             -- NULL = usa categorias.precio_adicional
    orden    INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS config (
    clave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pedidos (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    creado_en          TEXT NOT NULL,             -- ISO, hora CDMX
    nombre             TEXT NOT NULL,
    telefono           TEXT NOT NULL,             -- 10 dígitos
    todo_por_separado  INTEGER NOT NULL DEFAULT 0,
    limones            INTEGER NOT NULL DEFAULT 0,
    nota               TEXT,
    total              INTEGER NOT NULL,
    mensaje            TEXT NOT NULL,             -- texto exacto enviado a WhatsApp
    estado             TEXT NOT NULL DEFAULT 'enviado'
);

CREATE TABLE IF NOT EXISTS pedido_items (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id        INTEGER NOT NULL REFERENCES pedidos(id),
    producto         TEXT NOT NULL,               -- clave (snapshot)
    descripcion      TEXT NOT NULL,               -- 'Huarache Costilla' (snapshot)
    cantidad         INTEGER NOT NULL,
    precio_unitario  INTEGER NOT NULL,            -- incluye modificadores
    subtotal         INTEGER NOT NULL,
    modificadores    TEXT NOT NULL,               -- JSON con claves
    comanda          TEXT NOT NULL                -- '2 H / Cost c/t V'
);

CREATE INDEX IF NOT EXISTS idx_pedidos_telefono ON pedidos(telefono);
CREATE INDEX IF NOT EXISTS idx_pedidos_creado ON pedidos(creado_en);
"""


@contextmanager
def connect():
    """Conexión por petición: commit al salir sin error, rollback si falla, y siempre cierra."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
