import re
from typing import List, Dict, Any, Optional

from src.config import get_settings


class HierarchicalMarkdownChunker:
    """Fragmentador de documentos Markdown respetando la jerarquía de encabezados (#, ##, ###)
    y manteniendo los bloques de código intactos (sin partirlos)."""

    HEADING_REGEX = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)
    # Bloques de código cercados (fenced code blocks): ``` o ~~~ , opcionalmente con idioma
    CODE_FENCE_REGEX = re.compile(r'^(```|~~~)(\w*)\s*$', re.MULTILINE)

    def _code_block_char_ranges(self, content: str) -> List[tuple]:
        """Devuelve lista de (start_char, end_char) de bloques de código cercados.
        end_char es exclusivo e incluye la línea de cierre y su salto de línea."""
        ranges: List[tuple] = []
        lines = content.split('\n')

        # Offsets de carácter de inicio de cada línea para mapear línea -> rango de caracteres
        line_offsets: List[int] = []
        offset = 0
        for line in lines:
            line_offsets.append(offset)
            offset += len(line) + 1  # +1 por el '\n'

        i = 0
        while i < len(lines):
            m = self.CODE_FENCE_REGEX.match(lines[i])
            if m:
                fence_char = m.group(1)
                start_char = line_offsets[i]
                end_char = None
                j = i + 1
                while j < len(lines):
                    close_m = re.match(r'^(\s*)(' + re.escape(fence_char) + r')\s*$', lines[j])
                    if close_m:
                        end_char = line_offsets[j] + len(lines[j]) + 1  # incluir cierre + newline
                        break
                    j += 1
                if end_char is None:
                    end_char = len(content)  # bloque sin cierre: llevar hasta el final
                ranges.append((start_char, end_char))
                i = j + 1 if end_char is not None and j < len(lines) else len(lines)
            else:
                i += 1
        return ranges

    def _protect_code_blocks(self, start_pos: int, end_pos: int, content: str) -> tuple:
        """Ajusta start_pos/end_pos para no partir ningún bloque de código.
        Si un corte cae dentro de un bloque de código, lo extiende hasta el cierre."""
        for (cb_start, cb_end) in self._code_block_char_ranges(content):
            # Si start_pos cae dentro de un bloque, llevarlo al inicio del bloque
            if cb_start < start_pos < cb_end:
                start_pos = cb_start
            # Si end_pos cae dentro de un bloque, extender hasta el cierre
            if cb_start < end_pos < cb_end:
                end_pos = cb_end
        return start_pos, end_pos

    def chunk_document(self, parsed_doc: Dict[str, Any], max_chunk_size: Optional[int] = None) -> List[Dict[str, Any]]:
        settings = get_settings()
        max_chunk_size = max_chunk_size or settings.chunk_max_size
        content = parsed_doc.get("content", "")
        source_path = parsed_doc.get("source_path", "")
        frontmatter = parsed_doc.get("frontmatter", {})
        wiki_links = parsed_doc.get("wiki_links", [])

        matches = list(self.HEADING_REGEX.finditer(content))
        
        if not matches:
            return [{
                "chunk_id": f"{source_path}#chunk-0",
                "source_path": source_path,
                "header_path": frontmatter.get("title", source_path),
                "content": content,
                "frontmatter": frontmatter,
                "wiki_links": wiki_links
            }]

        chunks = []
        intro_text = content[:matches[0].start()].strip()
        if intro_text:
            intro_start, intro_end = self._protect_code_blocks(0, matches[0].start(), content)
            intro_text = content[intro_start:intro_end].strip()
            chunks.append({
                "chunk_id": f"{source_path}#intro",
                "source_path": source_path,
                "header_path": f"{frontmatter.get('title', source_path)} > Introduction",
                "content": intro_text,
                "frontmatter": frontmatter,
                "wiki_links": wiki_links
            })

        for i, match in enumerate(matches):
            level = len(match.group(1))
            title = match.group(2).strip()
            start_pos = match.start()
            # Buscar el siguiente encabezado del MISMO nivel o superior (no inferior)
            end_pos = len(content)
            for j in range(i + 1, len(matches)):
                next_level = len(matches[j].group(1))
                if next_level <= level:
                    end_pos = matches[j].start()
                    break
            
            # No partir bloques de código: extender el chunk si el corte cae dentro de uno
            start_pos, end_pos = self._protect_code_blocks(start_pos, end_pos, content)
            chunk_content = content[start_pos:end_pos].strip()
            
            chunks.append({
                "chunk_id": f"{source_path}#heading-{i}-{title.lower().replace(' ', '-')}",
                "source_path": source_path,
                "header_path": f"{frontmatter.get('title', source_path)} > {title}",
                "content": chunk_content,
                "frontmatter": frontmatter,
                "wiki_links": wiki_links
            })

        return chunks
