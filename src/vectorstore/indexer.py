from pathlib import Path
from typing import Optional, Set
from src.config import get_settings
from src.ingestion.parser import MarkdownParser
from src.ingestion.chunker import HierarchicalMarkdownChunker
from src.graph.manager import KnowledgeGraphManager
from src.graph.extractor import LLMExtractor, populate_graph_from_extraction
from src.vectorstore.store import VectorStoreManager

class KnowledgeBaseIndexer:
    """Pipeline completo de indexación para la Base del Conocimiento (Parser + Chunker + Graph + VectorStore)."""

    def __init__(self, data_dir: Optional[str] = None, vector_dir: Optional[str] = None):
        settings = get_settings()
        self.data_dir = Path(data_dir or settings.data_dir)
        self.parser = MarkdownParser()
        self.chunker = HierarchicalMarkdownChunker()
        self.graph_manager = KnowledgeGraphManager(persist_path=settings.graph_persist_path)
        self.vector_store = VectorStoreManager(persist_directory=vector_dir or settings.vector_store_dir)

        self.extractor = None
        if settings.extraction_enabled:
            try:
                self.extractor = LLMExtractor()
            except Exception as e:
                print(f"Aviso: no se pudo inicializar el extractor LLM: {e}")
                self.extractor = None

    def _obtener_source_paths_en_chromadb(self) -> Set[str]:
        """Devuelve el conjunto de source_paths que ya existen en ChromaDB."""
        sources: Set[str] = set()
        if not self.vector_store.collection:
            return sources
        try:
            results = self.vector_store.collection.get()
            if results and results.get("metadatas"):
                for meta in results["metadatas"]:
                    sp = meta.get("source_path")
                    if sp:
                        sources.add(str(sp))
        except Exception:
            pass
        return sources

    def _reconciliar_almacenes(self, archivos_en_disco: Set[str]) -> None:
        """Sincroniza ChromaDB y el grafo con los archivos que realmente existen en disco.

        - Elimina de ChromaDB los chunks de archivos que ya no están en disco.
        - Elimina del grafo los nodos de documento cuyo archivo fuente desapareció,
          junto con todas sus aristas (entrantes y salientes).
        """
        # 1. Limpiar ChromaDB: chunks de archivos eliminados
        sources_en_chromadb = self._obtener_source_paths_en_chromadb()
        sources_eliminadas = sources_en_chromadb - archivos_en_disco
        for source_path in sources_eliminadas:
            print(f"Reconciliación: eliminando chunks de archivo eliminado: {source_path}")
            self.vector_store.delete_chunks_by_source(source_path)

        # 2. Limpiar grafo: nodos de documento huérfanos (archivo no existe en disco)
        for node_id, attrs in list(self.graph_manager.graph.nodes(data=True)):
            source_path = attrs.get("source_path")
            if source_path and str(source_path) not in archivos_en_disco:
                print(f"Reconciliación: eliminando nodo huérfano del grafo: {node_id}")
                self.graph_manager.remove_document_node(node_id)

    def run_indexing(self) -> int:
        if not self.data_dir.exists():
            return 0

        md_files = [f for f in self.data_dir.glob("**/*.md") if f.is_file() and "vectorstore" not in f.parts]
        archivos_en_disco = {str(f) for f in md_files}

        # Reconciliar almacenes antes de indexar: limpiar documentos eliminados y huérfanos
        self._reconciliar_almacenes(archivos_en_disco)

        total_chunks = 0

        for file_path in md_files:
            try:
                parsed = self.parser.parse_file(file_path)
                frontmatter = parsed.get("frontmatter", {})
                doc_id = frontmatter.get("id", file_path.stem)

                self.graph_manager.add_document_node(doc_id, {
                    "source_path": str(file_path),
                    "title": frontmatter.get("title", file_path.stem),
                    "category": frontmatter.get("categoria", frontmatter.get("category", "General"))
                })

                for link in parsed.get("wiki_links", []):
                    target_id = link["target"]
                    self.graph_manager.add_relation(doc_id, target_id, relation_type="wiki_link")

                chunks = self.chunker.chunk_document(parsed)
                if chunks:
                    self.vector_store.delete_chunks_by_source(str(file_path))
                    self.vector_store.add_chunks(chunks)
                    total_chunks += len(chunks)

                    # Extracción de entidades y relaciones por chunk (solo si el extractor está disponible)
                    if self.extractor:
                        for chunk in chunks:
                            try:
                                populate_graph_from_extraction(
                                    kg_manager=self.graph_manager,
                                    extractor=self.extractor,
                                    text=chunk["content"],
                                    chunk_id=chunk["chunk_id"],
                                    source_path=str(file_path),
                                    frontmatter=frontmatter,
                                    add_frontmatter_nodes=False,  # evita duplicados con lo que ya hace el indexer
                                )
                            except Exception as e:
                                print(f"Aviso: extracción falló para chunk {chunk['chunk_id']}: {e}")

            except Exception as e:
                print(f"Error indexando {file_path}: {e}")

        return total_chunks


if __name__ == "__main__":
    indexer = KnowledgeBaseIndexer()
    total = indexer.run_indexing()
    print(f"Total chunks indexados: {total}")
