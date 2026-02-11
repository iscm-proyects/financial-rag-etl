import time
from google.cloud import discoveryengine_v1 as discoveryengine
from google.api_core.client_options import ClientOptions
from src.config import settings


def create_sql_specialist_agent():
    PROJECT_ID = settings.PROJECT_ID
    LOCATION = "global"
    APP_ID = "agente-sql-especialista"  # ID único para este agente

    print(f"👷 Iniciando construcción del Agente SQL en: {LOCATION}")

    # 1. Encontrar el ID exacto del Data Store SQL
    client_ds = discoveryengine.DataStoreServiceClient()
    parent = f"projects/{PROJECT_ID}/locations/{LOCATION}/collections/default_collection"

    sql_store_id = None
    print("🔍 Buscando 'bbv-eeff-db'...")

    for store in client_ds.list_data_stores(parent=parent):
        if "eeff" in store.display_name.lower() or "bbv-eeff" in store.name:
            sql_store_id = store.name.split("/")[-1]
            print(f"   ✅ ¡Encontrado! ID: {sql_store_id} ({store.display_name})")
            break

    if not sql_store_id:
        print("❌ Error: No encontré el Data Store 'bbv-eeff-db'. Revisa el nombre.")
        return

    # 2. Configurar el Motor (Agente)
    client_engine = discoveryengine.EngineServiceClient()

    engine_config = discoveryengine.Engine(
        display_name="Agente SQL Especialista",
        solution_type=discoveryengine.SolutionType.SOLUTION_TYPE_CHAT,
        data_store_ids=[sql_store_id],  # SOLO conectamos la base de datos
        common_config=discoveryengine.Engine.CommonConfig(
            company_name="Bisa Bolsa"
        ),
        chat_engine_config=discoveryengine.Engine.ChatEngineConfig(
            agent_creation_config=discoveryengine.Engine.ChatEngineConfig.AgentCreationConfig(
                default_language_code="es",
                time_zone="America/La_Paz",
                business="Bolsa Boliviana de Valores"
            )
        )
    )

    # 3. Crear el Agente
    print(f"🚀 Creando '{APP_ID}'... (Tarda ~1-2 mins)")
    try:
        operation = client_engine.create_engine(
            parent=parent,
            engine=engine_config,
            engine_id=APP_ID
        )
        response = operation.result()
        print(f"🎉 ¡LISTO! Agente creado: {response.name}")
        print("👉 Ve a la consola y configura sus instrucciones.")

    except Exception as e:
        print(f"⚠️ Nota: Si dice 'already exists', es que ya lo creaste. Ve a editarlo.")
        print(f"Detalle: {e}")


if __name__ == "__main__":
    create_sql_specialist_agent()