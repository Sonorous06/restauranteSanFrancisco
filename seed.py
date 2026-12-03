"""Carga el menú oficial (CLAUDE.md §3) en app.db.

Uso:
    python seed.py                                  # crea/actualiza el menú
    $env:SF_WHATSAPP_NUMERO="5215512345678"; python seed.py   # además fija el número de WhatsApp

Es idempotente: reemplaza categorías, productos y modificadores, pero NUNCA toca pedidos.
Las abreviaciones de comanda que no vienen en CLAUDE.md §2 están marcadas con  # (propuesta)
para validarlas con las meseras; se cambian aquí y se vuelve a correr el script.
"""
import os

from app import db

# clave, nombre, singular, abrev comanda, tipo, descripción, precio adicional (extra queso/nopal)
CATEGORIAS = [
    ("huaraches", "Huaraches", "Huarache", "H", "platillo",
     "Masa rellena de frijol con salsa, cebolla y queso rallado", 28),
    ("tortas", "Tortas", "Torta", "T", "platillo",
     "Pan con frijol, mayonesa, aguacate, cebolla, jitomate y chiles", 28),
    ("tacos", "Tacos", "Taco", "Tac", "platillo",
     "Doble tortilla, cebolla, cilantro y salsa", 18),
    ("gorditas", "Gorditas", "Gordita", "G", "platillo",
     "Con cilantro, cebolla y queso rallado", 18),
    ("quesadillas", "Quesadillas", "Quesadilla", "Q", "platillo",
     "Tortilla hecha a mano", 18),
    ("bebidas", "Bebidas", "Bebida", None, "bebida", None, 0),
    ("cervezas", "Cervezas", "Cerveza", None, "cerveza", "Prepárala: escarchada, cubana o con clamato", 0),
]

# categoria -> [(nombre, abrev comanda, precio)]
PRODUCTOS = {
    "huaraches": [
        ("Sencillo", "Senc", 50),          # (propuesta)
        ("Nopal", "Nop", 78),              # (propuesta)
        ("Huevo", "Hvo", 88),              # (propuesta)
        ("Jamón", "Jam", 88),              # (propuesta)
        ("Pierna Española", "P Esp", 95),  # (propuesta)
        ("Champiñón", "Champ", 95),
        ("Queso Oaxaca", "Q", 100),
        ("Salchicha", "Salch", 105),       # (propuesta)
        ("Milanesa", "Mila", 105),         # (propuesta)
        ("Longaniza", "Long", 107),        # (propuesta)
        ("Chuleta", "Chul", 110),          # (propuesta)
        ("Chicharrón", "Chich", 112),      # (propuesta)
        ("Bistec", "B", 115),
        ("Hawaiano", "Hawai", 130),
        ("Pollo", "Pollo", 130),           # (propuesta)
        ("Pierna Horneada", "P Horn", 130),  # (propuesta)
        ("Campechano", "Camp", 140),       # (propuesta)
        ("Costilla", "Cost", 145),
        ("Arrachera", "Arr", 180),
        ("Rib-Eye", "Rib", 180),           # (propuesta)
    ],
    "tortas": [
        ("Jamón", "Jam", 88),
        ("Huevo", "Hvo", 88),
        ("Pierna Española", "P Esp", 95),
        ("Salchicha", "Salch", 105),
        ("Milanesa", "Mila", 105),
        ("Bistec", "B", 115),
        ("Hawaiana", "Hawai", 130),
        ("Pierna Horneada", "P Horn", 130),
        ("Pollo", "Pollo", 130),
        ("Cubana", "Cubana", 145),         # (propuesta)
        ("Arrachera", "Arr", 180),
    ],
    "tacos": [
        ("Bistec", "B", 41),
        ("Longaniza", "Long", 41),
        ("Chuleta", "Chul", 45),
        ("Campechano", "Camp", 45),
    ],
    "gorditas": [
        ("Sencilla", "Senc", 45),
        ("Nopal", "Nop", 52),
        ("Queso Oaxaca", "Q", 55),
        ("Bistec", "B", 62),
        ("Longaniza", "Long", 62),
        ("Bistec y Longaniza", "B/Long", 67),  # (propuesta)
    ],
    "quesadillas": [
        ("Queso", "Q", 41),
        ("Chicharrón", "Chich", 41),
        ("Champiñón", "Champ", 41),
        ("Longaniza", "Long", 55),
        ("Bistec", "B", 55),
        ("Campechana", "Camp", 62),
    ],
    "bebidas": [
        ("Agua natural 1 L", "Agua 1L", 48),
        ("Agua natural 750 ml", "Agua 750", 43),
        ("Refresco de lata", "Refresco lata", 40),
        ("Refresco de vidrio", "Refresco vidrio", 35),
        ("Agua mineral", "Mineral", 40),
        ("Agua mineral preparada", "Mineral prep", 55),
        ("Sangría", "Sangría", 40),
        ("Sangría preparada", "Sangría prep", 55),
        ("Café", "Café", 30),
        ("Jugo de naranja", "Jugo naranja", 45),
        ("Jugo verde", "Jugo verde", 55),
        ("Agua embotellada 500 ml", "Botella 500", 20),
        ("Agua embotellada 1 L", "Botella 1L", 23),
        ("Té", "Té", 25),
        ("Licuado", "Licuado", 50),
    ],
    "cervezas": [
        ("Corona", "Corona", 45),
        ("Victoria", "Victoria", 45),
        ("Modelo Especial", "Modelo", 47),
        ("Negra Modelo", "Negra", 47),
        ("Pacífico", "Pacífico", 47),
    ],
}

# clave, nombre cliente, abrev comanda, grupo, selección, aplica a tipo, precio (None = precio_adicional de la categoría)
MODIFICADORES = [
    ("sin_ceb", "Sin cebolla", "sin ceb", "preparacion", "toggle", "platillo", 0),
    ("salsa_v", "Salsa verde", "V", "salsa", "radio", "platillo", 0),
    ("salsa_r", "Salsa roja", "R", "salsa", "radio", "platillo", 0),
    ("salsa_rv", "Campechana (roja y verde)", "R/V", "salsa", "radio", "platillo", 0),
    ("salsa_aparte", "Salsas roja y verde aparte", "(R y V aparte)", "salsa", "radio", "platillo", 0),
    ("bien_cocido", "Bien cocido", "bien cocido", "coccion", "radio", "platillo", 0),
    ("dorado", "Dorado", "dorado", "coccion", "radio", "platillo", 0),
    ("extra_queso", "Extra queso", "+ extra Q", "extra", "toggle", "platillo", None),
    ("extra_nopal", "Extra nopal", "+ extra Nop", "extra", "toggle", "platillo", None),
    ("escarchado", "Escarchada", "escarchada", "cerveza", "toggle", "cerveza", 15),
    ("cubana", "Cubana", "cubana", "cerveza", "toggle", "cerveza", 25),
    ("clamato", "Con clamato", "c/ clamato", "cerveza", "toggle", "cerveza", 25),
]

PREFIJO = {"huaraches": "h", "tortas": "t", "tacos": "tac", "gorditas": "g",
           "quesadillas": "q", "bebidas": "beb", "cervezas": "cer"}


def slug(texto: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return "-".join("".join(ch if ch.isalnum() else " " for ch in t).split())


def seed(conn) -> None:
    db.init_schema(conn)
    conn.execute("DELETE FROM productos")
    conn.execute("DELETE FROM categorias")
    conn.execute("DELETE FROM modificadores")

    conn.executemany(
        "INSERT INTO categorias (clave, nombre, singular, abrev, tipo, descripcion, precio_adicional, orden)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(*c, i) for i, c in enumerate(CATEGORIAS)],
    )
    filas, orden = [], 0
    for cat, prods in PRODUCTOS.items():
        for nombre, abrev, precio in prods:
            filas.append((f"{PREFIJO[cat]}-{slug(nombre)}", cat, nombre, abrev, precio, orden))
            orden += 1
    conn.executemany(
        "INSERT INTO productos (clave, categoria, nombre, abrev, precio, orden) VALUES (?, ?, ?, ?, ?, ?)", filas)
    conn.executemany(
        "INSERT INTO modificadores (clave, nombre, abrev, grupo, seleccion, aplica, precio, orden)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(*m, i) for i, m in enumerate(MODIFICADORES)],
    )

    # Config: no se pisa lo ya configurado, salvo que se pase por variable de entorno.
    conn.execute("INSERT OR IGNORE INTO config VALUES ('precio_limon', '15')")
    conn.execute("INSERT OR IGNORE INTO config VALUES ('whatsapp_numero', '5210000000000')")
    numero = os.environ.get("SF_WHATSAPP_NUMERO")
    if numero:
        conn.execute("UPDATE config SET valor = ? WHERE clave = 'whatsapp_numero'",
                     ("".join(ch for ch in numero if ch.isdigit()),))


if __name__ == "__main__":
    with db.connect() as conn:
        seed(conn)
        n = conn.execute("SELECT COUNT(*) FROM productos").fetchone()[0]
        wa = conn.execute("SELECT valor FROM config WHERE clave = 'whatsapp_numero'").fetchone()[0]
    print(f"OK: {n} productos cargados en {db.DB_PATH}")
    if wa == "5210000000000":
        print("AVISO: whatsapp_numero es un marcador. Define SF_WHATSAPP_NUMERO (ej. 5215512345678) y vuelve a correr.")
    else:
        print(f"WhatsApp destino: {wa}")
