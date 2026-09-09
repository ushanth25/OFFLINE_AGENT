from tools.document_tools import DocumentTools

def test_docx_generation():
    p = DocumentTools.generate_docx(
        task_id="TASK-DOCX-TEST",
        title="INSPECTION NOTE",
        subject="Test Subject",
        findings=["Finding 1: Normal wear"],
        sop_requirements=["SOP-1: Compliant"],
        analysis="Analysis completed",
        recommendation="APPROVED"
    )
    assert p.exists()
    assert p.stat().st_size > 1000
