import vertexai
from vertexai.generative_models import GenerativeModel
from src.config import settings

# Nombres de modelos probables para el ecosistema 2026
# Probamos variantes con y sin ".0" y versiones flash/pro
CANDIDATOS_2026 = [

# --- Experimentales (A veces son los únicos activos en preview) ---
    "gemini-3-flash",
    "gemini-3-pro-preview",
    # --- Generación 3.0 (La actual) ---
    "gemini-3.0-pro",
    "gemini-3.0-pro-001",
    "gemini-3.0-flash",
    "gemini-3.0-flash-001",
    "gemini-3.0-ultra",

    # --- Generación 2.5 (La estable/LTS) ---
    "gemini-2.5-pro",
    "gemini-2.5-pro-001",
    "gemini-2.5-flash",
    "gemini-2.5-flash-001",


]


def probar_modelos():
    print(f"🚀 [2026] Escaneando modelos modernos en: {settings.PROJECT_ID} ({settings.LOCATION})")
    print("-" * 60)

    try:
        vertexai.init(project=settings.PROJECT_ID, location=settings.LOCATION)
    except Exception as e:
        print(f"❌ Error de inicialización: {e}")
        return

    modelo_ganador = None

    for nombre_modelo in CANDIDATOS_2026:
        print(f"👉 Probando: {nombre_modelo.ljust(30)} ... ", end="")
        try:
            model = GenerativeModel(nombre_modelo)
            # Prueba de fuego: Generar un token
            response = model.generate_content("Ping")
            if response:
                print("✅ ¡ACTIVO!")
                modelo_ganador = nombre_modelo
                break
        except Exception as e:
            error_str = str(e).lower()
            if "404" in error_str or "not found" in error_str:
                print("❌ 404 (No existe/Nombre incorrecto)")
            elif "403" in error_str or "permission" in error_str:
                print("⛔ 403 (Sin permiso/API apagada)")
            else:
                # A veces da error de cuota (429), lo cual significa que EL MODELO EXISTE
                if "429" in error_str or "quota" in error_str:
                    print("✅ ¡ACTIVO! (Pero sin cuota ahora)")
                    modelo_ganador = nombre_modelo
                    break
                print(f"⚠️ Error: {str(e)[:40]}...")

    print("-" * 60)
    if modelo_ganador:
        print(f"🎉 ÉXITO. Actualiza tu .env con:")
        print(f"VERTEX_MODEL_NAME={modelo_ganador}")
    else:
        print("❌ Ninguno funcionó. Posibles causas:")
        print("1. Tu región (us-central1/us-east1) no tiene estos modelos desplegados aún.")
        print("2. Necesitas ir al 'Model Garden' en la consola y hacer clic en 'Habilitar' para Gemini 3.")


if __name__ == "__main__":
    probar_modelos()