"""Configuración pytest compartida."""
import sys
from pathlib import Path

# Asegurar que src/ esté en path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))