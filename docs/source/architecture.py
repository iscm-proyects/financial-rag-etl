from diagrams import Diagram, Cluster
from diagrams.programming.language import Python
from diagrams.onprem.database import PostgreSQL
from diagrams.gcp.storage import Storage
from diagrams.gcp.ml import AIPlatform
from diagrams.onprem.client import User

with Diagram("System Architecture", show=False, filename="architecture", outformat="png"):
    user = User("User")

    with Cluster("Ingestion Service"):
        ingestion = Python("Ingestion Service")
        financial_export = Python("Financial Export")

    with Cluster("Data Storage"):
        db = PostgreSQL("PostgreSQL (RAG & BBRR_EEFF)")
        gcs = Storage("Cloud Storage")

    with Cluster("AI & Search"):
        vertex = AIPlatform("Vertex AI / Discovery Engine")

    # Ingestion flow
    ingestion >> db
    ingestion >> gcs
    ingestion >> vertex # Manifest upload

    # Export flow
    financial_export >> db
    financial_export >> gcs

    # User interaction
    user >> vertex
