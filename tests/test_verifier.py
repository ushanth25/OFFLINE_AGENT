from agents.verifier import OutputVerifier
from tools.document_tools import DocumentTools

def test_verifier_pass():
    DocumentTools.generate_docx(
        task_id="TASK-TEST-VERIFY", title="NOTE", subject="S", background="B", findings=["F"], sop_requirements=["R"],
        analysis="A", recommendation="APPROVED", supporting_sources=["sop.pdf"], verification_status="PENDING"
    )
    res = OutputVerifier.verify("TASK-TEST-VERIFY/Approval_Note.docx", task_type="document_analysis", rag_sources=[{"source": "sop.pdf"}])
    assert res["status"] == "passed"
    assert "checks" in res

def test_verifier_fail():
    res = OutputVerifier.verify("Non_Existent_File.docx")
    assert res["status"] == "failed"
    assert "error" in res
