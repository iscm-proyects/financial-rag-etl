import json
import vertexai
from vertexai.generative_models import GenerativeModel, Part, GenerationConfig
from src.config import settings


class PDFProcessor:
    def __init__(self):
        """
        Inicializa la conexión con Vertex AI usando las variables de entorno.
        """
        try:
            vertexai.init(project=settings.PROJECT_ID, location=settings.LOCATION)
            self.model = GenerativeModel(settings.MODEL_NAME)
            print(f"✅ Vertex AI inicializado con modelo: {settings.MODEL_NAME}")
        except Exception as e:
            print(f"❌ Error inicializando Vertex AI: {e}")
            raise

    def extract_table_data(self, pdf_bytes: bytes) -> list[dict]:
        """
        Envía los bytes del PDF a Gemini y extrae las filas contables.
        Retorna una lista de diccionarios con formato estandarizado.
        """

        # 1. Configuración para forzar respuesta JSON (JSON Mode)
        generation_config = GenerationConfig(
            temperature=0.0,  # Determinismo máximo
            response_mime_type="application/json"
        )

        # 2. Convertir bytes a objeto Part de Vertex AI
        pdf_part = Part.from_data(data=pdf_bytes, mime_type="application/pdf")

        # 3. Prompt de Ingeniería (ETL)
        prompt = """
        Actúa como un analista de datos experto en auditoría financiera.
        Analiza el documento PDF adjunto. Tu objetivo es extraer la tabla financiera principal.

        REGLAS DE EXTRACCIÓN ESTRICTAS:
        1. Identifica las filas que contienen cuentas contables.
        2. Busca patrones donde el CÓDIGO de cuenta y el NOMBRE estén juntos (ej: "1010000-Disponibilidades"). Sepáralos.
        3. Si la fila tiene un código numérico al inicio, EXTRÁELA.
        4. Si la fila es un total o título SIN código numérico (ej: "Total Activo Corriente"), IGNÓRALA.
        5. Limpia el campo 'Valor': elimina separadores de miles (comas) y asegúrate de que sea un número flotante.

        OUTPUT ESPERADO (Formato JSON):
        Devuelve una lista de objetos JSON con estas claves exactas:
        [
            {
                "Codigo_Cuenta": "string",
                "Nombre_Cuenta": "string", 
                "Valor": float
            }
        ]
        """

        try:
            # 4. Llamada al Modelo
            response = self.model.generate_content(
                [pdf_part, prompt],
                generation_config=generation_config
            )

            # 5. Parseo de la respuesta
            # Como usamos response_mime_type="application/json", el texto ya es un JSON válido
            json_data = json.loads(response.text)

            return json_data

        except json.JSONDecodeError:
            print("❌ Error: Gemini no devolvió un JSON válido.")
            print(f"Respuesta cruda: {response.text}")
            return []
        except Exception as e:
            print(f"❌ Error procesando PDF con Vertex AI: {e}")
            return []