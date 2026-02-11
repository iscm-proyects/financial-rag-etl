from google.cloud import aiplatform
from src.config import settings


def listar_modelos_visibles():
    print(f"🔍 Escaneando modelos en: {settings.PROJECT_ID} / {settings.LOCATION}")

    try:
        aiplatform.init(project=settings.PROJECT_ID, location=settings.LOCATION)
        # Esto lista los modelos "Foundation" (los de Google)
        models = aiplatform.Model.list(project=settings.PROJECT_ID, location=settings.LOCATION)

        if not models:
            print("⚠️ La lista está vacía. Esto confirma que la API no responde o la región es incorrecta.")
            print("Intenta cambiar GOOGLE_CLOUD_LOCATION en tu .env a 'us-east1' o 'us-west1'")
        else:
            print(f"✅ Se encontraron {len(models)} modelos.")
            for model in models:
                print(f" - {model.display_name} ({model.resource_name})")

    except Exception as e:
        print(f"❌ Error al conectar con el catálogo: {e}")
        print("Esto suele significar que la API 'Vertex AI' está deshabilitada.")


if __name__ == "__main__":
    listar_modelos_visibles()