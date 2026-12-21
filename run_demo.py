from pathlib import Path
from src.config import get_settings
from src.vectorstore.indexer import KnowledgeBaseIndexer
from src.retrieval.hybrid import HybridRetriever
from src.vectorstore.store import VectorStoreManager
from src.graph.manager import KnowledgeGraphManager
from src.generation.local_llm import LocalLLMClient

settings = get_settings()

def main():
    print("=== Graph RAG para Base del Conocimiento - Demostración de Integración E2E ===")
    
    # 1. Indexación de documentos de la Base del Conocimiento
    print("\n[1] Iniciando indexación de documentos en '{}'...".format(settings.data_dir))
    indexer = KnowledgeBaseIndexer(data_dir=settings.data_dir, vector_dir=settings.vector_store_dir)
    total_chunks = indexer.run_indexing()
    print(f" -> Indexación completada. Total de chunks indexados: {total_chunks}")
    print(f" -> Nodos en el grafo de conocimiento: {len(indexer.graph_manager.graph.nodes)}")
    
    # 2. Recuperación Híbrida
    print("\n[2] Probando recuperación híbrida (Vectorial + Grafo)...")
    retriever = HybridRetriever(vector_store=indexer.vector_store, graph_manager=indexer.graph_manager)
    
    query = "¿Cuándo se bloqueó la OLT?"
    print(f" -> Consulta: '{query}'")
    results = retriever.retrieve(query, top_k=settings.default_top_k, graph_radius=settings.default_graph_radius)
    print(f" -> Fragmentos y contextos recuperados: {len(results)}")
    
    for i, res in enumerate(results, 1):
        print(f"    [{i}] Tipo: {res['type']} | ID: {res['chunk_id']} | Título: {res['metadata'].get('title', 'N/A')}")
        print(f"        Extracto: {res['content'][:150]}...")
        
    # 3. Prueba de Generación LLM Local (Ollama / Llama.cpp)
    print("\n[3] Probando cliente LLM Local...")
    # Backend, base_url y modelo se toman de .env (una sola fuente de verdad)
    llm = LocalLLMClient(backend=settings.llm_backend, base_url=settings.llm_base_url, timeout=settings.llm_timeout)
    print(f" -> Backend: {settings.llm_backend} | URL: {settings.llm_base_url} | Modelo: {llm.model_name}")
    
    print(" -> Enviando consulta y contexto al motor LLM local...")
    response = llm.generate_response(query, results)
    print("\nRespuesta Generada por el LLM Local:\n")
    print(response)
    print("\n=== Demostración E2E Finalizada ===")
    print(f"(Modelo LLM usado: {llm.model_name} — cambia LLM_MODEL_NAME en .env para usar otro.)")

if __name__ == "__main__":
    main()
