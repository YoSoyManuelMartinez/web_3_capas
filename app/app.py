"""Lista de la compra web (Flask + PostgreSQL) para la práctica web3capas."""

import os
import socket

import psycopg2
from flask import Flask, redirect, render_template_string, request, url_for

app = Flask(__name__)

DB_HOST = os.environ.get("DB_HOST", "db")
DB_NAME = os.environ.get("DB_NAME", "appdb")
DB_USER = os.environ.get("DB_USER", "appuser")
DB_PASSWORD_FILE = os.environ.get("DB_PASSWORD_FILE", "/run/secrets/db_password")

_tabla_lista = False

PLANTILLA = """
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>Lista de la compra</title>
  <style>
    body { font-family: sans-serif; max-width: 480px; margin: 2rem auto; padding: 0 1rem; }
    li { display: flex; justify-content: space-between; align-items: center; padding: .3rem 0; }
    form.inline { display: inline; }
    .msg { color: #a00; }
    small { color: #666; }
  </style>
</head>
<body>
  <h1>Lista de la compra</h1>
  {% if mensaje %}<p class="msg">{{ mensaje }}</p>{% endif %}
  <form method="post" action="{{ url_for('anadir') }}">
    <input name="nombre" maxlength="100" placeholder="Objeto" required autofocus>
    <button>Añadir</button>
  </form>
  {% if objetos %}
  <ul>
    {% for id, nombre in objetos %}
    <li>
      <span>{{ nombre }}</span>
      <form class="inline" method="post" action="{{ url_for('eliminar', objeto_id=id) }}">
        <button>Eliminar</button>
      </form>
    </li>
    {% endfor %}
  </ul>
  {% else %}
  <p>La lista está vacía.</p>
  {% endif %}
  <small>Atendido por: {{ host }}</small>
</body>
</html>
"""


def leer_password() -> str:
    with open(DB_PASSWORD_FILE, encoding="utf-8") as f:
        return f.read().strip()


def conectar():
    return psycopg2.connect(
        host=DB_HOST,
        dbname=DB_NAME,
        user=DB_USER,
        password=leer_password(),
        connect_timeout=3,
    )


def asegurar_tabla() -> None:
    """Crea la tabla si no existe. El lock evita carreras entre app1 y app2."""
    global _tabla_lista
    if _tabla_lista:
        return
    conn = conectar()
    try:
        with conn, conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(42)")
            cur.execute(
                "CREATE TABLE IF NOT EXISTS objetos ("
                "id SERIAL PRIMARY KEY, nombre VARCHAR(100) NOT NULL)"
            )
            cur.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS objetos_nombre_uq "
                "ON objetos (lower(nombre))"
            )
        _tabla_lista = True
    finally:
        conn.close()


@app.errorhandler(psycopg2.Error)
@app.errorhandler(OSError)
def error_bd(_exc):
    return "Base de datos no disponible", 503


@app.get("/healthz")
def healthz():
    # Liveness: no toca la BD, para que un fallo de BD no tumbe las réplicas.
    return "ok", 200


@app.get("/")
def inicio():
    asegurar_tabla()
    conn = conectar()
    try:
        with conn, conn.cursor() as cur:
            cur.execute("SELECT id, nombre FROM objetos ORDER BY id")
            objetos = cur.fetchall()
    finally:
        conn.close()
    return render_template_string(
        PLANTILLA,
        objetos=objetos,
        host=socket.gethostname(),
        mensaje=request.args.get("mensaje"),
    )


@app.post("/add")
def anadir():
    nombre = request.form.get("nombre", "").strip()[:100]
    if not nombre:
        return redirect(url_for("inicio", mensaje="No has escrito nada."))
    asegurar_tabla()
    conn = conectar()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO objetos (nombre) VALUES (%s) ON CONFLICT DO NOTHING",
                (nombre,),
            )
            repetido = cur.rowcount == 0
    finally:
        conn.close()
    if repetido:
        return redirect(url_for("inicio", mensaje=f"'{nombre}' ya está en la lista."))
    return redirect(url_for("inicio"))


@app.post("/delete/<int:objeto_id>")
def eliminar(objeto_id: int):
    asegurar_tabla()
    conn = conectar()
    try:
        with conn, conn.cursor() as cur:
            cur.execute("DELETE FROM objetos WHERE id = %s", (objeto_id,))
    finally:
        conn.close()
    return redirect(url_for("inicio"))