# AGENTS.md - Graph RAG para Base del Conocimiento

## Project Overview
Graph RAG system for on-premise knowledge base (Base del Conocimiento). Combines vector search (ChromaDB + sentence-transformers) with knowledge graph (NetworkX) for hybrid retrieval, plus local LLM generation (Ollama / llama.cpp).

## Key Commands

**Tests** (always run with PYTHONPATH):
```bash
PYTHONPATH=. pytest tests/ -v
```

**Run E2E Demo** (requires local LLM server on port 8080):
```bash
python3 run_demo.py
```

**CLI Chat** (args: backend, base_url):
```bash
python3 run_chat.py llamacpp http://localhost:8080
```

**Streamlit UI**:
```bash
streamlit run src/ui/app.py
```

**FastAPI Server**:
```bash
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload --ws none
```

**Docker** (API only):
```bash
docker-compose up --build
```

**Docker with UI** (dev profile):
```bash
docker-compose --profile ui up --build
```

## Architecture & Entry Points

| Component | File | Purpose |
|-----------|------|---------|
| Markdown Parser | `src/ingestion/parser.py` | Extracts frontmatter, wiki links `[[link\|alias]]`, headers |
| Hierarchical Chunker | `src/ingestion/chunker.py` | Splits by header hierarchy preserving context |
| Knowledge Graph | `src/graph/manager.py` | NetworkX DiGraph, persists to `data/knowledge_graph.json` |
| Vector Store | `src/vectorstore/store.py` | ChromaDB + sentence-transformers (paraphrase-multilingual-mpnet-base-v2) |
| Indexer | `src/vectorstore/indexer.py` | Orchestrates parser → chunker → graph → vector store |
| Hybrid Retriever | `src/retrieval/hybrid.py` | Vector search + graph neighbor expansion |
| Local LLM Client | `src/generation/local_llm.py` | Multi-backend: Ollama (`/api/generate`) + llama.cpp (`/completion`) |
| LLM Extractor | `src/graph/extractor.py` | Optional entity/relation extraction with JSON-forced LLM output |
| Documentation Agent | `src/documentation/agent.py` | Organizes incident notes (case/evidence/resolution) via local LLM into frontmatter + Markdown in `data/incidencias/` |
| REST API | `src/api/main.py` | FastAPI: `/health`, `/index`, `/query`, `/documentar-incidencia` |
| Streamlit UI | `src/ui/app.py` | Web interface with config sidebar + "Documentar Incidencia" tab + **🗑️ Borrar conversación** |
| Crear Estructura/Clientes | `scripts/crear_estructura.py` | Creates directories and initial Markdown documents per client and system; validates systems, idempotent (`--force`), `--init-data-dir` |

## Data Layout
```
data/
├── clientes/               # Una carpeta por cliente (ej. parque_santiago/, hotel_guayarmina/)
│   ├── <cliente>/          # Un cliente = un directorio con sus .md
│   │   ├── <cliente>.md    # Índice central del cliente
│   │   └── <cliente>_<sistema>.md  # Subsistemas (iptv, xgspon, switches, voip, tv, wifi)
├── incidencias/            # Casos de incidencia genéricos (referenciados vía [[<CASE_ID>]])
│   └── <CASE_ID>.md        # Ej: NET-IPTV-0041.md con frontmatter completo
├── vectorstore/            # ChromaDB persistence
└── knowledge_graph.json    # NetworkX graph export
```

## Crear Nuevos Clientes y Estructura de Directorios (`scripts/crear_cliente.py` y `scripts/crear_estructura.py`)

Para añadir un cliente sin romper lo existente, puedes usar cualquiera de los dos scripts. Ambos crean el directorio bajo `data/clientes/<slug>/`, un índice central (`<slug>.md`) y un archivo por subsistema (`<slug>_<sistema>.md`) con frontmatter YAML y enlaces wiki bidireccionales.

### `scripts/crear_cliente.py` (original)

Crea clientes con los sistemas por defecto (`iptv, xgspon, switches, voip, tv, wifi`) o personalizados.

```bash
# Sistemas por defecto
PYTHONPATH=. python3 scripts/crear_cliente.py "Hotel Guayarmina"

# Sistemas personalizados
PYTHONPATH=. python3 scripts/crear_cliente.py "Hotel Guayarmina" iptv switches wifi

# Luego indexar
PYTHONPATH=. python3 -m src.vectorstore.indexer
```

### `scripts/crear_estructura.py` (extendido)

Además de crear clientes, permite inicializar la estructura raíz de `data/` (`clientes/`, `incidencias/`, `vectorstore/`), valida los sistemas contra un catálogo, es idempotente (`--force` para sobrescribir) y acepta `--data-dir`, `--fecha` y `--autor` personalizados.

```bash
# Inicializar solo la estructura raíz de data/
PYTHONPATH=. python3 scripts/crear_estructura.py --init-data-dir

# Crear cliente con sistemas por defecto
PYTHONPATH=. python3 scripts/crear_estructura.py "Hotel Guayarmina"

# Sistemas personalizados
PYTHONPATH=. python3 scripts/crear_estructura.py "Hotel Guayarmina" iptv switches wifi

# Sobrescribir archivos existentes
PYTHONPATH=. python3 scripts/crear_estructura.py "Hotel Guayarmina" --force

# Directorio de datos, fecha y autor personalizados
PYTHONPATH=. python3 scripts/crear_estructura.py "Hotel Guayarmina" --data-dir ./data --fecha 2026-10-24 --autor "Equipo TI"

# Listar sistemas disponibles
PYTHONPATH=. python3 scripts/crear_estructura.py --listar-sistemas

# Luego indexar
PYTHONPATH=. python3 -m src.vectorstore.indexer
```

Cada cliente obtiene `id` único en el frontmatter, enlaces wiki bidireccionales entre el índice central y sus subsistemas, y comentarios para rellenar el conocimiento.

## Documentar Incidencias (`src/documentation/agent.py`)

El agente de documentación permite crear casos de incidencia genéricos en `data/incidencias/` a partir de notas crudas (caso, pruebas y resolución), organizadas con el LLM local según el esquema de frontmatter del proyecto. Esto permite que múltiples clientes referencien el mismo caso vía `[[<CASE_ID>]]` sin duplicar contenido.

### Uso

```python
from src.documentation import DocumentationAgent

agent = DocumentationAgent()
result = agent.run(
    caso="Corte de IPTV cada 4 minutos...",
    pruebas="Captura IGMP... el STB ignora queries de 0.0.0.0",
    resolucion="Configurar SVI con IP 10.40.0.2/24 en VLAN 400",
    write_file=True,  # guarda en data/incidencias/<ID>.md
)
print(result.file_path)  # data/incidencias/NET-IPTV-0042.md
```

### CLI de ejemplo

```bash
PYTHONPATH=. python3 scripts/documentar_incidencia.py \
    --caso "..." \
    --pruebas "..." \
    --resolucion "..."
```

### Endpoint API

```bash
curl -X POST http://localhost:8000/documentar-incidencia \
  -H "Content-Type: application/json" \
  -d '{"caso": "...", "pruebas": "...", "resolucion": "..."}'
```

### UI Streamlit

```bash
streamlit run src/ui/app.py
# → pestaña "📄 Documentar Incidencia"
```

### Frontmatter generado (campos obligatorios)

`id`, `title`, `caso`, `tipo`, `categoria`, `sistema`, `criticidad`, `tags`, `clientes_afectados`, `fecha_deteccion`, `fecha_actualizacion`.

### Cuerpo Markdown generado

Secciones estándar: `## 1. Síntoma del Problema`, `## 2. Causa Raíz (Análisis Técnico)`, `## 3. Protocolo de Resolución`, `## 4. Comprobación de Verificación`.

### Después de documentar

Ejecutar el indexador para que el grafo y el vector store recojan el nuevo caso:

```bash
PYTHONPATH=. python3 -m src.vectorstore.indexer
```

Luego referenciar el caso desde cualquier cliente vía wiki link:

```markdown
## Incidencias destacadas
- [[NET-IPTV-0042]]
```

## Environment Variables (API)
| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_BACKEND` | `llamacpp` | `ollama` or `llamacpp` |
| `LLM_BASE_URL` | `http://localhost:8080` | LLM server URL |
| `LLM_TIMEOUT` | `300` | Request timeout in seconds |
| `EMBEDDING_MODEL` | `paraphrase-multilingual-mpnet-base-v2` | Embedding model for vector store |
| `DEFAULT_TOP_K` | `20` | Default number of retrieved chunks |
| `EXTRACTION_ENABLED` | `false` | Enable LLM-based entity/relation extraction during indexing |
| `EXTRACTION_MODEL` | `null` | LLM model for extraction (uses `LLM_MODEL_NAME` if null) |
| `EXTRACTION_TEMPERATURE` | `0.1` | Temperature for extraction LLM |
| `EXTRACTION_MAX_TOKENS` | `512` | Max tokens for extraction LLM |
| `ENTITY_SIMILARITY_THRESHOLD` | `0.9` | Threshold to merge duplicate entities |
| `CHUNK_MAX_SIZE` | `1000` | Max characters per chunk when indexing documents |
| `MAX_CONTEXT_CHARS` | `3000` | Max total characters of context sent to the LLM prompt |
| `MAX_CHUNK_CHARS` | `800` | Max characters per chunk inside the LLM prompt |
| `MAX_CONTEXTS_PER_SOURCE` | `5` | Max chunks retrieved from the same source document |
| `MAX_DISTINCT_SOURCES` | `4` | Max distinct source documents considered |
| `MAX_DISTINCT_SOURCES_WITH_CLIENT` | `2` | Max distinct sources when a client is detected in the query |

### ⚠️ Docker Compose en Windows: `LLM_BASE_URL`

Cuando despliegues con **Docker Compose en Windows**, el contenedor no puede alcanzar el servidor LLM usando `localhost`, porque `localhost` dentro del contenedor se refiere al propio contenedor, no a tu máquina Windows. Debes usar `host.docker.internal` para que el contenedor llegue al servidor LLM corriendo en Windows:

| Entorno | `LLM_BASE_URL` para Ollama | `LLM_BASE_URL` para llama.cpp |
|---------|---------------------------|------------------------------|
| **Windows — sin Docker** (ejecutar directamente) | `http://localhost:11434` | `http://localhost:8080` |
| **Windows — dentro de Docker Compose** | `http://host.docker.internal:11434` | `http://host.docker.internal:8080` |
| **Linux** (con o sin Docker) | `http://localhost:11434` | `http://localhost:8080` |

Además, asegúrate de que el servidor LLM en Windows esté escuchando en `0.0.0.0` (no solo en `localhost`) para que Docker Desktop pueda alcanzarlo a través de `host.docker.internal`.

## Ajuste del tamaño de contexto (respuestas cortas)

Si las respuestas del LLM son muy cortas o escuetas, aumenta el contexto que se le envía en el prompt desde `.env`:

1. Sube `MAX_CONTEXT_CHARS` (p. ej. `6000` o `9000`) para permitir más fragmentos en el prompt.
2. Sube `MAX_CHUNK_CHARS` (p. ej. `1200` o `1500`) para que cada fragmento aporte más texto.
3. Sube `DEFAULT_TOP_K` para recuperar más fragmentos (máx. 20 en la API).
4. Si usas un modelo con ventana de contexto grande, sube también `LLM_CTX_SIZE` (solo informativo; el recorte real lo hacen `MAX_CONTEXT_CHARS` / `MAX_CHUNK_CHARS`).

> **Ojo:** aumentar el contexto consume más RAM en el servidor LLM y puede saturar la ventana del modelo si excedes `LLM_CTX_SIZE`. Prueba de forma incremental.

## LLM Backends
- **llama.cpp**: `llama-server -hf bartowski/Llama-3.2-3B-Instruct-GGUF:Q4_K_M -c 4096 --port 8080 --alias llama-3.2-3b` (recomendado para v0.9.5+)
- **Ollama**: `ollama serve && ollama pull qwen2.5:3b`
- Configure in code: `LocalLLMClient(backend="llamacpp", base_url="http://localhost:8080", timeout=300)`
- Current alias in `.env`: `LLM_MODEL_NAME=llama-3.2-3b`

## Modelo LLM — una sola fuente de verdad (`.env`)

El modelo LLM se define en **un solo lugar**: la variable `LLM_MODEL_NAME` del archivo `.env` (raíz del proyecto). Todos los componentes (API, Streamlit, TUI, chat CLI, demo, extractor de entidades y agente de documentación) leen `settings.llm_model_name`, por lo que **no hace falta tocar ningún archivo Python** para cambiar de modelo.

### Cómo aplicar un cambio de modelo

1. Edita `LLM_MODEL_NAME` en `.env`.
2. **Reinicia el proceso/cliente** (la configuración se carga una vez con `lru_cache` y no se recarga mientras el proceso esté vivo).
3. Si usas **llama.cpp (`llama-server`)**, el modelo se fija al arrancar el servidor (`llama-server -m/--alias`). El cliente solo envía el prompt, así que cambiar `LLM_MODEL_NAME` en `.env` **no** cambia el modelo que sirve `llama-server`: debes reiniciar `llama-server` con el modelo deseado.
4. Si usas **Ollama**, el modelo se envía en cada petición, por lo que basta con cambiar `.env` y reiniciar el cliente.

### ¿Por qué antes fallaba en Windows?

Antes, `pydantic-settings` buscaba el `.env` relativo al directorio de trabajo actual. Si lanzabas el comando desde otra carpeta, no encontraba el `.env`, caía en el valor por defecto hardcodeado (`qwen2.5-3b-instruct`) y el cliente buscaba un modelo que no tenías local. Ahora `src/config/settings.py` resuelve el `.env` siempre desde la raíz del proyecto, independientemente de dónde se ejecute.

## UI Streamlit — Borrar conversación

Desde la versión actual, la pestaña "💬 Asistente Base del Conocimiento" en `src/ui/app.py` incluye un botón **"🗑️ Borrar conversación"** a la derecha del título del chat. Al pulsarlo:

- Limpia `st.session_state.messages` (borra todo el historial de preguntas y respuestas).
- Recarga la app con `st.rerun()` para mostrar el chat vacío.
- Permite iniciar una conversación nueva sin recargar la página completa ni reiniciar el servidor.

## Opción A vs Opción C (Extracción de Entidades)

El proyecto soporta dos modos de despliegue:

**Opción A — Base pipeline sin LLM (por defecto):**
- `extraction_enabled = false`
- El grafo contiene solo nodos de documento y enlaces wiki_link
- Funciona sin servidor LLM durante el indexado
- Ideal para desarrollo y hardware limitado

**Opción C — Extracción con LLM (para producción en hardware potente):**
- `extraction_enabled = true`
- El extractor (`src/graph/extractor.py`) enriquece el grafo con entidades y relaciones extraídas por LLM
- Requiere servidor LLM potente (Qwen3-4B/8B recomendado con GPU)
- Más detalles en `TODO.md`

## Development Notes
- Python 3.10+, dependencies in `requirements.txt`
- Tests use mocks for LLM/vector store - **no external services needed** for unit tests
- `PYTHONPATH=.` required for imports (no package install)
- Graph persists automatically on index; reloads on startup
- Production: fix `data/` permissions (`chown -R $USER:$USER data/`)

## Common Gotchas
- LLM timeout defaults to 300s - increase for slow models
- ChromaDB requires write access to `data/vectorstore/`
- Wiki links use `[[target]]` or `[[target|alias]]` syntax
- Frontmatter must be valid YAML at file start
- Docker uses `host.docker.internal` for LLM connectivity from container
- `docker-compose.override.yml` mounts source for hot-reload (dev only)

## Retriever: Filtrado por Cliente
Cuando una consulta menciona un cliente específico (ej. "villa cortes", "parque santiago"), el retriever detecta automáticamente el cliente y prioriza sus chunks, evitando que el LLM confunda información de diferentes clientes. Para que funcione, el nombre en la consulta debe coincidir con parte del slug del cliente (ej. "villa cortes" detecta `hotel_villa_cortes`).

## Sprint 1 Improvements (v0.9.0)
- **Graph expansion** now retrieves actual chunk content from neighbors (not just metadata)
- **LLM client** has exponential backoff retry (`max_retries=3`, `base_delay=1s`)
- **Centralized config** in `src/config/settings.py` (pydantic-settings) with validation
- **API validates** timeout (10-600s), top_k (1-20), graph_radius (0-5), backend enum

## Sprint 1.5 Improvements (v0.9.5)
- **Keyword search** added to `VectorStoreManager` (`keyword_search`) for exact text matching of technical terms (e.g. `XGE1/0/25`, IPs, VLANs) that semantic embeddings miss
- **HybridRetriever** integrates `keyword_search` before vector search, prioritizing keyword hits; auto-extracts technical keywords via regex
- **Embedding model** changed to `paraphrase-multilingual-mpnet-base-v2` (768 dims) — requires reindexing (`rm -rf data/vectorstore`)
- **default_top_k** increased to 20; **MAX_CONTEXTS_PER_SOURCE** increased to 10

## Sprint 1.6 Improvements (v0.9.6 — Completed)
- **LLM Extractor** (`src/graph/extractor.py`): Optional entity/relation extraction with JSON-forced output, entity normalization/deduplication, frontmatter-to-graph integration
- **Opción A / Opción C**: Base pipeline without LLM extraction (default) vs optional LLM enrichment for production
- **Centralized extraction config**: `extraction_enabled`, `extraction_model`, `extraction_temperature`, `extraction_max_tokens`, `entity_similarity_threshold` in `src/config/settings.py`
- **Indexer integration**: `KnowledgeBaseIndexer` instantiates `LLMExtractor` only when `extraction_enabled = true`

## Sprint 1.6-delta Improvements (v0.9.6-delta — Completed)
- **Documentation Agent** (`src/documentation/agent.py`): `DocumentationAgent` organizes incident notes (case/evidence/resolution) via local LLM into frontmatter + Markdown in `data/incidencias/`; includes `IncidentFrontmatter` and `DocumentationResult` data models
- **CLI** (`scripts/documentar_incidencia.py`): Document incidents from console with `--caso`, `--pruebas`, `--resolucion`
- **API** (`src/api/main.py`): New endpoint `POST /documentar-incidencia` with `DocumentationRequest`/`DocumentationResponse`
- **Streamlit UI** (`src/ui/app.py`): New tab "📄 Documentar Incidencia" with case/evidence/resolution text areas, LLM config, result preview, and raw LLM output expander

## Sprint 1.6-epsilon Improvements (v0.9.6-epsilon — Completed)
- **TUI wrapping fix** (`src/ui/tui.py`): Eliminado el parámetro `wrap=True` no soportado por `Log` en Textual 8.2.8 (causaba `TypeError` al lanzar `compose()`). `_write_wrapped` ahora usa `log_widget.size.width` (ancho real del widget `Log` dentro de la app, no el de la terminal externa) y escribe las líneas envueltas en un solo bloque para evitar líneas en blanco entre segmentos de un mismo párrafo. Preguntas y respuestas quedan separadas por línea en blanco; no hay scroll horizontal.

## Sprint 1.6-zeta Improvements (v0.9.6-zeta — Completed)
- **Centralización completa de configuración en `.env`** (`src/config/settings.py`, `src/vectorstore/store.py`, `src/ingestion/chunker.py`, `src/retrieval/hybrid.py`, `src/generation/local_llm.py`, `run_chat.py`, `run_demo.py`): `CHUNK_MAX_SIZE`, `MAX_CONTEXT_CHARS`, `MAX_CHUNK_CHARS`, `MAX_CONTEXTS_PER_SOURCE`, `MAX_DISTINCT_SOURCES`, `MAX_DISTINCT_SOURCES_WITH_CLIENT` se mueven de valores hardcodeados a variables de `.env`. El `.env` se resuelve siempre desde la raíz del proyecto (no desde el CWD), solucionando el error en Windows donde el `.env` no se encontraba y se usaban valores por defecto hardcodeados.
- **Streamlit UI — Borrar conversación** (`src/ui/app.py`): Botón "🗑️ Borrar conversación" en la pestaña de chat que limpia `st.session_state.messages` y recarga la app con `st.rerun()`.