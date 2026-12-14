"""Gestión de autenticación y sesión en Streamlit."""

import streamlit as st

from src.auth.database import (
    init_db,
    inicializar_usuarios_predeterminados,
    listar_usuarios,
    crear_usuario,
    eliminar_usuario,
    verificar_usuario,
)


def init_auth() -> None:
    """Inicializa la base de datos de usuarios y la sesión de autenticación."""
    init_db()
    inicializar_usuarios_predeterminados()

    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if "usuario" not in st.session_state:
        st.session_state.usuario = None


def login(username: str, password: str) -> bool:
    """Intenta autenticar al usuario. Retorna True si tiene éxito."""
    from src.auth.database import verificar_usuario

    usuario = verificar_usuario(username, password)
    if usuario:
        st.session_state.authenticated = True
        st.session_state.usuario = usuario
        return True
    return False


def logout() -> None:
    """Cierra la sesión del usuario actual."""
    st.session_state.authenticated = False
    st.session_state.usuario = None


def requiere_auth() -> bool:
    """Retorna True si el usuario está autenticado."""
    return st.session_state.get("authenticated", False)


def obtener_usuario() -> dict:
    """Retorna los datos del usuario autenticado."""
    return st.session_state.get("usuario", {})
