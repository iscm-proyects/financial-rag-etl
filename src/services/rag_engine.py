from typing import List
from google.api_core.client_options import ClientOptions
from google.cloud import discoveryengine_v1 as discoveryengine
import vertexai
from vertexai.generative_models import GenerativeModel
from src.config import settings  # <-- Asegúrate de importar settings


class FinancialRAG:
    def __init__(self):
        self.project_id = settings.PROJECT_ID
        self.location = "global"
        self.data_store_id = settings.DATA_STORE_ID

        if not self.data_store_id:
            raise ValueError("❌ Faltan DATA_STORE_ID en el .env")

        # Configurar el cliente de búsqueda (Vertex AI Search)
        self.client_options = (
            ClientOptions(api_endpoint=f"{self.location}-discoveryengine.googleapis.com")
            if self.location != "global" else None
        )
        self.client = discoveryengine.SearchServiceClient(client_options=self.client_options)
        self.serving_config = self.client.serving_config_path(
            project=self.project_id,
            location=self.location,
            data_store=self.data_store_id,
            serving_config="default_config",
        )

        # Inicializar Gemini
        # Usamos la ubicación definida en config (us-central1)
        vertexai.init(project=self.project_id, location=settings.LOCATION)

        # --- AQUÍ ESTÁ EL CAMBIO ---
        print(f"🤖 Inicializando modelo: {settings.VERTEX_MODEL_NAME}")
        self.model = GenerativeModel(settings.VERTEX_MODEL_NAME)

    def buscar_contexto(self, query: str, top_k: int = 5) -> List[str]:
        """
        Busca en los PDFs indexados y devuelve los fragmentos de texto más relevantes.
        """
        print(f"   🔎 Buscando en Vertex AI Search: '{query}'...")

        request = discoveryengine.SearchRequest(
            serving_config=self.serving_config,
            query=query,
            page_size=top_k,
            content_search_spec={
                "snippet_spec": {"return_snippet": True},
                "summary_spec": {"summary_result_count": 5, "include_citations": True},
            },
        )

        try:
            response = self.client.search(request)
            contextos = []

            for result in response.results:
                datos_struct = result.document.derived_struct_data
                titulo = datos_struct.get("title", "Documento sin título")
                link = datos_struct.get("link", "")

                snippet = ""
                if datos_struct.get("snippets"):
                    snippet = datos_struct.get("snippets")[0].get("snippet", "")
                elif datos_struct.get("extractive_answers"):
                    snippet = datos_struct.get("extractive_answers")[0].get("content", "")
                else:
                    snippet = "Contenido relevante encontrado en el documento."

                contexto_formateado = f"""
                FUENTE: {titulo}
                ENLACE: {link}
                CONTENIDO: ...{snippet}...
                """
                contextos.append(contexto_formateado)

            return contextos

        except Exception as e:
            print(f"   ❌ Error buscando documentos: {e}")
            return []

    def consultar_rag_completo(self, query: str):
        # 1. Recuperar Contexto
        contextos = self.buscar_contexto(query)

        if not contextos:
            return "No encontré información relevante en los documentos de la BBV para responder a tu pregunta."

        texto_contexto = "\n\n".join(contextos)

        # 2. Construir Prompt
        prompt_final = f"""
        Eres un analista financiero experto en el Mercado de Valores Boliviano.
        Responde a la pregunta del usuario basándote EXCLUSIVAMENTE en el contexto proporcionado abajo.

        Si la respuesta incluye datos numéricos, menciónalos con precisión.
        Cita siempre el nombre del documento fuente (ej: "Según el Prospecto de Bonos...").
        Si la información no está en el contexto, indica claramente que no tienes datos sobre ese tema específico.

        --- CONTEXTO RECUPERADO (Documentos Oficiales) ---
        {texto_contexto}
        --------------------------------------------------

        PREGUNTA DEL USUARIO: {query}
        """

        print("   🧠 Razonando respuesta con Gemini...")

        try:
            response = self.model.generate_content(prompt_final)
            return response.text
        except Exception as e:
            return f"Error generando respuesta con Gemini: {e}"