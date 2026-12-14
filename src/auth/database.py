"""Base de datos SQLite para usuarios y perfiles."""

import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path("data/usuarios.db")


def get_connection() -> sqlite3.Connection:
    """Obtiene una conexión a la base de datos SQLite."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Inicializa la base de datos y crea la tabla de usuarios si no existe."""
    conn = get_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                perfil TEXT NOT NULL CHECK (perfil IN ('consultor', 'documentalista', 'administrador')),
                activo INTEGER NOT NULL DEFAULT 1,
                fecha_creado TEXT NOT NULL DEFAULT (datetime('now'))
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def usuario_existe(username: str) -> bool:
    """Verifica si un usuario ya existe en la base de datos."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT 1 FROM usuarios WHERE username = ?", (username,)
        )
        return cursor.fetchone() is not None
    finally:
        conn.close()


def crear_usuario(username: str, password: str, perfil: str) -> bool:
    """Crea un nuevo usuario. Retorna True si se creó, False si ya existe."""
    if usuario_existe(username):
        return False

    import hashlib
    import os

    salt = os.urandom(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, 100_000
    )
    # Guardamos salt + hash juntos para no necesitar columna extra
    hash_completo = salt + password_hash

    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO usuarios (username, password_hash, perfil) VALUES (?, ?, ?)",
            (username, hash_completo.hex(), perfil),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def verificar_usuario(username: str, password: str) -> Optional[dict]:
    """Verifica las credenciales y retorna los datos del usuario si son válidas."""
    import hashlib

    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM usuarios WHERE username = ? AND activo = 1",
            (username,),
        )
        fila = cursor.fetchone()
        if fila is None:
            return None

        hash_completo = bytes.fromhex(fila["password_hash"])
        salt = hash_completo[:16]
        password_hash_guardado = hash_completo[16:]

        password_hash_calculado = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, 100_000
        )

        if password_hash_calculado == password_hash_guardado:
            return {
                "id": fila["id"],
                "username": fila["username"],
                "perfil": fila["perfil"],
                "activo": bool(fila["activo"]),
            }
        return None
    finally:
        conn.close()


def listar_usuarios() -> list:
    """Lista todos los usuarios (sin contraseñas)."""
    conn = get_connection()
    try:
        cursor = conn.execute(
            "SELECT id, username, perfil, activo, fecha_creado FROM usuarios ORDER BY id"
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def eliminar_usuario(user_id: int) -> bool:
    """Elimina un usuario por ID. Retorna True si se eliminó."""
    conn = get_connection()
    try:
        cursor = conn.execute("DELETE FROM usuarios WHERE id = ?", (user_id,))
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def crear_usuario_predeterminado(username: str, password: str, perfil: str) -> None:
    """Crea un usuario predeterminado si no existe."""
    if not usuario_existe(username):
        crear_usuario(username, password, perfil)


def inicializar_usuarios_predeterminados() -> None:
    """Crea los tres usuarios predeterminados si no existen."""
    crear_usuario_predeterminado("consultor", "consultor123", "consultor")
    crear_usuario_predeterminado("documentalista", "documentalista123", "documentalista")
    crear_usuario_predeterminado("admin", "admin123", "administrador")
