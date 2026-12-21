import re
from typing import List, Dict, Any, Optional

from src.config import get_settings


class HierarchicalMarkdownChunker:
    """Fragmentador de documentos Markdown respetando la jerarquía de encabezados (#, ##, ###)."""

    HEADING_REGEX = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)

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
