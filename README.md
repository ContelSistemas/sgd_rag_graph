# Graph RAG para Base del Conocimiento

Sistema avanzado de Recuperación Aumentada por Generación (RAG) basado en Grafos de Conocimiento y Búsqueda Vectorial, diseñado específicamente para operar en entornos locales (*on-premise*) y asegurar la privacidad y soberanía de la documentación de la Base del Conocimiento.

---

## 📌 Características Principales

- **Privacidad y Soberanía Total:** Procesamiento, indexación y ejecución de modelos totalmente locales, sin dependencias de APIs en la nube.
- **Mantenimiento del Contexto Estructural:** Explotación de la topología documental subyacente en archivos Markdown (enlaces tipo wiki `[[enlace]]`, metadatos frontmatter y jerarquía de encabezados).
- **Bloques de Código Intactos:** El chunker jerárquico (`src/ingestion/chunker.py`) detecta bloques de código cercados (` ``` ` y `~~~`) y **no los parte** entre chunks. Si el corte de un chunk cae dentro de un bloque de código, el límite se extiende hasta el cierre del bloque, preservando ejemplos técnicos y comandos completos.
- **Recuperación Híbrida (Graph + Vector):**
  - **Búsqueda Vectorial Semántica:** Recuperación de fragmentos mediante similitud de coseno (dense retrieval) con embeddings ligeros locales.
  - **Búsqueda por Palabra Clave:** Búsqueda de texto exacto (`keyword_search`) sobre contenido de chunks para recuperar términos técnicos específicos (ej. puertos `XGE1/0/25`, IPs, VLANs) que embeddings semánticos pueden no encontrar.
  - **Búsqueda Relacional en Grafo:** Exploración de nodos vecinos en el grafo de conocimiento para rescatar contexto complementario y dependencias cruzadas.
- **Generación Local (LLM):** Integración con motores LLM locales para la síntesis de respuestas con referencias precisas a los ficheros originales de la Base del Conocimiento.

---

## 🏗️ Arquitectura del Sistema

```mermaid
graph TD
    A[Documentos Markdown Base del Conocimiento] --> B[Ingesta y Procesamiento]
    B --> C[Parser de Markdown & Extracción Frontmatter]
    B --> D[Chunking Estructural por Encabezados]
    B --> E[Gestor de Grafo NetworkX / Wiki Links]
    
    C & D --> F[Indexación y Almacenamiento]
    E --> F
    F --> G[Embeddings Locales / Base Vectorial]
    
    H[Consulta del Usuario] --> I[Motor de Recuperación Híbrido]
    I --> J[Búsqueda Semántica Vectorial]
    I --> K[Expansión de Contexto en Grafo]
    J & K --> L[Fusión y Re-ranking]
    
    L --> M[Capa de Generación - LLM Local]
    M --> N[Respuesta con Referencias a la Base del Conocimiento]
```

---

## 📂 Estructura del Proyecto

```text
grafrac/
├── config/              # Configuración centralizada (pydantic-settings)
├── data/                # Documentos de la Base del Conocimiento y persistencia local
│   ├── clientes/        # Una carpeta por cliente
│   └── incidencias/     # Casos de incidencia genéricos (referenciados vía [[<ID>]])
├── docs/                # Documentación y esquemas (mindmap, SVG)
├── src/                 # Código fuente (ingestion, graph, vectorstore, retrieval, generation, documentation, api, ui, config)
├── tests/               # Pruebas unitarias e integración
├── requirements.txt     # Dependencias de Python
├── README.md            # Documentación principal
└── release.md           # Notas de versión
```

---

## ⚙️ Despliegue y Pruebas (Dev & Producción)

### 1. Entorno de Desarrollo (Dev)

Para configurar y probar el proyecto en un entorno local de desarrollo:

1. **Clonar el repositorio y acceder al directorio:**
   ```bash
   cd grafrac
   ```
2. **Crear y activar un entorno virtual de Python:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
3. **Instalar las dependencias:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Configurar el entorno:**
   - Coloca los archivos Markdown de tu Base del Conocimiento en el directorio `data/` o configura la ruta en `config/`.
5. **Ejecutar pruebas unitarias:**
   ```bash
   PYTHONPATH=. pytest tests/ -v
   ```

### 5.5. Configuración por Variables de Entorno (`.env`)

El sistema lee su configuración desde un archivo `.env` en la raíz del proyecto (ignorado en git vía `.gitignore`). **El archivo `.env.example` está versionado en el repositorio y sirve de plantilla; el archivo `.env` real no se commitea.**

Copia `.env.example` a `.env` y ajusta los valores según tu entorno:

```bash
cp .env.example .env
# Edita .env con tu editor preferido
```

El archivo `.env.example` incluye opciones comentadas para las combinaciones más comunes de SO y backend LLM:

| SO | Backend LLM | Puerto | Variable `LLM_BASE_URL` |
|----|-------------|--------|-------------------------|
| Windows | Ollama | `11434` | `http://localhost:11434` (fuera de Docker)<br>`http://host.docker.internal:11434` (dentro de Docker) |
| Windows | llama.cpp | `8080` | `http://localhost:8080` (fuera de Docker)<br>`http://host.docker.internal:8080` (dentro de Docker) |
| Linux | Ollama | `11434` | `http://localhost:11434` |
| Linux | llama.cpp | `8080` | `http://localhost:8080` |

> **Nota:** Ollama escucha por defecto en el puerto `11434`; `llama-server` (llama.cpp) escucha por defecto en el puerto `8080`. Asegúrate de que `LLM_BACKEND` (`ollama` o `llamacpp`) y `LLM_BASE_URL` coincidan con el servidor que tengas levantado.

Todas las variables están centralizadas en `src/config/settings.py` (pydantic-settings) y se cargan automáticamente al iniciar cualquier componente (`LocalLLMClient`, `VectorStoreManager`, `KnowledgeGraphManager`, `KnowledgeBaseIndexer`, etc.).

---

### 5.6. Despliegue con Docker Compose (Windows y Linux)

El proyecto incluye `Dockerfile`, `docker-compose.yml` y `docker-compose.override.yml` para desplegar la API REST y la UI Streamlit en contenedores.

**⚠️ Importante:** El contenedor de grafrac **no incluye el servidor LLM**. Debes levantar Ollama o `llama-server` en tu host (Windows o Linux) y apuntar el contenedor a él mediante `host.docker.internal`.

#### Paso 1: Levantar el servidor LLM en el host

**Windows + Ollama** (puerto 11434):
```powershell
ollama serve
ollama pull qwen2.5:3b
```

**Windows + llama.cpp** (puerto 8080):
```powershell
llama-server -hf bartowski/Llama-3.2-3B-Instruct-GGUF:Q4_K_M -c 4096 --port 8080 --host 0.0.0.0
```

**Linux + Ollama** (puerto 11434):
```bash
ollama serve
ollama pull qwen2.5:3b
```

**Linux + llama.cpp** (puerto 8080):
```bash
llama-server -hf bartowski/Llama-3.2-3B-Instruct-GGUF:Q4_K_M -c 4096 --port 8080 --host 0.0.0.0
```

#### Paso 2: Ajustar `.env`

Copia `.env.example` a `.env` y edita las variables según tu entorno:

```bash
cp .env.example .env
# Edita .env con tu editor preferido
```

**⚠️ Importante para Windows + Docker Compose:** dentro del contenedor, `localhost` se refiere al propio contenedor, no a tu máquina Windows. Por tanto, si el servidor LLM corre en Windows (fuera de Docker), debes usar `host.docker.internal`:

| Tu entorno | `LLM_BACKEND` | `LLM_BASE_URL` |
|------------|---------------|----------------|
| Windows + Ollama + Docker | `ollama` | `http://host.docker.internal:11434` |
| Windows + llama.cpp + Docker | `llamacpp` | `http://host.docker.internal:8080` |
| Windows + Ollama + sin Docker | `ollama` | `http://localhost:11434` |
| Windows + llama.cpp + sin Docker | `llamacpp` | `http://localhost:8080` |
| Linux (con o sin Docker) | `ollama` / `llamacpp` | `http://localhost:11434` / `http://localhost:8080` |

Además, asegúrate de que el servidor LLM en Windows esté escuchando en `0.0.0.0` (no solo en `localhost`) para que Docker Desktop pueda alcanzarlo a través de `host.docker.internal`.

#### Paso 3: Levantar los contenedores

**Solo API (puerto 8000):**
```bash
docker-compose up --build
```

**API + UI Streamlit (puerto 8501):**
```bash
docker-compose --profile ui up --build
```

#### Paso 4: Verificar y usar

```bash
# Health check
curl http://localhost:8000/health

# Indexar documentos
curl -X POST http://localhost:8000/index

# Consulta de ejemplo
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "¿Qué pasó con el puerto XGE1/0/25?", "top_k": 10}'
```

La API queda disponible en `http://localhost:8000` y la UI Streamlit en `http://localhost:8501`.

---

Todas las variables están centralizadas...

### 6. Ejecución de la TUI Textual (Interfaz de Terminal)

Como alternativa a la interfaz web Streamlit, el proyecto incluye una TUI basada en [Textual](https://textual.textualize.io/) que reusa los mismos componentes de negocio (grafo, vector store, retriever, LLM):

```bash
python3 src/ui/tui.py
```

La TUI incluye chat interactivo, barra lateral de configuración (backend, URL, timeout, top-k, radio de grafo), botón de indexación Base del Conocimiento y estadísticas del grafo. No requiere servidor web y se ejecuta directamente en la terminal.

### 7. Ejecución del Chat CLI Interactivo (Fase 7)

Para realizar consultas conversacionales interactivas directamente desde la terminal utilizando el motor de recuperación híbrida y el LLM local:

```bash
# Con llama.cpp (puerto 8080)
python3 run_chat.py llamacpp http://localhost:8080

# Con Ollama (puerto 11434)
python3 run_chat.py ollama http://localhost:11434
```

### 8. Ejecución de la Interfaz Web Visual (Streamlit - Fase 8A)

Para iniciar la interfaz gráfica de usuario web para consultas interactivas, configuración y reindexación:

```bash
streamlit run src/ui/app.py
```

En la pestaña **"💬 Asistente Base del Conocimiento"** encontrarás:

- **Botón "🗑️ Borrar conversación"**: limpia todo el historial de preguntas y respuestas y permite iniciar una conversación nueva sin recargar la página completa ni reiniciar el servidor.
- **Chat conversacional** con despliegue de fuentes y referencias a ficheros originales de la Base del Conocimiento.
- **Configuración lateral** para administradores: backend LLM, URL, timeout, top-k y radio de grafo.
- **Botón de indexación** para reindexar los documentos Markdown en tiempo real.

Para levantar el servidor API REST en local y exponer los endpoints de consulta híbrida y indexación:

```bash
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload --ws none
```

Endpoints disponibles:
- `GET /health`: Estado de salud del servicio.
- `POST /index`: Ejecuta la indexación de los documentos de la Base del Conocimiento.
- `POST /query`: Realiza una consulta híbrida (vectorial + grafo) y síntesis con LLM local.
- `POST /documentar-incidencia`: Recibe caso, pruebas y resolución de una incidencia, las organiza con el LLM local y (opcionalmente) guarda el archivo Markdown en `data/incidencias/<ID>.md`.


Para ejecutar la demostración completa del sistema (Fase 5) indexando la documentación de la Base del Conocimiento, realizando recuperación híbrida y consultando al LLM local:

```bash
python3 run_demo.py
```

> Asegúrate de que tu `.env` tenga configurado `LLM_BACKEND` y `LLM_BASE_URL` apuntando al servidor LLM que tengas levantado (llama.cpp en `:8080` u Ollama en `:11434`).

Para realizar consultas personalizadas o pruebas puntuales con el cliente LLM local especificando un tiempo de espera (`timeout`):

```bash
python3 -c "
from src.generation.local_llm import LocalLLMClient

llm = LocalLLMClient(backend='llamacpp', base_url='http://localhost:8080', timeout=300)
# o con Ollama:
# llm = LocalLLMClient(backend='ollama', base_url='http://localhost:11434', timeout=300)
context = [{
    'content': 'La OLT1 se bloqueó a las 03:45 AM del 12 de octubre de 2026 debido a un fallo de alimentación en el rack principal.',
    'metadata': {'title': 'Registro de Incidencias OLT', 'source_path': 'data/incidencias_red.md'}
}]
response = llm.generate_response('¿Cuándo se bloqueó la OLT1?', context)
print('Respuesta:\n', response)
"
```


### 2. Entorno de Producción (Host Definitivo On-Premise)

Para el despliegue definitivo en el servidor local de producción asegurando la soberanía de datos:

1. **Requisitos del Servidor:**
   - Sistema operativo Linux (Ubuntu/Debian recomendado) u otro entorno compatible.
   - Python 3.10 o superior instalado.
    - [Ollama](https://ollama.com/) o **[llama.cpp](https://github.com/ggerganov/llama.cpp)** (servidor nativo `llama-server`) para la inferencia de LLM local on-premise.
      - **Con Ollama:**
        ```bash
        curl -fsSL https://ollama.com/install.sh | sh
        ollama serve &
        ollama pull llama3
        ```
      - **Con llama.cpp (Servidor Nativo):**
        ```bash
        # Para entornos con recursos limitados (recomendado para pruebas locales):
        llama-server -hf ggml-org/gemma-3-1b-it-GGUF -c 2048 --port 8080
        
        # Para producción con mayor hardware:
        llama-server -hf bartowski/Qwen2.5-3B-Instruct-GGUF:Q4_K_S -c 4096 --port 8080
        ```
         *Nota:* El cliente `LocalLLMClient` en `src/generation/local_llm.py` soporta ambos backends configurando `backend="ollama"` o `backend="llamacpp"`. Permite configurar el tiempo de espera mediante el parámetro `timeout` (por defecto 300 segundos):
         ```python
         client = LocalLLMClient(backend="llamacpp", base_url="http://localhost:8080", timeout=300)
         ```
2. **Clonación y Configuración en Producción:**
   ```bash
   git clone <url-repositorio> grafrac
   cd grafrac
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. **Persistencia y Permisos (⚠️ IMPORTANTE para Producción):**
   - Asegurar permisos de lectura y escritura en la carpeta `data/` (para evitar errores de base de datos de lectura en ChromaDB y el grafo JSON):
     ```bash
     sudo chown -R $USER:$USER data/
     ```
4. **Ejecución como Servicio (Systemd):**
   Crear un archivo de servicio en `/etc/systemd/system/grafrac.service`:
   ```ini
   [Unit]
   Description=Graph RAG para Base del Conocimiento
   After=network.target ollama.service

   [Service]
   User=tu_usuario
   WorkingDirectory=/ruta/a/grafrac
   ExecStart=/ruta/a/grafrac/venv/bin/python main.py
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```
   Habilitar y arrancar el servicio:
   ```bash
   sudo systemctl enable --now grafrac.service
   ```

---

## 🖥️ Optimización para Hardware Limitado (CPU solo, sin GPU)

El sistema está preparado para ejecutarse exclusivamente en CPU con modelos ultraligeros. Para entornos con recursos limitados:

### Modelo LLM recomendado (1B)
Lanza `llama-server` con Gemma 3 1B cuantificado:

```bash
# Modelo ligero, ideal para CPU sin GPU
llama-server -hf ggml-org/gemma-3-1b-it-Q4_K_M-GGUF -c 2048 --port 8080
```

Luego consulta:
```bash
python3 run_chat.py llamacpp http://localhost:8080
```

### Parámetros por defecto optimizados (`src/config/settings.py`)
| Parámetro | Valor | Efecto |
|-----------|-------|--------|
| `llm_model_name` | `llama-3.2-3b` * | Modelo 3B para respuestas precisas en CPU (alias en `llama-server`) |
| `llm_n_predict` | 512 | Máximo de tokens generados por respuesta |
| `llm_temperature` | 0.3 | Menor variación, respuestas más deterministas |
| `llm_ctx_size` | 4096 | Ventana de contexto ampliada |
| `default_top_k` | 20 | Más fragmentos recuperados antes del filtrado |
| `chunk_max_size` | 1000 | Máximo de caracteres por chunk al indexar |
| `max_context_chars` | 3000 | Máximo total de caracteres de contexto al LLM |
| `max_chunk_chars` | 800 | Máximo de caracteres por chunk dentro del prompt |
| `max_contexts_per_source` | 5 | Tope de contextos por fuente de documento |
| `max_distinct_sources` | 4 | Tope de documentos fuente distintos |
| `max_distinct_sources_with_client` | 2 | Tope de fuentes cuando se detecta cliente en consulta |
| `EMBEDDING_MODEL` | `paraphrase-multilingual-mpnet-base-v2` | Embeddings 768 dims, mejor para español y términos técnicos |
| `extraction_enabled` | `false` | Extracción de entidades/relaciones por LLM durante el indexado (Opción C) |
| `extraction_model` | `null` | Modelo LLM para extracción (usa `llm_model_name` si es null) |
| `entity_similarity_threshold` | `0.9` | Umbral de similitud para fusionar entidades duplicadas |

> * El valor por defecto en `src/config/settings.py` es `qwen2.5-3b-instruct`; el archivo `.env` usa `llama-3.2-3b`. Ajusta `LLM_MODEL_NAME` en tu `.env` según el modelo que tengas desplegado.

### Deduplicación de contextos
Cada consulta elimina automáticamente fragmentos repetidos (por `chunk_id` y por hash de contenido) tanto de la búsqueda vectorial como de la expansión de grafo, evitando respuestas "corta-pega" y fuentes duplicadas.

---

## 🧩 Extractor de Entidades y Relaciones (Opcional)

El proyecto incluye un módulo de extracción opcional (`src/graph/extractor.py`) que permite enriquecer el grafo de conocimiento con entidades y relaciones extraídas mediante LLM durante el indexado.

### Opción A — Base pipeline sin LLM (recomendado para desarrollo)

Esta es la configuración por defecto (`extraction_enabled = false`). El pipeline funciona así:

```
Markdown Parser → Chunker → Vector Store (ChromaDB) + Knowledge Graph (nodos de documento + enlaces wiki_link)
```

Ventajas:
- ✅ Rápido (no requiere servidor LLM durante el indexado)
- ✅ Funciona en hardware limitado (CPU solo)
- ✅ Los tests unitarios pasan sin servicios externos

Desventajas:
- ❌ El grafo solo contiene nodos de documento y enlaces wiki, no entidades técnicas extraídas (IPs, VLANs, equipos, etc.)

### Opción C — Extracción con LLM (recomendado para producción en hardware potente)

Cuando dispongas de hardware con GPU o servidor potente, activa `extraction_enabled = true` en `.env`:

```env
EXTRACTION_ENABLED=true
EXTRACTION_MODEL=qwen3-4b-instruct-2507
EXTRACTION_TEMPERATURE=0.1
EXTRACTION_MAX_TOKENS=512
ENTITY_SIMILARITY_THRESHOLD=0.9
```

El extractor:
- Usa salida JSON forzada (`format: "json"`) para reducir fallos de formato
- Extrae entidades (equipos, IPs, VLANs, clientes, servicios) y relaciones dirigidas
- Normaliza nombres para evitar duplicados ("Juan Pérez" ≡ "J. Pérez")
- Vincula cada entidad y relación al `chunk_id` de origen para trazabilidad
- Opcionalmente crea nodos desde el frontmatter (cliente, sistema, categoría, criticidad)

**Pasos para activar Opción C:**

```bash
# 1. Levantar servidor LLM potente
llama-server -hf bartowski/Qwen3-4B-Instruct-2507-Q4_K_M -c 4096 --port 8080

# 2. Activar extracción en .env
EXTRACTION_ENABLED=true

# 3. Reindexar
rm -rf data/vectorstore data/knowledge_graph.json
PYTHONPATH=. python3 -c "
from src.vectorstore.indexer import KnowledgeBaseIndexer
idx = KnowledgeBaseIndexer()
print(idx.run_indexing())
"
```

Más detalles en `TODO.md`.

## 📄 Ingesta de Documentos Word y PDF
Cada consulta elimina automáticamente fragmentos repetidos (por `chunk_id` y por hash de contenido) tanto de la búsqueda vectorial como de la expansión de grafo, evitando respuestas "corta-pega" y fuentes duplicadas.

---

## 📄 Ingesta de Documentos Word y PDF

El sistema puede alimentar el grafo de conocimiento y la base vectorial a partir de documentos Word (.docx) y PDF, convirtiéndolos a Markdown con frontmatter YAML antes de indexarlos.

### Conversor Word → Markdown (`src/ingestion/docx_to_md.py`)
Extrae texto de archivos .docx usando `python-docx` y lo convierte a Markdown con:
- Encabezados (`#`, `##`, `###`) preservando la jerarquía del documento original.
- Negritas y formato básico.
- Frontmatter YAML automático con `id`, `title`, `categoria: importado`, `autor: Sistema Base del Conocimiento`, `creado`, `tags` y `Link to`.
- Enlaces wiki `[[enlace]]` preservados para crear aristas en el grafo.

### Flujo de Uso
```bash
# 1. Convertir un documento Word a Markdown
python3 src/ingestion/docx_to_md.py "data/contrato msp.docx" "data/contrato msp.md"

# 2. Reindexar (el indexer limpia duplicados previos antes de insertar)
POST /index   # vía API, Streamlit o python3 run_demo.py

# 3. Consultar sobre el documento importado
python3 run_chat.py llamacpp http://localhost:8080
# o con Ollama:
# python3 run_chat.py ollama http://localhost:11434
```

Los documentos convertidos entran en el pipeline estándar (Parser → Chunker → Grafo → VectorStore) y se recuperan en consultas híbridas igual que cualquier Markdown nativo.

### PDF (pendiente)
Documentado en el backlog para integrar con `pypdf`/`pdfplumber` y OCR (`pytesseract`/`easyocr`) para PDF escaneados.

---

## 🆕 Crear Nuevos Clientes y Estructura de Directorios (`scripts/crear_cliente.py` y `scripts/crear_estructura.py`)

Para añadir un nuevo cliente a la Base del Conocimiento sin romper lo existente, puedes usar cualquiera de los dos scripts. Ambos crean el directorio bajo `data/clientes/<slug>/`, un índice central (`<slug>.md`) y un archivo por subsistema (`<slug>_<sistema>.md`) con frontmatter YAML y enlaces wiki bidireccionales.

### `scripts/crear_cliente.py` (original)

Crea clientes con los sistemas por defecto (`iptv, xgspon, switches, voip, tv, wifi`) o personalizados.

```bash
# Con los sistemas por defecto
PYTHONPATH=. python3 scripts/crear_cliente.py "Nombre del Cliente"

# Con sistemas personalizados
PYTHONPATH=. python3 scripts/crear_cliente.py "Nombre del Cliente" iptv switches wifi

# Con fecha personalizada
PYTHONPATH=. python3 scripts/crear_cliente.py "Nombre del Cliente" --fecha 2026-10-24
```

### `scripts/crear_estructura.py` (extendido)

Además de crear clientes, inicializa la estructura raíz de `data/` (`clientes/`, `incidencias/`, `vectorstore/`), valida los sistemas contra un catálogo, es idempotente (`--force` para sobrescribir) y acepta `--data-dir`, `--fecha` y `--autor` personalizados.

```bash
# Inicializar solo la estructura raíz de data/
PYTHONPATH=. python3 scripts/crear_estructura.py --init-data-dir

# Crear cliente con sistemas por defecto
PYTHONPATH=. python3 scripts/crear_estructura.py "Nombre del Cliente"

# Con sistemas personalizados
PYTHONPATH=. python3 scripts/crear_estructura.py "Nombre del Cliente" iptv switches wifi

# Sobrescribir archivos existentes
PYTHONPATH=. python3 scripts/crear_estructura.py "Nombre del Cliente" --force

# Directorio de datos, fecha y autor personalizados
PYTHONPATH=. python3 scripts/crear_estructura.py "Nombre del Cliente" --data-dir ./data --fecha 2026-10-24 --autor "Equipo TI"

# Listar sistemas disponibles
PYTHONPATH=. python3 scripts/crear_estructura.py --listar-sistemas
```

### Qué crea

Para un cliente `"Hotel Guayarmina"` con sistemas `iptv xgspon switches voip tv wifi`:

```
data/clientes/hotel_guayarmina/
├── hotel_guayarmina.md          # Índice central (enlaza a todos los subsistemas)
├── hotel_guayarmina_iptv.md     # Subsistema IPTV
├── hotel_guayarmina_xgspon.md   # Subsistema XGS-PON
├── hotel_guayarmina_switches.md # Subsistema Switches
├── hotel_guayarmina_voip.md     # Subsistema VoIP
├── hotel_guayarmina_tv.md       # Subsistema TV
└── hotel_guayarmina_wifi.md     # Subsistema WiFi
```

Cada archivo incluye:
- **Frontmatter YAML** con `id` único, `cliente`, `sistema`, `categoria`, `criticidad`, `autor`, `tags`, `link_to` y `fecha_actualizacion`.
- **Enlaces wiki bidireccionales**: el índice central enlaza a todos los subsistemas (`[[hotel_guayarmina_iptv]]`, etc.) y cada subsistema enlaza de vuelta al central (`[[hotel_guayarmina]]`).
- Comentarios `<!-- Rellena aquí ... -->` donde completas el conocimiento real.

### Después de crear clientes

Siempre ejecuta el indexador para generar los chunks en ChromaDB y el grafo:

```bash
PYTHONPATH=. python3 -m src.vectorstore.indexer
```

El indexador es idempotente por archivo: solo reemplaza los chunks del documento editado, sin tocar los clientes existentes.

---

## 📄 Plantillas de Documentos (`plantillas/`)

El directorio `plantillas/` contiene ejemplos de archivos Markdown estructurados para que el parser, el chunker y el grafo de conocimiento los procesen correctamente. Las plantillas han sido revisadas para cumplir con las reglas del proyecto:

### Reglas de estructura para documentos del grafo

| Regla | Descripción |
|-------|-------------|
| **Un solo H1 por documento** | El título del documento es el único encabezado `#`. Todo el resto usa `##`, `###`, etc. |
| **Campo `link_to` consistente** | Valor puro (slug), sin corchetes `[[...]]` dentro del frontmatter YAML. |
| **Enlaces wiki puros** | En el cuerpo usar `[[enlace]]` o `[[enlace\|alias]]`, sin prefijos como `<--`. |
| **IDs reales** | Usar identificadores descriptivos, no placeholders como `C00XX-...`. |
| **Campos `cliente` y `sistema`** | Incluirlos en el frontmatter para que el filtrado por cliente del retriever funcione. |
| **Imágenes** | Usar sintaxis Markdown estándar `![alt](ruta.png)`, no wiki links `![[imagen.png]]`. |

### Plantillas disponibles

| Archivo | Propósito |
|---------|-----------|
| `plantillas/documento_ejemplo.md` | Documento normativo/política (ej. Políticas de Seguridad TI) |
| `plantillas/documento_word_ejemplo.md` | Documento importado de Word (ej. Manual de Procedimientos de Red) |
| `plantillas/000 - Plantilla Muro Cliente.md` | Muro de conocimiento / bitácora de cliente |
| `plantillas/plantilla_actuaciones_sistema.md` | Actuaciones técnicas de un subsistema (ej. Switches de un hotel) |

### Ejemplo de frontmatter válido

```yaml
---
id: hotel_villa_cortes_iptv_001
title: Configuración IPTV Hotel Villa Cortes
cliente: hotel_villa_cortes
sistema: iptv
categoria: infraestructura_red
criticidad: alta
autor: Departamento TI
tags:
  - "#hotel_villa_cortes"
  - "#iptv"
link_to: hotel_villa_cortes
fecha_actualizacion: '2026-12-13'
---
```

Después de crear o editar documentos, siempre ejecuta el indexador:

```bash
PYTHONPATH=. python3 -m src.vectorstore.indexer
```

---

## 📄 Documentar Incidencias (Agente de Documentación)

El proyecto incluye un **Agente de Documentación de Incidencias** (`src/documentation/agent.py`) que recibe notas crudas de un incidente (caso, pruebas y resolución) y, con ayuda del LLM local, las organiza siguiendo el esquema de frontmatter del proyecto y las guarda como archivo Markdown en `data/incidencias/`. Esto permite que múltiples clientes referencien el mismo caso vía `[[<CASE_ID>]]` sin duplicar detalles.

### ¿Qué hace el agente?

1. Recibe **caso**, **pruebas** y **resolución** (texto libre en castellano).
2. Llama al **LLM local** (ollama o llama.cpp) forzando salida JSON.
3. Valida que el frontmatter tenga todos los campos obligatorios: `id`, `title`, `caso`, `tipo`, `categoria`, `sistema`, `criticidad`, `tags`, `clientes_afectados`, `fecha_deteccion`, `fecha_actualizacion`.
4. Genera el **cuerpo Markdown** con las secciones estándar: Síntoma del Problema, Causa Raíz, Protocolo de Resolución y Comprobación de Verificación.
5. Guarda el archivo en `data/incidencias/<ID>.md` (listo para ser indexado y referenciado).

### Campos del frontmatter generado

| Campo | Descripción | Ejemplo |
|-------|-------------|---------|
| `id` | Identificador único del caso | `NET-IPTV-0042` |
| `title` | Título descriptivo corto | `Cortes de IPTV a los 4 minutos` |
| `caso` | Mismo valor que `id` | `NET-IPTV-0042` |
| `tipo` | Siempre `incidencia` | `incidencia` |
| `categoria` | Categoría técnica | `redes_iptv` |
| `sistema` | Sistema afectado | `iptv` |
| `criticidad` | `baja`, `media`, `alta`, `critica` | `alta` |
| `tags` | Lista de etiquetas con `#` | `["#incidencia", "#iptv", "#igmp"]` |
| `clientes_afectados` | Slugs de clientes afectados | `["hotel_villa_cortes"]` |
| `fecha_deteccion` | `YYYY-MM-DD` | `2026-10-27` |
| `fecha_actualizacion` | `YYYY-MM-DD` | `2026-10-27` |

### Formas de usar el agente

**Desde la CLI:**
```bash
PYTHONPATH=. python3 scripts/documentar_incidencia.py \
    --caso "Corte de IPTV cada 4 minutos en el switch del salón..." \
    --pruebas "Se capturó tráfico IGMP... el STB no responde a Queries de 0.0.0.0" \
    --resolucion "Se configuró SVI con IP 10.40.0.2/24 en la VLAN 400"
```

**Desde la API REST:**
```bash
curl -X POST http://localhost:8000/documentar-incidencia \
  -H "Content-Type: application/json" \
  -d '{"caso": "...", "pruebas": "...", "resolucion": "..."}'
```

**Desde la UI Streamlit:**
```bash
streamlit run src/ui/app.py
# → pestaña "📄 Documentar Incidencia"
```

**Desde Python:**
```python
from src.documentation import DocumentationAgent

agent = DocumentationAgent()
result = agent.run(
    caso="...",
    pruebas="...",
    resolucion="...",
    write_file=True,   # guarda en data/incidencias/<ID>.md
)
print(result.file_path)  # data/incidencias/NET-IPTV-0042.md
```

### Después de documentar

Siempre ejecuta el indexador para que el grafo y el vector store recojan el nuevo caso:

```bash
PYTHONPATH=. python3 -m src.vectorstore.indexer
```

Luego puedes referenciar el caso desde cualquier archivo de cliente vía wiki link:

```markdown
## Incidencias destacadas
- [[NET-IPTV-0042]]
```

---

## 🔐 Autenticación y Gestión de Usuarios

La interfaz Streamlit incluye un sistema de autenticación basado en SQLite (`data/usuarios.db`) con tres perfiles de usuario que controlan el acceso a las funcionalidades del sistema.

### Perfiles de Usuario

| Perfil | Icono | Pestañas disponibles | Configuración | Indexación | Gestión de usuarios |
|--------|-------|---------------------|---------------|------------|---------------------|
| **Consultor** | 🔍 | Chat / Consultas | ❌ No | ❌ No | ❌ No |
| **Documentalista** | 📝 | Chat + Editor + Documentar Incidencia | ❌ No | ❌ No | ❌ No |
| **Administrador** | ⚙️ | Todas + Gestión de Usuarios | ✅ Sí | ✅ Sí | ✅ Sí |

### Usuarios Predeterminados

Al iniciar el sistema por primera vez, se crean automáticamente los siguientes usuarios:

| Usuario | Contraseña | Perfil |
|---------|------------|--------|
| `consultor` | `consultor123` | Consultas |
| `documentalista` | `documentalista123` | Documentalista |
| `admin` | `admin123` | Administrador |

### Flujo de Acceso

1. **Pantalla de login:** Al acceder a `http://localhost:8501` se muestra el formulario de inicio de sesión.
2. **Detección automática de perfil:** Según el usuario logueado, se cargan automáticamente las pestañas y controles correspondientes.
3. **Gestión de usuarios (solo administrador):** Desde la pestaña "👥 Gestión de Usuarios" se pueden crear, visualizar y eliminar usuarios.

### Archivos del Sistema de Autenticación

| Archivo | Propósito |
|---------|-----------|
| `src/auth/database.py` | Base de datos SQLite y operaciones CRUD de usuarios |
| `src/auth/auth.py` | Lógica de login, logout y estado de sesión en Streamlit |
| `src/auth/__init__.py` | Paquete de autenticación |
| `src/ui/app.py` | Interfaz integrada con login y control de acceso por perfil |

### Seguridad

- Contraseñas hasheadas con **PBKDF2-SHA256** (100,000 iteraciones) y salt aleatorio por usuario
- Sesión mantenida en `st.session_state` mientras se navega por la aplicación
- Cierre de sesión disponible desde la barra lateral

---

## 🚀 Hoja de Ruta

1. **Fase 1:** Diseño arquitectónico, directrices y estructuración documental. *(Completado)*
2. **Fase 2:** Implementación del Parser de Markdown, extracción de enlaces wiki y construcción del grafo con NetworkX. *(Completado)*
3. **Fase 3:** Configuración del sistema de chunking jerárquico y almacenamiento vectorial local. *(Completado)*
4. **Fase 4:** Desarrollo del motor de recuperación híbrida (Vector + Grafo) y conexión con LLM local. *(Completado)*
5. **Fase 5:** Pruebas de integración sobre documentación real de la Base del Conocimiento y optimización de rendimiento. *(Completado)*
6. **Fase 6:** Capa de Servicio (API REST con FastAPI) y Orquestación. *(Completado)*
7. **Fase 7:** Persistencia del Grafo, Interfaz de Chat CLI Interactiva y Contenerización Docker/Docker Compose. *(Completado)*
8. **Fase 8A:** Interfaz Web Visual con Streamlit y Panel de Control. *(Completado)*
9. **Sprint 1 (v0.9.0):** Mejoras Core - Graph Expansion real, LLM Retry/Backoff, Config Centralizada. *(Completado)*
10. **Sprint 1.1 (v0.9.1):** TUI Textual, Configuración `.env` y Soporte Multi-Interfaz. *(Completado)*
11. **Sprint 1.2 (v0.9.2):** Modelo Ligero 1B, Deduplicación de Contextos y Optimización para Hardware Limitado. *(Completado)*
12. **Sprint 1.3 (v0.9.3):** Ingesta de Documentos Word (.docx) y PDF. *(Completado)*
13. **Sprint 1.6 (v0.9.6):** Extractor de Entidades y Relaciones con LLM (Opción A por defecto, Opción C opcional para producción). *(Completado)*
14. **Sprint 1.6-delta (v0.9.6-delta):** Agente de Documentación de Incidencias, endpoint `POST /documentar-incidencia` y pestaña UI "Documentar Incidencia". *(Completado)*
15. **Sprint 1.6-epsilon (v0.9.6-epsilon):** TUI: corrección de envuelto de líneas y eliminación de scroll horizontal en el widget `Log` (`src/ui/tui.py`). *(Completado)*
16. **Sprint 1.6-zeta (v0.9.6-zeta):** Centralización completa de configuración en `.env` como única fuente de verdad (CHUNK_MAX_SIZE, MAX_CONTEXT_CHARS, MAX_CHUNK_CHARS, MAX_CONTEXTS_PER_SOURCE, etc.) y botón "🗑️ Borrar conversación" en la UI Streamlit. *(Completado)*
