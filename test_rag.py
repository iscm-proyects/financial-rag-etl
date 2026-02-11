from src.services.rag_engine import FinancialRAG
import logging

# Configurar log para ver qué pasa
logging.basicConfig(level=logging.INFO)


def test():
    print("🚀 Iniciando prueba de conexión con Vertex AI Search...")

    try:
        rag = FinancialRAG()

        # Una pregunta que debería estar en los PDFs que subimos
        pregunta = "¿Cuáles son los factores de riesgo de Tienda Amiga?"

        print(f"\n🔎 Pregunta: {pregunta}")
        print("⏳ Consultando...")

        respuesta = rag.consultar_rag_completo(pregunta)

        print("\n" + "=" * 60)
        print("🤖 RESPUESTA GENERADA:")
        print("=" * 60)
        print(respuesta)

    except Exception as e:
        print(f"\n❌ Error durante la prueba: {e}")
        print("💡 Consejo: Verifica que tu DATA_STORE_ID en el .env sea el correcto.")


if __name__ == "__main__":
    test()