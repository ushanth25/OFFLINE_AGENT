from tools.document_tools import DocumentTools

def test_pptx_generation():
    p = DocumentTools.generate_pptx(
        task_id="TASK-PPTX-TEST",
        title="INSPECTION PRESENTATION"
    )
    assert p.exists()
    assert p.stat().st_size > 1000
