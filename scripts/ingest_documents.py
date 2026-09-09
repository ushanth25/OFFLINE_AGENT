import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rag.ingestion import DocumentIngestionPipeline

def main():
    print("=== Sovereign AI Workbench - Knowledge Base Ingestion ===")
    pipeline = DocumentIngestionPipeline()
    result = pipeline.ingest_directory()
    print(f"Ingestion complete!")
    print(f"Files Processed: {result['processed_files']}")
    print(f"Total Chunks Embedded: {result['total_chunks']}")

if __name__ == "__main__":
    main()
