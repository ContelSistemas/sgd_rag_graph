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
# CSS personalizado: tema profesional Light / Dark con buen contraste
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    /* =====================================================================
       Variables CSS — Modo Light (por defecto)
       Paleta: Slate + Indigo, fondos claros, texto oscuro con contraste
       ===================================================================== */
    :root {
        --color-bg: #ffffff;
        --color-surface: #f8fafc;
        --color-surface-hover: #f1f5f9;
        --color-text: #0f172a;
        --color-text-secondary: #475569;
        --color-muted: #64748b;
        --color-border: #e2e8f0;
        --color-border-focus: #2563eb;
        --color-primary: #2563eb;
        --primary-hover: #1d4ed8;
        --color-primary-text: #ffffff;
        --color-accent: #0891b2;
        --color-success: #059669;
        --color-success-bg: #d1fae5;
        --color-warning: #d97706;
        --color-warning-bg: #fef3c7;
        --color-error: #dc2626;
        --color-error-bg: #fee2e2;
        --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.05);
        --shadow: 0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1);
        --radius: 8px;
    }

    /* =====================================================================
       Variables CSS — Modo Dark
       Paleta: gris azulado muy oscuro + azul brillante para acentos
       ===================================================================== */
    @media (prefers-color-scheme: dark) {
        :root {
            --color-bg: #0f172a;
            --color-surface: #1e293b;
            --color-surface-hover: #334155;
            --color-text: #f8fafc;
            --color-text-secondary: #cbd5e1;
            --color-muted: #94a3b8;
            --color-border: #334155;
            --color-border-focus: #3b82f6;
            --color-primary: #3b82f6;
            --primary-hover: #2563eb;
            --color-primary-text: #ffffff;
            --color-accent: #22d3ee;
            --color-success: #34d399;
            --color-success-bg: #064e3b;
            --color-warning: #fbbf24;
            --color-warning-bg: #713f12;
            --color-error: #f87171;
            --color-error-bg: #7f1d1d;
            --shadow-sm: 0 1px 2px 0 rgb(0 0 0 / 0.3);
            --shadow: 0 4px 6px -1px rgb(0 0 0 / 0.2), 0 2px 4px -2px rgb(0 0 0 / 0.1);
            --radius: 8px;
        }
    }

    /* =====================================================================
       Aplicación general
       ===================================================================== */
    .stApp {
        background-color: var(--color-bg) !important;
        color: var(--color-text) !important;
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
        color: var(--color-text) !important;
        font-weight: 700 !important;
        letter-spacing: -0.25px;
    }

    h2, h3 {
        color: var(--color-primary) !important;
        font-weight: 600 !important;
    }

    /* =====================================================================
       Sidebar
       ===================================================================== */
    [data-testid="stSidebar"] {
        background-color: var(--color-surface) !important;
        border-right: 1px solid var(--color-border);
    }

    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] .stMarkdown h2,
    [data-testid="stSidebar"] .stMarkdown h3 {
        color: var(--color-text) !important;
    }

    /* =====================================================================
       Botones primarios (alto contraste, nunca se ocultan)
       ===================================================================== */
    .stButton > button[kind="primary"] {
        background-color: var(--color-primary) !important;
        border: none !important;
        color: var(--color-primary-text) !important;
        font-weight: 600 !important;
        border-radius: var(--radius) !important;
        padding: 0.6rem 1.25rem !important;
        transition: background-color 0.2s ease, transform 0.05s ease;
    }

    .stButton > button[kind="primary"]:hover {
        background-color: var(--primary-hover) !important;
        transform: translateY(-1px);
    }

    .stButton > button[kind="primary"]:active {
        transform: translateY(0);
    }

    /* Botones secundarios (borde, fondo transparente) */
    .stButton > button:not([kind="primary"]) {
        background-color: transparent !important;
        border: 1px solid var(--color-border) !important;
        color: var(--color-text) !important;
        font-weight: 500 !important;
        border-radius: var(--radius) !important;
        padding: 0.5rem 1rem !important;
        transition: all 0.2s ease;
    }

    .stButton > button:not([kind="primary"]):hover {
        background-color: var(--color-surface-hover) !important;
        border-color: var(--color-muted) !important;
    }

    /* =====================================================================
       Tarjetas de métrica
       ===================================================================== */
    .metric-card {
        background: var(--color-surface);
        border: 1px solid var(--color-border);
        border-radius: var(--radius);
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
        box-shadow: var(--shadow-sm);
    }

    .metric-card .label {
        font-size: 0.75rem;
        color: var(--color-muted);
        text-transform: uppercase;
        letter-spacing: 0.05em;
        font-weight: 600;
        margin-bottom: 0.25rem;
    }

    .metric-card .value {
        font-size: 1.5rem;
        font-weight: 700;
        color: var(--color-text);
    }

    /* =====================================================================
       Contenedores de chat
       ===================================================================== */
    .stChatMessage {
        background: var(--color-surface);
        border: 1px solid var(--color-border);
        border-radius: var(--radius);
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
        box-shadow: var(--shadow-sm);
    }

    /* =====================================================================
       Separadores
       ===================================================================== */
    .divider {
        height: 1px;
        background: var(--color-border);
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
        letter-spacing: 0.05em;
    }

    .badge-ok {
        background: var(--color-success-bg);
        color: var(--color-success);
        border: 1px solid var(--color-success);
    }

    .badge-warn {
        background: var(--color-warning-bg);
        color: var(--color-warning);
        border: 1px solid var(--color-warning);
    }

    .badge-error {
        background: var(--color-error-bg);
        color: var(--color-error);
        border: 1px solid var(--color-error);
    }

    /* =====================================================================
       Tabs
       ===================================================================== */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
        background: transparent;
    }

    .stTabs [data-baseweb="tab"] {
        background: var(--color-surface);
        border: 1px solid var(--color-border);
        border-radius: var(--radius) var(--radius) 0 0;
        color: var(--color-muted);
        font-weight: 500;
        padding: 0.75rem 1.25rem;
        transition: all 0.2s ease;
    }

    .stTabs [data-baseweb="tab"]:hover {
        background: var(--color-surface-hover);
        border-color: var(--color-muted);
        color: var(--color-text-secondary);
    }

    .stTabs [aria-selected="true"] {
        background: var(--color-primary) !important;
        color: var(--color-primary-text) !important;
        border-color: var(--color-primary) !important;
    }

    /* =====================================================================
       Inputs, selects y text areas
       ===================================================================== */
    .stSelectbox > div > div,
    .stTextInput > div > div,
    .stTextArea > div > div,
    .stNumberInput > div > div {
        border: 1px solid var(--color-border) !important;
        border-radius: var(--radius) !important;
        background: var(--color-surface) !important;
        color: var(--color-text) !important;
    }

    .stSelectbox > div > div:focus-within,
    .stTextInput > div > div:focus-within,
    .stTextArea > div > div:focus-within {
        border-color: var(--color-border-focus) !important;
        box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1) !important;
    }

    /* =====================================================================
       Alertas
       ===================================================================== */
    .stAlert {
        border-radius: var(--radius) !important;
        border: 1px solid var(--color-border) !important;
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
        color: var(--color-text);
        line-height: 1.2;
        margin: 0;
    }

    .app-header .subtitle {
        font-size: 1rem;
        color: var(--color-text-secondary);
        margin: 0;
    }

    /* =====================================================================
       Sidebar: métricas y estado
       ===================================================================== */
    .sidebar-metric {
        background: var(--color-surface);
        border: 1px solid var(--color-border);
        border-radius: var(--radius);
        padding: 0.75rem 1rem;
        margin-bottom: 0.5rem;
    }

    .sidebar-metric .label {
        font-size: 0.75rem;
        color: var(--color-muted);
        text-transform: uppercase;
        letter-spacing: 0.05em;
        font-weight: 600;
        margin-bottom: 0.15rem;
    }

    .sidebar-metric .value {
        font-size: 1.25rem;
        font-weight: 700;
        color: var(--color-text);
    }

    /* =====================================================================
       Reglas defensivas: forzar texto oscuro en contenedores internos
       de Streamlit (clases emotion generadas) para modo light
       ===================================================================== */
    /* Cualquier elemento con clases emotion dentro de contenedores de Streamlit */
    .stApp [class*="st-emotion-cache"] {
        color: var(--color-text) !important;
    }

    /* Contenedores específicos de controles internos */
    .stSlider *,
    .stSelectbox *,
    .stMultiSelect *,
    .stTextInput *,
    .stTextArea *,
    .stNumberInput *,
    .stCheckbox *,
    .stRadio *,
    .stButton *,
    .stDownloadButton *,
    [data-testid="stMetricValue"],
    [data-testid="stMetricLabel"],
    [data-testid="stMetricDelta"] {
        color: var(--color-text) !important;
    }

    /* Forzar fondos oscuros en modo light para contenedores que puedan tener fondo blanco y texto blanco */
    .stApp:not([data-theme="dark"]) [class*="st-emotion-cache"] {
        color: var(--color-text) !important;
    }

    /* Tabs internos - asegurar texto visible */
    .stTabs [data-baseweb="tab-list"] * {
        color: var(--color-text) !important;
    }

    /* Contenedores de alertas y mensajes internos */
    .stAlert *,
    .stSuccess *,
    .stWarning *,
    .stError *,
    .stInfo * {
        color: var(--color-text) !important;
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
                    <span style="font-size:0.85rem; color:var(--color-muted);">{backend}</span>
                </div>
                <div style="font-size:0.8rem; color:var(--color-muted); margin-top:0.25rem;">{base_url}</div>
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
                                <div style="font-weight:600; color:var(--color-primary);">{fm.id}</div>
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
