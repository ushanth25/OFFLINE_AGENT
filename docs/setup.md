# Setup & Installation Guide

## Hardware Prerequisites
- **CPU**: 4+ Cores (Intel / AMD)
- **RAM**: 8GB+ (16GB recommended)
- **GPU**: Optional (CUDA supported for accelerated embedding and OCR)
- **Disk Space**: 5GB free space

## Environment Setup

1. Clone or copy `SIH26117` project directory:
   ```bash
   cd SIH26117
   ```

2. Create virtual environment (optional but recommended):
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   ```

3. Install required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

4. Populate SOP documents and run knowledge base ingestion:
   ```bash
   python scripts/seed_demo.py
   ```

5. Launch local server:
   ```bash
   python backend/main.py
   ```
