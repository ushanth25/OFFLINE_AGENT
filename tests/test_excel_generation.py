from tools.document_tools import DocumentTools

def test_xlsx_generation():
    p = DocumentTools.generate_xlsx(
        task_id="TASK-XLSX-TEST",
        title="INSPECTION DATA"
    )
    assert p.exists()
    assert p.stat().st_size > 1000
