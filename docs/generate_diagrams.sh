#!/bin/bash
set -e

# Create directories
mkdir -p docs/source/_static

# Generate ER Diagram
echo "Generating ER Diagram..."
python3 -c "
import sys
import os
sys.path.append(os.path.join(os.getcwd(), 'docs', 'source'))
from models_for_er import Base
from eralchemy2 import render_er
render_er(Base, 'docs/source/_static/er_diagram.png')
"
echo "ER Diagram generated at docs/source/_static/er_diagram.png"

# Generate UML Class Diagrams
echo "Generating UML Class Diagrams..."
pyreverse -o png -p ProjectName src/ ingestion_service.py export_financials.py link_store.py Agente_SQL_Especialista.py
mv classes_ProjectName.png docs/source/_static/
mv packages_ProjectName.png docs/source/_static/
echo "UML Class Diagrams generated at docs/source/_static/"

# Generate System Architecture Diagram
echo "Generating System Architecture Diagram..."
python3 docs/source/architecture.py
mv architecture.png docs/source/_static/
echo "System Architecture Diagram generated at docs/source/_static/architecture.png"

echo "All diagrams generated successfully!"
