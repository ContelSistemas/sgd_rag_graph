import sys
from src.config import get_settings
from src.vectorstore.store import VectorStoreManager
from src.graph.manager import KnowledgeGraphManager
from src.retrieval.hybrid import HybridRetriever
from src.generation.local_llm import LocalLLMClient

settings = get_settings()

def main():
    print("=== Chat Interactivo - Graph RAG para Base del Conocimiento ===")
    print("Inicializando componentes...")
    
    vector_store = VectorStoreManager(persist_directory=settings.vector_store_dir)
    graph_manager = KnowledgeGraphManager(persist_path=settings.graph_persist_path)
    retriever = HybridRetriever(vector_store=vector_store, graph_manager=graph_manager)
    
    # Configurar cliente LLM local. Los valores se toman de .env (una sola fuente de verdad)
    # y se pueden sobresober opcionalmente por argumentos de línea de comandos.
    backend = sys.argv[1] if len(sys.argv) > 1 else settings.llm_backend
    base_url = sys.argv[2] if len(sys.argv) > 2 else settings.llm_base_url
    timeout = settings.llm_timeout
    
    # model_name se toma automáticamente de settings.llm_model_name (LLM_MODEL_NAME en .env)
    llm = LocalLLMClient(backend=backend, base_url=base_url, timeout=timeout)
    print(f"LLM conectado con backend '{backend}' en '{base_url}' (modelo: {llm.model_name}).")
    print(f"Embeddings: {settings.embedding_model}")
    print("Escribe tu consulta sobre la Base del Conocimiento (o 'salir' para terminar):\n")
    
    while True:
        try:
            query = input("KB Query > ").strip()
            if not query or query.lower() in ["salir", "exit", "quit"]:
                print("¡Hasta luego!")
                break
                
            print("Buscando en vector store y grafo de conocimiento...")
            results = retriever.retrieve(query, top_k=settings.default_top_k, graph_radius=settings.default_graph_radius)
            
            print(f"Recuperados {len(results)} fragmentos/contextos.")
            print("Generando respuesta con LLM local...")
            
            response = llm.generate_response(query, results)
            print(f"\n--- Respuesta ---\n{response}\n-----------------\n")
            
        except KeyboardInterrupt:
            print("\n¡Hasta luego!")
            break
        except Exception as e:
            print(f"Error procesando consulta: {e}")
            
if __name__ == "__main__":
    main()
