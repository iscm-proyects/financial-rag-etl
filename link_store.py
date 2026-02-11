
import os
from google.cloud import discoveryengine_v1 as discoveryengine
from google.api_core.client_options import ClientOptions
from src.config import settings


def link_data_store():
    # --- CONFIGURACIÓN ---
    PROJECT_ID = settings.PROJECT_ID
    LOCATION = "global"

    # ⚠️ IMPORTANTE: Pon aquí el ID EXACTO de tu App (mira la URL en tu navegador)
    # Ejemplo: 'rag-financial-emisores_1770047278548'
    APP_ID = "rag-financial-emisores_1770047278548"  # <--- ¡REVISA ESTO!

    # El ID del nuevo Data Store SQL que creaste
    NEW_DATA_STORE_ID = "bbv-eeff-db_1770051620893"

    # El ID del Data Store de PDFs (ya lo tienes en el .env)
    OLD_DATA_STORE_ID = settings.DATA_STORE_ID

    print(f"🔧 Configurando cliente para App: {APP_ID}")

    client_options = (
        ClientOptions(api_endpoint=f"{LOCATION}-discoveryengine.googleapis.com")
        if LOCATION != "global" else None
    )
    client = discoveryengine.EngineServiceClient(client_options=client_options)

    # --- 1. CONSTRUIR LA RUTA (Aquí estaba el error) ---
    # La ruta completa es: projects/{p}/locations/{l}/collections/{c}/engines/{e}
    engine_name = client.engine_path(
        project=PROJECT_ID,
        location=LOCATION,
        collection="default_collection",  # <--- ESTO FALTABA
        engine=APP_ID
    )

    print(f"🎯 Apuntando al motor: {engine_name}")
    print(f"🔗 Vinculando: \n  1. {OLD_DATA_STORE_ID} (PDFs)\n  2. {NEW_DATA_STORE_ID} (SQL)")

    # --- 2. ACTUALIZAR EL MOTOR ---
    engine = discoveryengine.Engine(
        name=engine_name,
        # Le pasamos la lista completa de cerebros que debe tener
        data_store_ids=[OLD_DATA_STORE_ID, NEW_DATA_STORE_ID]
    )

    request = discoveryengine.UpdateEngineRequest(
        engine=engine,
        update_mask={"paths": ["data_store_ids"]}
    )

    try:
        operation = client.update_engine(request=request)
        print("⏳ Enviando petición a Google Cloud... (esto puede tardar unos segundos)")
        response = operation.result()

        print("\n" + "=" * 40)
        print("✅ ¡VINCULACIÓN EXITOSA!")
        print("=" * 40)
        print(f"Tu App ahora está conectada a: {response.data_store_ids}")
        print("🚀 Ahora puedes preguntar sobre Estados Financieros Y Prospectos.")

    except Exception as e:
        print("\n❌ Error al vincular:")
        print(e)
        print(
            "\n💡 Pista: Si es un 404, verifica que el 'APP_ID' en este script sea IDÉNTICO al que sale en la URL de tu consola.")


if __name__ == "__main__":
    link_data_store()