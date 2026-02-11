import argparse
import logging
import sys
import os
import ingestion_service

# Configuración de Logs
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)


def configurar_proxies():
    # Tu configuración de proxy existente...
    os.environ["NO_PROXY"] = "172.21.207.28,.grupobisa.net,localhost,127.0.0.1"
    # Ajusta según tu red real si es necesario


def main():
    configurar_proxies()

    parser = argparse.ArgumentParser(description="Financial ETL & RAG Pipeline")
    parser.add_argument('--mode', type=str, required=True, choices=['sql', 'rag'],
                        help='Modo: "sql" (Balances -> BD) o "rag" (Docs -> VectorStore)')

    args = parser.parse_args()

    if args.mode == 'sql':
        logger.info("🚀 Iniciando Pipeline SQL (Financiero)...")
        # Aquí iría la llamada a tu main() anterior
        import main as main_sql  # Importamos tu script anterior si le cambiaste el nombre
        main_sql.main()

    elif args.mode == 'rag':
        logger.info("🤖 Iniciando Pipeline RAG (Documentos No Estructurados)...")
        logger.info("ℹ️ Se excluirán archivos EEFF_ y BG_ ya procesados.")

        count = ingestion_service.run_ingestion()
        print(f"\n🏁 Proceso RAG finalizado. Documentos indexados/actualizados: {count}")


if __name__ == "__main__":
    main()