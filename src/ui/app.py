import streamlit as st
import sys
from pathlib import Path

# Asegurar que el directorio raíz está en sys.path para importaciones absolutas de src
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from src.config import get_settings
from src.vectorstore.store import VectorStoreManager
from src.graph.manager import KnowledgeGraphManager
from src.retrieval.hybrid import HybridRetriever
from src.generation.local_llm import LocalLLMClient
from src.vectorstore.indexer import KnowledgeBaseIndexer
from src.ui.markdown_editor import render_markdown_editor
from src.documentation import DocumentationAgent

settings = get_settings()

# ---------------------------------------------------------------------------
# CSS personalizado: soporte dark / light mode con paleta corporativa
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    /* =====================================================================
       Variables CSS — Modo Light (por defecto)
       ===================================================================== */
    :root {
        --primary: #0E5AA6;
        --primary-dark: #0A3E6E;
        --secondary: #14B8A6;
        --accent: #F59E0B;
        --bg: #F8FAFC;
        --surface: #FFFFFF;
        --text: #0F172A;
        --text-inverse: #FFFFFF;
        --muted: #64748B;
        --border: #E2E8F0;
        --success: #10B981;
        --warning: #F59E0B;
        --error: #EF4444;
        --shadow: 0 1px 3px rgba(0,0,0,0.04);
    }

    /* =====================================================================
       Variables CSS — Modo Dark (gris oscuro + naranja)
       ===================================================================== */
    @media (prefers-color-scheme: dark) {
        :root {
            --primary: #FB923C;
            --primary-dark: #EA580C;
            --secondary: #34D399;
            --accent: #FBBF24;
            --bg: #0F172A;
            --surface: #1E293B;
            --text: #F1F5F9;
            --text-inverse: #0F172A;
            --muted: #94A3B8;
            --border: #334155;
            --success: #34D399;
            --warning: #FBBF24;
            --error: #F87171;
            --shadow: 0 1px 3px rgba(0,0,0,0.3);
        }
    }

    /* =====================================================================
       Aplicación general
       ===================================================================== */
    .stApp {
        background-color: var(--bg) !important;
        color: var(--text) !important;
    }

    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }

    /* =====================================================================
       Títulos
       ===================================================================== */
    h1 {
        color: var(--primary-dark) !important;
        font-weight: 700 !important;
        letter-spacing: -0.5px;
    }

    h2, h3 {
        color: var(--primary) !important;
        font-weight: 600 !important;
    }

    /* =====================================================================
       Sidebar
       ===================================================================== */
    [data-testid="stSidebar"] {
        background-color: var(--surface) !important;
        border-right: 1px solid var(--border);
    }

    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] .stMarkdown h2,
    [data-testid="stSidebar"] .stMarkdown h3 {
        color: var(--primary-dark) !important;
    }

    /* =====================================================================
       Botones primarios
       ===================================================================== */
    .stButton > button[kind="primary"] {
        background-color: var(--primary) !important;
        border: none !important;
        color: var(--text-inverse) !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        padding: 0.6rem 1.2rem !important;
        transition: background-color 0.2s;
    }

    .stButton > button[kind="primary"]:hover {
        background-color: var(--primary-dark) !important;
    }

    /* =====================================================================
       Tarjetas de métrica
       ===================================================================== */
    .metric-card {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 10px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
        box-shadow: var(--shadow);
    }

    .metric-card .label {
        font-size: 0.8rem;
        color: var(--muted);
        text-transform: uppercase;
        letter-spacing: 0.5px;
        font-weight: 600;
        margin-bottom: 0.25rem;
    }

    .metric-card .value {
        font-size: 1.6rem;
        font-weight: 700;
        color: var(--text);
    }

    /* =====================================================================
       Contenedores de chat
       ===================================================================== */
    .stChatMessage {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 12px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
        box-shadow: var(--shadow);
    }

    /* =====================================================================
       Separadores
       ===================================================================== */
    .divider {
        height: 1px;
        background: var(--border);
        margin: 1.5rem 0;
        border: none;
    }

    /* =====================================================================
       Badges de estado
       ===================================================================== */
    .badge {
        display: inline-block;
        padding: 0.15rem 0.6rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.4px;
    }

    .badge-ok {
        background: #D1FAE5;
        color: #065F46;
        border: 1px solid #A7F3D0;
    }

    .badge-warn {
        background: #FEF3C7;
        color: #92400E;
        border: 1px solid #FCD34D;
    }

    .badge-error {
        background: #FEE2E2;
        color: #991B1B;
        border: 1px solid #FCA5A5;
    }

    /* =====================================================================
       Tabs
       ===================================================================== */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
        background: transparent;
    }

    .stTabs [data-baseweb="tab"] {
        background: var(--surface);
        border: 1px solid var(--border);
        border-radius: 8px 8px 0 0;
        color: var(--muted);
        font-weight: 500;
        padding: 0.75rem 1.25rem;
    }

    .stTabs [aria-selected="true"] {
        background: var(--primary) !important;
        color: var(--text-inverse) !important;
        border-color: var(--primary) !important;
    }

    /* =====================================================================
       Inputs y selects
       ===================================================================== */
    .stSelectbox > div > div,
    .stTextInput > div > div,
    .stTextArea > div > div {
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
        background: var(--surface) !important;
        color: var(--text) !important;
    }

    /* =====================================================================
       Alertas
       ===================================================================== */
    .stAlert {
        border-radius: 10px !important;
        border: 1px solid var(--border) !important;
    }

    /* =====================================================================
       Encabezado principal (HTML personalizado)
       ===================================================================== */
    .app-header {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 0.5rem;
    }

    .app-header .icon {
        font-size: 2rem;
    }

    .app-header .title {
        font-size: 1.75rem;
        font-weight: 700;
        color: var(--primary-dark);
        line-height: 1.2;
        margin: 0;
    }

    .app-header .subtitle {
        font-size: 1rem;
        color: var(--muted);
        margin: 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.set_page_config(
    page_title="Graph RAG para Base del Conocimiento - Interfaz Web On-Premise",
    page_icon="📚",
    layout="wide",
)

@st.cache_resource
def init_rag_components():
    vector_store = VectorStoreManager(persist_directory=settings.vector_store_dir)
    graph_manager = KnowledgeGraphManager(persist_path=settings.graph_persist_path)
    retriever = HybridRetriever(vector_store=vector_store, graph_manager=graph_manager)
    return vector_store, graph_manager, retriever

vector_store, graph_manager, retriever = init_rag_components()

# ---------------------------------------------------------------------------
# Encabezado principal
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="app-header">
        <span class="icon">📚</span>
        <div>
            <div class="title">Graph RAG para Base del Conocimiento</div>
            <div class="subtitle">Recuperación Aumentada por Grafo de Conocimiento y Búsqueda Vectorial · <i>On-Premise</i></div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_chat, tab_editor, tab_doc = st.tabs(["💬 Asistente Base del Conocimiento", "📝 Editor Documentos", "📄 Documentar Incidencia"])

# ===========================================================================
# TAB: CHAT
# ===========================================================================
with tab_chat:
    # Sidebar para configuración
    with st.sidebar:
        st.markdown(
            "<div style='display:flex;align-items:center;gap:8px;margin-bottom:1rem;'>"
            "<span style='font-size:1.5rem;'>⚙️</span>"
            "<h2 style='margin:0;'>Configuración</h2>"
            "</div>",
            unsafe_allow_html=True,
        )

        backend = st.selectbox(
            "Backend LLM",
            ["llamacpp", "ollama"],
            index=0 if settings.llm_backend == "llamacpp" else 1,
        )
        base_url = st.text_input("URL Base del LLM", value=settings.llm_base_url)
        timeout = st.slider("Timeout (segundos)", 30, settings.api_max_timeout, settings.llm_timeout)

        st.markdown("---")

        top_k = st.slider("Fragmentos Top-K", 1, 20, settings.default_top_k)
        graph_radius = st.slider("Radio del Grafo", 0, 5, settings.default_graph_radius)

        st.markdown("---")
        st.markdown("### 🔄 Ingesta / Indexación")
        if st.button("Ejecutar Indexación Base del Conocimiento", type="primary", use_container_width=True):
            with st.spinner("Indexando documentos Markdown y actualizando grafo..."):
                try:
                    indexer = KnowledgeBaseIndexer(data_dir=settings.data_dir, vector_dir=settings.vector_store_dir)
                    total = indexer.run_indexing()
                    # Recargar grafo persistido en la instancia cacheada
                    graph_manager.load_from_json(settings.graph_persist_path)
                    st.success(f"¡Indexación completada! Chunks procesados: {total}")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error en indexación: {e}")

        st.markdown("---")
        st.markdown("### 📊 Estadísticas del Grafo")

        num_nodes = len(graph_manager.graph.nodes)
        num_edges = len(graph_manager.graph.edges)

        m1, m2 = st.columns(2)
        with m1:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="label">Nodos</div>
                    <div class="value">{num_nodes}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with m2:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="label">Relaciones</div>
                    <div class="value">{num_edges}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Indicador de estado del backend
        st.markdown("---")
        st.markdown("### 🔌 Estado del Backend")
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="label">Backend</div>
                <div style="display:flex; align-items:center; gap:8px;">
                    <span class="badge badge-ok">● Activo</span>
                    <span style="font-size:0.85rem; color:#64748B;">{backend}</span>
                </div>
                <div style="font-size:0.8rem; color:#64748B; margin-top:0.25rem;">{base_url}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Sección principal de Chat / Consultas
    st.markdown(
        "<h2 style='margin-top:0;'>💬 Asistente de Consultas de la Base del Conocimiento</h2>",
        unsafe_allow_html=True,
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Escribe tu pregunta sobre la Base del Conocimiento..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Buscando en vector store y grafo de conocimiento y generando respuesta..."):
                try:
                    contexts = retriever.retrieve(prompt, top_k=top_k, graph_radius=graph_radius)
                    llm = LocalLLMClient(
                        backend=backend,
                        base_url=base_url,
                        model_name=settings.llm_model_name,
                        timeout=timeout,
                        max_retries=settings.llm_max_retries,
                        base_delay=settings.llm_base_delay,
                        n_predict=settings.llm_n_predict,
                        temperature=settings.llm_temperature,
                        repeat_penalty=settings.llm_repeat_penalty,
                    )
                    answer = llm.generate_response(prompt, contexts)

                    st.markdown(answer)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                    })
                except Exception as e:
                    err_msg = f"Error al procesar la consulta: {e}"
                    st.error(err_msg)
                    st.session_state.messages.append({"role": "assistant", "content": err_msg})

# ===========================================================================
# TAB: EDITOR
# ===========================================================================
with tab_editor:
    render_markdown_editor()

# ===========================================================================
# TAB: DOCUMENTAR INCIDENCIA
# ===========================================================================
with tab_doc:
    st.markdown(
        "<h2 style='margin-top:0;'>📄 Documentar Incidencia</h2>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "Entrega el **caso**, las **pruebas** y la **resolución** de una incidencia. "
        "El agente, con ayuda del LLM local, organiza la información en el esquema de "
        "frontmatter del proyecto y la guarda como archivo Markdown en `data/incidencias/`."
    )

    # Configuración del LLM para esta pestaña (valores por defecto de settings)
    with st.expander("⚙️ Configuración del LLM", expanded=False):
        doc_backend = st.selectbox(
            "Backend LLM",
            ["llamacpp", "ollama"],
            index=0 if settings.llm_backend == "llamacpp" else 1,
            key="doc_backend",
        )
        doc_base_url = st.text_input(
            "URL Base del LLM",
            value=settings.llm_base_url,
            key="doc_base_url",
        )
        doc_timeout = st.slider(
            "Timeout (segundos)",
            30,
            settings.api_max_timeout,
            settings.llm_timeout,
            key="doc_timeout",
        )
        doc_temperature = st.slider(
            "Temperatura",
            0.0,
            1.0,
            0.2,
            0.1,
            key="doc_temperature",
        )
        doc_n_predict = st.slider(
            "Máx. tokens (n_predict)",
            64,
            4096,
            1024,
            64,
            key="doc_n_predict",
        )

    st.markdown('<hr class="divider">', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        caso = st.text_area(
            "📋 Caso del incidente",
            height=180,
            placeholder="Describe qué ocurrió, qué servicio/cliente se vio afectado, síntomas observados...",
            key="doc_caso",
        )
    with col2:
        pruebas = st.text_area(
            "🔬 Pruebas realizadas",
            height=180,
            placeholder="Capturas de tráfico, comandos ejecutados, logs, resultados de diagnósticos...",
            key="doc_pruebas",
        )

    resolucion = st.text_area(
        "✅ Resolución aplicada",
        height=180,
        placeholder="Qué se hizo para resolver el incidente, solución definitiva, workaround, configuraciones cambiadas...",
        key="doc_resolucion",
    )

    col_save, col_over = st.columns(2)
    with col_save:
        write_file = st.checkbox(
            "Guardar archivo en data/incidencias/",
            value=True,
            key="doc_write_file",
        )
    with col_over:
        overwrite = st.checkbox(
            "Sobreescribir si ya existe",
            value=False,
            key="doc_overwrite",
        )

    if st.button("🤖 Organizar con el LLM local", type="primary", key="doc_organize", use_container_width=True):
        if not (caso and pruebas and resolucion):
            st.error("Por favor, rellena caso, pruebas y resolución antes de organizar.")
        else:
            with st.spinner("Contactando al LLM local y organizando la incidencia..."):
                try:
                    agent = DocumentationAgent(
                        backend=doc_backend,
                        base_url=doc_base_url,
                        timeout=doc_timeout,
                        temperature=doc_temperature,
                        n_predict=doc_n_predict,
                    )
                    result = agent.run(
                        caso=caso,
                        pruebas=pruebas,
                        resolucion=resolucion,
                        write_file=write_file,
                        overwrite=overwrite,
                    )

                    st.success("✅ Incidencia organizada correctamente")

                    fm = result.frontmatter
                    st.markdown("### 📋 Resultado organizado")

                    meta_col1, meta_col2, meta_col3 = st.columns(3)
                    with meta_col1:
                        st.markdown(
                            f"""
                            <div class="metric-card">
                                <div class="label">ID</div>
                                <div style="font-weight:600; color:var(--primary-dark);">{fm.id}</div>
                                <div class="label" style="margin-top:0.5rem;">Título</div>
                                <div style="font-weight:600;">{fm.title}</div>
                                <div class="label" style="margin-top:0.5rem;">Sistema</div>
                                <div style="font-weight:600;">{fm.sistema}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    with meta_col2:
                        st.markdown(
                            f"""
                            <div class="metric-card">
                                <div class="label">Categoría</div>
                                <div style="font-weight:600;">{fm.categoria}</div>
                                <div class="label" style="margin-top:0.5rem;">Criticidad</div>
                                <div style="font-weight:600;">{fm.criticidad}</div>
                                <div class="label" style="margin-top:0.5rem;">Tipo</div>
                                <div style="font-weight:600;">{fm.tipo}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    with meta_col3:
                        st.markdown(
                            f"""
                            <div class="metric-card">
                                <div class="label">Clientes afectados</div>
                                <div style="font-weight:600;">{', '.join(fm.clientes_afectados) or '(ninguno)'}</div>
                                <div class="label" style="margin-top:0.5rem;">Tags</div>
                                <div style="font-weight:600;">{', '.join(fm.tags) or '(ninguno)'}</div>
                                <div class="label" style="margin-top:0.5rem;">F. detección</div>
                                <div style="font-weight:600;">{fm.fecha_deteccion}</div>
                                <div class="label" style="margin-top:0.5rem;">F. actualización</div>
                                <div style="font-weight:600;">{fm.fecha_actualizacion}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                    st.markdown("### 📄 Cuerpo Markdown")
                    st.code(result.body, language="markdown")

                    if result.file_path:
                        st.info(f"💾 Archivo guardado en: `{result.file_path}`")
                        st.markdown(
                            "Para que el grafo y el vector store lo recojan, ejecuta la indexación:"
                        )
                        st.code(
                            "PYTHONPATH=. python3 -m src.vectorstore.indexer",
                            language="bash",
                        )

                    with st.expander("🔍 Salida cruda del LLM (JSON)"):
                        st.code(result.raw_llm_output or "(no disponible)", language="json")

                except Exception as e:
                    st.error(f"Error al organizar la incidencia: {e}")
