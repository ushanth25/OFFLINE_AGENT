import sys
from pathlib import Path

def setup_ocr():
    print("======================================================================")
    print("       SOVEREIGN AI WORKBENCH - EASYOCR MODEL PREPARATION            ")
    print("======================================================================")
    easyocr_model_dir = Path.home() / ".EasyOCR" / "model"
    easyocr_model_dir.mkdir(parents=True, exist_ok=True)
    
    pth_files = list(easyocr_model_dir.glob("*.pth"))
    if pth_files:
        print(f"[INFO] EasyOCR model files already present in {easyocr_model_dir}:")
        for f in pth_files:
            print(f"  - {f.name} ({round(f.stat().st_size / (1024*1024), 1)} MB)")
        print("\n[SUCCESS] EasyOCR models are READY for 100% offline execution.")
        return True

    print("[INFO] Downloading EasyOCR detection and recognition models...")
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    
    try:
        import easyocr
        # Initialize easyocr with download_enabled=True and verbose=False to avoid console encoding issues
        reader = easyocr.Reader(['en'], gpu=False, download_enabled=True, verbose=False)
        pth_files = list(easyocr_model_dir.glob("*.pth"))
        print("\n[SUCCESS] EasyOCR models downloaded successfully to ~/.EasyOCR/model:")
        for f in pth_files:
            print(f"  - {f.name} ({round(f.stat().st_size / (1024*1024), 1)} MB)")
        print("\n[INFO] Models are cached locally. Workbench will operate 100% offline.")
        return True
    except Exception as e:
        print(f"\n[ERROR] EasyOCR model initialization failed: {e}")
        print("[ACTION REQUIRED] Ensure Internet connection is active and run 'pip install easyocr'.")
        return False

if __name__ == "__main__":
    setup_ocr()
