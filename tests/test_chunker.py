import pytest
from src.ingestion.chunker import HierarchicalMarkdownChunker

def test_chunker_hierarchical():
    content = """---
title: Test Doc
---
Intro text here.

# Section 1
Content of section 1.

## Subsection 1.1
Content of subsection 1.1.
"""
    parsed = {
        "source_path": "test.md",
        "frontmatter": {"title": "Test Doc"},
        "content": content,
        "wiki_links": []
    }

    chunker = HierarchicalMarkdownChunker()
    chunks = chunker.chunk_document(parsed)

    assert len(chunks) >= 3
    assert any("Intro" in c["header_path"] for c in chunks)
    assert any("Section 1" in c["header_path"] for c in chunks)
    assert any("Subsection 1.1" in c["header_path"] for c in chunks)


def test_chunker_does_not_split_fenced_code_block():
    """Un bloque de código cercado (```) no debe partirse entre dos chunks."""
    content = """---
title: Test Doc
---
Intro text here.

# Seccion 1

Aquí hay un bloque de código:

```python
def funcion():
    print('hola mundo')
    for i in range(10):
        print(i)
```

Despues del bloque hay más texto.

# Seccion 2

Otra seccion.
"""
    parsed = {
        "source_path": "test.md",
        "frontmatter": {"title": "Test Doc"},
        "content": content,
        "wiki_links": []
    }

    chunker = HierarchicalMarkdownChunker()
    chunks = chunker.chunk_document(parsed)

    # Al menos un chunk debe contener el bloque de código completo
    code_chunks = [c for c in chunks if "def funcion():" in c["content"]]
    assert len(code_chunks) >= 1, "No se encontró un chunk con el bloque de código"

    # Ningún chunk debe contener el inicio del bloque sin su cierre
    for c in code_chunks:
        assert "print(i)" in c["content"], f"El bloque de código está partido en: {c['chunk_id']}"
        assert "```" in c["content"], f"Falta el cierre del bloque de código en: {c['chunk_id']}"


def test_chunker_does_not_split_tilde_code_block():
    """Un bloque de código con tildes (~~~) no debe partirse entre dos chunks."""
    content = """---
title: Test Doc
---
# Seccion 1

Configuracion:

~~~bash
set interface ge-0/0/0 unit 0 family inet address 10.0.0.1/24
commit
~~~

Fin de la seccion.

# Seccion 2

Otra seccion.
"""
    parsed = {
        "source_path": "test.md",
        "frontmatter": {"title": "Test Doc"},
        "content": content,
        "wiki_links": []
    }

    chunker = HierarchicalMarkdownChunker()
    chunks = chunker.chunk_document(parsed)

    code_chunks = [c for c in chunks if "set interface" in c["content"]]
    assert len(code_chunks) >= 1, "No se encontró un chunk con el bloque de código tilde"

    for c in code_chunks:
        assert "commit" in c["content"], f"El bloque tilde está partido en: {c['chunk_id']}"
        assert "~~~" in c["content"], f"Falta el cierre del bloque tilde en: {c['chunk_id']}"


def test_chunker_protects_code_block_at_chunk_boundary():
    """Si el corte de un chunk cae dentro de un bloque de código, se extiende hasta el cierre."""
    content = """---
title: Test Doc
---
# Seccion 1

Texto antes del código.

```sql
SELECT * FROM tabla
WHERE condicion = 1
ORDER BY id;
```

# Seccion 2

Otra seccion.
"""
    parsed = {
        "source_path": "test.md",
        "frontmatter": {"title": "Test Doc"},
        "content": content,
        "wiki_links": []
    }

    chunker = HierarchicalMarkdownChunker()
    chunks = chunker.chunk_document(parsed)

    # El chunk de Seccion 1 debe incluir todo el bloque SQL, no partirlo
    sec1_chunks = [c for c in chunks if "Seccion 1" in c["header_path"]]
    assert len(sec1_chunks) >= 1
    sec1_content = sec1_chunks[0]["content"]
    assert "SELECT * FROM tabla" in sec1_content
    assert "ORDER BY id;" in sec1_content
    assert "```" in sec1_content


def test_chunker_protects_code_block_in_intro():
    """Un bloque de código en la sección de introducción no debe partirse."""
    content = """---
title: Test Doc
---

```json
{
  "cliente": "Hotel Guayarmina",
  "sistema": "iptv",
  "vlan": 400
}
```

# Seccion 1

Contenido de la seccion.
"""
    parsed = {
        "source_path": "test.md",
        "frontmatter": {"title": "Test Doc"},
        "content": content,
        "wiki_links": []
    }

    chunker = HierarchicalMarkdownChunker()
    chunks = chunker.chunk_document(parsed)

    intro_chunks = [c for c in chunks if "Introduction" in c["header_path"]]
    assert len(intro_chunks) >= 1
    intro_content = intro_chunks[0]["content"]
    assert '"cliente"' in intro_content
    assert '"vlan": 400' in intro_content
    assert "```" in intro_content
