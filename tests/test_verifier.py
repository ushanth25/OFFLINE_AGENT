from agents.verifier import OutputVerifier

def test_verifier_pass():
    res = OutputVerifier.verify("Approval_Note.docx", task_type="document_analysis", rag_sources=[{"source": "sop.pdf"}])
    assert res["status"] == "passed"
    assert "checks" in res

def test_verifier_fail():
    res = OutputVerifier.verify("Non_Existent_File.docx")
    assert res["status"] == "failed"
    assert "error" in res
