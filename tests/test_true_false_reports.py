"""True and false information must not get the same answer."""
from pathlib import Path

import pytest
from agents.decision_engine import DecisionEngine
from agents.vision_agent import VisionAgent
from llm.local_llm import LocalLLM
from llm.ollama_client import OllamaClient

ROOT = Path(__file__).resolve().parent.parent
RULES = [{"text": "Acceptance limits for turbine pressure, vibration, crazing, crack, leak, pit, scratch, inclusion and scale. Rejected above.",
          "source": "inspection_sop.txt", "document_type": "SOP", "relevance_score": 0.9, "content_class": "APPROVAL_CRITERIA"}]
OK = "Operating pressure 4.2 Bar. Vibration 2.1 mm/s. "
CLEAN = OK + "No cracks. No leaks. "


def decide(document="", photo="", prompt="Prepare an approval recommendation."):
    return DecisionEngine.evaluate("T", photo, document, RULES, prompt)


@pytest.mark.parametrize("expected, report", [
    ("APPROVED", CLEAN),
    ("APPROVED", "Operating Pressure = 4.2 Bar\nTurbine Vibration = 2.1 mm/s\nCrack = NO\nLeak = NO"),
    ("APPROVED", OK + "No wear, cracks, or leaks were found."),
    ("APPROVED", OK + "Cracks were not detected and there is zero fluid\nleak."),
    ("APPROVED", "Pressure 4.2 Bar (limit 5.0 Bar). Vibration 2.1 mm/s. The SOP limit is 9 mm/s. Crack-free. Leak test passed."),
    ("APPROVED", CLEAN + "Superficial scratch, depth 0.03 mm."),
    ("REJECT", "Vibration Level: 7.5 mm/s RMS. Pressure 4.2 Bar. No cracks. No leaks."),
    ("REJECT", "Operating pressure was measured at 6.3 Bar. Vibration 2 mm/s. No cracks. No leaks."),
    ("REJECT", "Pressure: 80 psi. Vibration: 2.0 mm/s. No cracks. No leaks."),
    ("REJECT", "Pressure: 7,5 Bar. Vibration: 2.0 mm/s. No cracks. No leaks."),
    ("REJECT", CLEAN + "At 14:00 the pressure reached 6.1 Bar."),
    ("REJECT", OK + "No leaks. Surface cracks were found on the blade."),
    ("REJECT", OK + "No cracks, but an active leak at the seal."),
    ("REJECT", OK + "No cracks and a leak at the seal."),
    ("REJECT", OK + "No corrosion, crack visible on blade. No leaks."),
    ("REJECT", OK + "Surface cracks\nNo leaks"),
    ("REJECT", OK + "No cracks. Leak test failed."),
    ("REJECT", "Maximum pit depth 0.45 mm on housing."),
    ("MANUAL_REVIEW", CLEAN + "Scratch, depth 0.15 mm."),
    ("MANUAL_REVIEW", CLEAN + "The last reading exceeded the limit."),
    ("MANUAL_REVIEW", "Pressure 1.0 Bar. Vibration 2.1 mm/s. No cracks. No leaks."),
    ("MANUAL_REVIEW", "Operating pressure 4.2 Bar."),
    ("MANUAL_REVIEW", OK + "No leaks."),
    ("MANUAL_REVIEW", "Hello world"),
    ("MANUAL_REVIEW", "The moon is made of cheese and the pump is a banana."),
])
def test_report_decisions(expected, report):
    result = decide(report)
    assert result["decision"] == expected, result["reason"]


def test_typed_claims_differ_but_are_never_approved():
    assert decide(prompt="The pressure is 9 Bar.")["decision"] == "REJECT"
    assert decide(prompt="Check the pump for cracks and leaks.")["decision"] == "INSUFFICIENT_EVIDENCE"
    assert decide(prompt=CLEAN)["decision"] == "INSUFFICIENT_EVIDENCE"


def test_photos_get_different_findings():
    images = ROOT / "demo_inputs" / "images"
    crazing = VisionAgent._classify(images / "crazing_sample.jpg")
    scratches = VisionAgent._classify(ROOT / "test_data" / "neu_surface_defects" / "scratches" / "scratches_241.jpg")
    unknown = VisionAgent._classify(images / "inspection_photo.jpg")
    assert "crazing" in crazing and "scratches" in scratches
    assert DecisionEngine.PHOTO_NOT_ASSESSED in unknown
    assert decide(photo=crazing)["decision"] == "REJECT"
    assert decide(photo=scratches)["decision"] == "MANUAL_REVIEW"
    assert decide(CLEAN, unknown)["decision"] == "MANUAL_REVIEW"


def test_ai_generated_photos_are_not_trusted():
    for photo in sorted((ROOT / "test_data" / "normal_reference").glob("*.png")):
        assert DecisionEngine.PHOTO_NOT_ASSESSED in VisionAgent._classify(photo)


def test_clean_photo_needs_a_good_report_too():
    clean = f"{DecisionEngine.PHOTO_CLEAN}: the surface matches real clean steel."
    assert decide(CLEAN, clean)["decision"] == "APPROVED"
    assert decide(photo=clean)["decision"] == "MANUAL_REVIEW"


def test_written_note_repeats_the_decision(monkeypatch):
    monkeypatch.setattr(OllamaClient, "is_healthy", lambda *a, **k: False)
    note = LocalLLM.generate("p", document_text=CLEAN, decision="APPROVED", reason="All within limits.")
    assert "RECOMMENDATION:\nAPPROVED" in note and "REJECTED" not in note


def test_math_report_judges_pit_depth_not_corrosion_rate():
    from agents.math_engineering_agent import MathEngineeringAgent
    question = "Initial thickness: 10 mm\nRemaining thickness: 8.5 mm\nExposure time: 5 years\nPit depths:\n{} mm\n{} mm"
    deep = MathEngineeringAgent().execute("TASK-TEST-PIT", question.format(0.8, 1.5))
    shallow = MathEngineeringAgent().execute("TASK-TEST-PIT", question.format(0.1, 0.2))
    assert "EXCEEDS THE LIMIT" in deep["engineering_interpretation"]
    assert "WITHIN THE LIMIT" in shallow["engineering_interpretation"]
