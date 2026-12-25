# TODO — Activar extracción de entidades con LLM (Opción C)

Este documento describe los pasos para activar la extracción de entidades y relaciones mediante LLM en el grafo de conocimiento, tal como se planteó en la revisión de arquitectura.

## Estado actual (Opción A — Base pipeline sin LLM)

El proyecto está configurado para funcionar **sin extracción LLM** (`extraction_enabled = False` en `src/config/settings.py`). El pipeline base funciona así:

```
Markdown Parser → Chunker → Vector Store (ChromaDB) + Knowledge Graph (nodos de documento + enlaces wiki_link)
```

Esto ya está operativo y probado con los 4 archivos de `data/clientes/`.

## ¿Qué se necesita para activar la Opción C (extracción LLM)?

Cuando dispongas de hardware más potente (GPU o servidor dedicado), sigue estos pasos:

### 1. Levantar un servidor LLM potente

Ejemplo con `llama-server` (llama.cpp) usando Qwen3-4B o Qwen3-8B:

```bash
# Qwen3-4B (recomendado para CPU/GPU intermedio)
llama-server -hf bartowski/Qwen3-4B-Instruct-2507-Q4_K_M -c 4096 --port 8080 --host 0.0.0.0 -t 8 --mmap

# Qwen3-8B (si tienes GPU con suficiente VRAM)
llama-server -hf bartowski/Qwen3-8B-Instruct-2507-Q4_K_M -c 4096 --port 8080 --host 0.0.0.0 -t 8 --mmap --gpu-layers 999
```

O con Ollama:

```bash
ollama serve
ollama pull qwen3:4b
# o qwen3:8b
```

### 2. Configurar el backend en `.env` o variables de entorno

Crea o edita `.env` en la raíz del proyecto:

```env
LLM_BACKEND=llamacpp
LLM_BASE_URL=http://localhost:8080
LLM_TIMEOUT=300
LLM_MODEL_NAME=qwen3-4b-instruct-2507
EXTRACTION_ENABLED=true
EXTRACTION_MODEL=qwen3-4b-instruct-2507
EXTRACTION_TEMPERATURE=0.1
EXTRACTION_MAX_TOKENS=512
ENTITY_SIMILARITY_THRESHOLD=0.9
```

O edita directamente `src/config/settings.py`:

```python
extraction_enabled: bool = True
extraction_model: Optional[str] = "qwen3-4b-instruct-2507"
```

### 3. Reindexar la base de conocimientos

La extracción LLM se ejecuta durante el indexado. Para enriquecer el grafo existente con entidades extraídas:

```bash
# Limpiar vector store y grafo (opcional, si quieres empezar limpio)
rm -rf data/vectorstore data/knowledge_graph.json

# Ejecutar indexado con extracción LLM activada
PYTHONPATH=. python3 -c "
from src.vectorstore.indexer import KnowledgeBaseIndexer
idx = KnowledgeBaseIndexer()
total = idx.run_indexing()
print(f'Chunks indexados: {total}')
"
```

**Nota:** En hardware potente con GPU, cada chunk debería procesarse en segundos. En CPU con modelos pequeños puede tardar varios minutos por chunk.

### 4. Verificar que el grafo se enriqueció

Después del indexado, revisa `data/knowledge_graph.json`. Deberías ver:
- Nodos con `"extracted": true` (entidades extraídas por LLM)
- Aristas con `"chunk_id"` vinculadas a chunks específicos
- Nuevos tipos de relación más allá de `wiki_link` (ej. `conecta_a`, `tiene_ip`, `tiene_vlan`, etc.)

### 5. (Opcional) Ajustar el modelo de embeddings si es necesario

Si en el futuro cambias el modelo de embeddings (`embedding_model` en settings), recuerda reindexar ChromaDB porque cambian las dimensiones:

```bash
rm -rf data/vectorstore
```

---

## Archivos involucrados

| Archivo | Función |
|---|---|
| `src/config/settings.py` | Configuración centralizada (`extraction_enabled`, `extraction_model`, etc.) |
| `src/graph/extractor.py` | Módulo de extracción LLM (esquemas Pydantic, prompt, llamada JSON-forzada) |
| `src/vectorstore/indexer.py` | Instancia `LLMExtractor` y llama a `populate_graph_from_extraction` por chunk |
| `src/graph/manager.py` | `KnowledgeGraphManager` — almacena nodos y aristas en NetworkX + JSON |

## Comandos útiles

```bash
# Tests unitarios (sin servicios externos)
PYTHONPATH=. pytest tests/ -v

# Indexado base (sin LLM, funciona ahora)
PYTHONPATH=. python3 -m src.vectorstore.indexer

# Crear un nuevo cliente (directorio, MDs y frontmatter automáticos)
PYTHONPATH=. python3 scripts/crear_cliente.py "Nombre del Cliente"

# Crear cliente con sistemas personalizados
PYTHONPATH=. python3 scripts/crear_cliente.py "Nombre del Cliente" iptv switches wifi

# Servidor FastAPI
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload --ws none

# Streamlit UI
streamlit run src/ui/app.py
```

---

## Crear Nuevos Clientes y Estructura de Directorios (`scripts/crear_cliente.py` y `scripts/crear_estructura.py`)

El proyecto incluye dos scripts para añadir clientes a la Base del Conocimiento sin romper lo existente:

### `scripts/crear_cliente.py` (original)

```bash
# Sistemas por defecto: iptv, xgspon, switches, voip, tv, wifi
PYTHONPATH=. python3 scripts/crear_cliente.py "Hotel Guayarmina"

# Sistemas personalizados
PYTHONPATH=. python3 scripts/crear_cliente.py "Hotel Guayarmina" iptv switches wifi

# Con fecha personalizada
PYTHONPATH=. python3 scripts/crear_cliente.py "Hotel Guayarmina" --fecha 2026-10-24
```

### `scripts/crear_estructura.py` (extendido)

Además de crear clientes, inicializa la estructura raíz de `data/`, valida sistemas, es idempotente (`--force`) y acepta `--data-dir`, `--fecha` y `--autor`.

```bash
# Inicializar estructura raíz de data/
PYTHONPATH=. python3 scripts/crear_estructura.py --init-data-dir

# Crear cliente con sistemas por defecto
PYTHONPATH=. python3 scripts/crear_estructura.py "Hotel Guayarmina"

# Sistemas personalizados
PYTHONPATH=. python3 scripts/crear_estructura.py "Hotel Guayarmina" iptv switches wifi

# Sobrescribir archivos existentes
PYTHONPATH=. python3 scripts/crear_estructura.py "Hotel Guayarmina" --force

# Listar sistemas disponibles
PYTHONPATH=. python3 scripts/crear_estructura.py --listar-sistemas
```

Después de crear, siempre indexar:

```bash
PYTHONPATH=. python3 -m src.vectorstore.indexer
```

Cada cliente se crea en `data/clientes/<slug>/` con un índice central y un archivo por subsistema, todos con frontmatter YAML y enlaces wiki bidireccionales.

---

## Retriever: Filtrado por Cliente (v0.9.6-gamma)

El retriever detecta automáticamente el cliente mencionado en la consulta y prioriza sus chunks:

```bash
# Consulta sobre cliente específico
PYTHONPATH=. python3 run_chat.py llamacpp http://localhost:8080
# > busca el caso NET-IPTV-0041 en villa cortes
# Respuesta basada en [Hotel Villa Cortes - Muro de Conocimiento]
```

Para que funcione, el nombre en la consulta debe coincidir con parte del slug del cliente (ej. "villa cortes" detecta `hotel_villa_cortes`). Los chunks placeholder (`<!-- Rellena aquí ... -->`) se filtran automáticamente para no ocupar espacio en el contexto.

---

## Documentar Incidencias (Agente de Documentación — v0.9.6-delta)

El agente de documentación permite crear casos de incidencia genéricos en `data/incidencias/` a partir de notas crudas (caso, pruebas y resolución), organizadas con el LLM local según el esquema de frontmatter del proyecto.

### Archivos implicados

| Archivo | Función |
|---|---|
| `src/documentation/agent.py` | `DocumentationAgent`, `IncidentFrontmatter`, `DocumentationResult` — organiza con LLM y guarda en `data/incidencias/<ID>.md` |
| `src/documentation/__init__.py` | Paquete con exports públicos |
| `scripts/documentar_incidencia.py` | CLI de ejemplo para documentar desde consola |
| `src/api/main.py` | Endpoint `POST /documentar-incidencia` |
| `src/ui/app.py` | Pestaña "📄 Documentar Incidencia" en Streamlit |

### Cómo usarlo

**CLI:**
```bash
PYTHONPATH=. python3 scripts/documentar_incidencia.py \
    --caso "..." \
    --pruebas "..." \
    --resolucion "..."
```

**API:**
```bash
curl -X POST http://localhost:8000/documentar-incidencia \
  -H "Content-Type: application/json" \
  -d '{"caso": "...", "pruebas": "...", "resolucion": "..."}'
```

**UI Streamlit:**
```bash
streamlit run src/ui/app.py
# → pestaña "📄 Documentar Incidencia"
```

**Después de guardar, indexar:**
```bash
PYTHONPATH=. python3 -m src.vectorstore.indexer
```

### Requisito

El agente requiere el **servidor LLM local levantado** (ollama o llama.cpp) en la URL configurada en `.env` (por defecto `http://localhost:8080`).

---

## TUI: corrección de envuelto y scroll horizontal (v0.9.6-epsilon)

### Problema
El widget `Log` de la TUI (`src/ui/tui.py`) mostraba scroll lateral en las respuestas largas porque:
1. Se le pasaba el parámetro `wrap=True`, que **no existe** en `Log` de Textual 8.2.8 → `TypeError` al lanzar `compose()`.
2. El envuelto manual usaba `shutil.get_terminal_size()` (ancho de la terminal externa), no el ancho del widget `Log` dentro de la app (más estrecho por la barra lateral).

### Solución aplicada
- Eliminado `wrap=True` del `Log` en `compose()` (línea 57).
- `_write_wrapped` ahora usa `log_widget.size.width` para calcular el ancho de envuelto real del widget dentro de la app.
- Eliminado el método obsoleto `_wrap_text` y la importación de `shutil`.
- Las preguntas y respuestas quedan separadas por línea en blanco; las fuentes se envuelven al ancho del panel central sin scroll horizontal.

### Archivos involucrados
| Archivo | Cambio |
|---|---|
| `src/ui/tui.py` | Quitado `wrap=True`, reescrito `_write_wrapped`, eliminado `_wrap_text` y `import shutil` |

### Comando de prueba
```bash
PYTHONPATH=. python3 src/ui/tui.py
```

### Requisito
La TUI requiere el servidor LLM local levantado en `http://localhost:8080`.

---

## Centralización completa de configuración en `.env` (v0.9.6-zeta — Completado)

### ¿Qué se hizo?
Toda la configuración del proyecto vive ahora en `.env` como única fuente de verdad. Se eliminaron valores hardcodeados en el código Python y el `.env` se resuelve siempre desde la raíz del proyecto.

### Nuevas variables en `.env`
| Variable | Default | Descripción |
|----------|---------|-------------|
| `CHUNK_MAX_SIZE` | 1000 | Máximo de caracteres por chunk al indexar documentos |
| `MAX_CONTEXT_CHARS` | 3000 | Máximo total de caracteres de contexto enviado al LLM en el prompt |
| `MAX_CHUNK_CHARS` | 800 | Máximo de caracteres por chunk dentro del prompt del LLM |
| `MAX_CONTEXTS_PER_SOURCE` | 5 | Máximo de chunks recuperados de un mismo documento fuente |
| `MAX_DISTINCT_SOURCES` | 4 | Máximo de documentos fuente distintos considerados |
| `MAX_DISTINCT_SOURCES_WITH_CLIENT` | 2 | Máximo de fuentes distintas cuando se detecta un cliente en la consulta |

### ¿Por qué?
- Si las respuestas del LLM son muy cortas o escuetas, aumentar `MAX_CONTEXT_CHARS` (ej. 6000) y `MAX_CHUNK_CHARS` (ej. 1200) para enviar más contexto al modelo.
- El `.env` se resuelve desde la raíz del proyecto (`src/config/settings.py` calcula la ruta relativa a su propia ubicación), no desde el directorio de trabajo actual. Esto soluciona el error en Windows donde, al lanzar desde otra carpeta, no se encontraba el `.env` y se usaban valores por defecto hardcodeados.

### Archivos involucrados
| Archivo | Cambio |
|---------|--------|
| `src/config/settings.py` | Nueva resolución de `.env` desde raíz del proyecto + las 6 variables nuevas |
| `src/vectorstore/store.py` | `embedding_model` leído de `settings` en lugar de hardcodear |
| `src/ingestion/chunker.py` | `chunk_max_size` leído de `settings.chunk_max_size` |
| `src/retrieval/hybrid.py` | Límites del retriever leídos de `settings` (no constantes de clase) |
| `src/generation/local_llm.py` | `max_context_chars` / `max_chunk_chars` leídos de `settings` |
| `run_chat.py` | Backend, base_url y modelo desde `.env` |
| `run_demo.py` | Todo desde `.env` |
| `.env` / `.env.example` | Todas las nuevas variables documentadas |

---

## UI Streamlit — Borrar conversación (v0.9.6-zeta — Completado)

### ¿Qué se hizo?
Se agregó un botón **"🗑️ Borrar conversación"** en la pestaña de chat de la UI Streamlit (`src/ui/app.py`) que:
- Limpia `st.session_state.messages` (borra todo el historial).
- Recarga la app con `st.rerun()` para mostrar el chat vacío.
- Permite iniciar una conversación nueva sin recargar la página completa ni reiniciar el servidor.

### Archivos involucrados
| Archivo | Cambio |
|---------|--------|
| `src/ui/app.py` | Botón "🗑️ Borrar conversación" en la pestaña de chat |

---

## Protección de Bloques de Código en el Chunker (v0.9.7-alpha — Completado)

### ¿Qué se hizo?
El `HierarchicalMarkdownChunker` (`src/ingestion/chunker.py`) ahora **no parte bloques de código cercados** (fenced code blocks con ` ``` ` o `~~~`) al fragmentar documentos Markdown por encabezados. Antes de esta mejora, si el corte de un chunk caía dentro de un bloque de código, el bloque se dividía en dos chunks diferentes, rompiendo ejemplos técnicos y comandos.

### Solución aplicada
- **`_code_block_char_ranges()`**: Detecta todos los bloques de código cercados y devuelve sus rangos de caracteres (inicio y fin, incluyendo la línea de cierre).
- **`_protect_code_blocks()`**: Ajusta `start_pos`/`end_pos` de cada corte de chunk. Si el inicio cae dentro de un bloque, lo lleva al principio del bloque; si el final cae dentro, lo extiende hasta el cierre del bloque.
- Se aplica tanto al chunk de introducción como a cada chunk de encabezado (`#`, `##`, `###`, etc.).

### Archivos involucrados
| Archivo | Cambio |
|---------|--------|
| `src/ingestion/chunker.py` | Métodos `_code_block_char_ranges` y `_protect_code_blocks`; protección aplicada en `chunk_document` |
| `tests/test_chunker.py` | 4 nuevos tests: `test_chunker_does_not_split_fenced_code_block`, `test_chunker_does_not_split_tilde_code_block`, `test_chunker_protects_code_block_at_chunk_boundary`, `test_chunker_protects_code_block_in_intro` |

### Comando de prueba
```bash
PYTHONPATH=. pytest tests/test_chunker.py -v
```

---

## Próximos pasos para finalizar las mejoras (v0.9.7-beta — Pendiente)

### Estado de las mejoras aplicadas
| Mejora | Estado | Archivos |
|--------|--------|----------|
| Protección de bloques de código en el chunker | ✅ Completado | `src/ingestion/chunker.py`, `tests/test_chunker.py` |
| Reconciliación de almacenes (documentos eliminados/huérfanos) | ✅ Completado | `src/vectorstore/indexer.py`, `src/graph/manager.py` |
| Corrección de detección de backend LLM desde settings | ✅ Completado | `src/graph/extractor.py`, `src/documentation/agent.py` |
| Reforzamiento del prompt para evitar copia literal | ✅ Completado | `src/generation/local_llm.py` |
| Archivo `.env.example` | ✅ Completado | `.env.example` |
| Documentación Docker/Windows `LLM_BASE_URL` | ✅ Completado | `README.md`, `AGENTS.md` |

### Qué falta por hacer
1. **Tests de integración para reconciliación de almacenes:** Agregar un test en `tests/` que verifique que al eliminar un archivo `.md` y reindexar, sus chunks se borran de ChromaDB y su nodo se elimina del grafo.
2. **Test para extractor con backend desde settings:** Verificar que `LLMExtractor._call_llm` usa `get_settings().llm_backend` y no inspecciona la URL.
3. **Completar variables en `.env.example`:** Añadir las variables que faltan y que se usan en `.env` local: `LLM_N_PREDICT`, `LLM_TEMPERATURE`, `LLM_CTX_SIZE`, `LLM_REPEAT_PENALTY`, `API_HOST`, `API_PORT`, `API_MAX_TIMEOUT`, `VECTOR_STORE_DIR`, `GRAPH_PERSIST_PATH`, `DATA_DIR`.
4. **Healthcheck en docker-compose:** Añadir `healthcheck` al servicio `grafrac-api` para saber cuándo está listo en entornos Windows.
5. **Post-procesamiento de respuestas (opcional):** Detectar copias literales del contexto en la respuesta del LLM y aplicar un filtro o reintento con temperatura más alta.
6. **Actualizar `AGENTS.md`:** Añadir sección sobre la corrección del backend LLM y los nuevos pasos de despliegue en Docker Compose para Windows.

### Comando de validación general
```bash
PYTHONPATH=. pytest tests/ -v
```
