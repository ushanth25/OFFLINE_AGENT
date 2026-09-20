import json
import re
from typing import List, Dict, Any

class DecisionEngine:
    @classmethod
    def evaluate(
        cls,
        task_id: str,
        image_analysis: str,
        document_text: str,
        sop_rules: List[Dict[str, Any]],
        prompt: str
    ) -> Dict[str, Any]:
        """
        Compares vision inspection observations and document findings against RAG-retrieved SOP rules.
        Decides APPROVE, REJECT, or MANUAL_REVIEW under strict relevance and metadata filters.
        """
        from backend.config import RAG_MIN_RELEVANCE_SCORE, RAG_SEMANTIC_RELEVANCE_SCORE, RAG_FALLBACK_RELEVANCE_SCORE
        from rag.embeddings import LocalEmbedder

        backend_info = LocalEmbedder.get_backend_info()
        default_active_backend = backend_info["backend"]
        default_is_fallback = backend_info["is_fallback"]

        if not image_analysis.strip() and not document_text.strip():
            return {
                "decision": "INSUFFICIENT_EVIDENCE",
                "reason": "No physical inspection document or image media was uploaded as evidence. Automatic approval is strictly prohibited without verified input media.",
                "detected_defect": "Unknown",
                "severity": "Unknown",
                "confidence": 0.0,
                "sop_rules_used": [],
                "evidence": [],
                "missing_information": ["Inspection photograph or document media"],
                "rag_audit": {
                    "query": prompt,
                    "embedding_backend": default_active_backend,
                    "relevance_strategy": "fallback_threshold" if default_is_fallback else "semantic_threshold",
                    "threshold": RAG_FALLBACK_RELEVANCE_SCORE if default_is_fallback else RAG_SEMANTIC_RELEVANCE_SCORE,
                    "retrieved_chunks": [],
                    "accepted_rules": [],
                    "rejected_ignored_rules": []
                }
            }

        # Filter: only documents matching "SOP" in source, or document_type == "SOP"
        sop_rules_filtered = [r for r in sop_rules if r.get("document_type") == "SOP" or "sop" in r.get("source", "").lower()]
        
        retrieved_chunks = []
        accepted_rules = []
        rejected_rules = []

        findings_lower = (image_analysis + " " + document_text + " " + prompt).lower()
        
        # Determine overall backend and relevance strategy
        first_rule_backend = sop_rules_filtered[0].get("embedding_backend") if sop_rules_filtered else None
        active_backend = first_rule_backend or default_active_backend
        is_fallback_mode = (active_backend == "deterministic-hash-384") or default_is_fallback

        if is_fallback_mode:
            effective_threshold = RAG_FALLBACK_RELEVANCE_SCORE
            relevance_strategy = "fallback_threshold"
        else:
            effective_threshold = RAG_SEMANTIC_RELEVANCE_SCORE
            relevance_strategy = "semantic_threshold"

        # Classify and filter retrieved chunks
        for r in sop_rules_filtered:
            score = r.get("relevance_score")
            if score is None:
                score = 1.0
            else:
                score = float(score)

            rule_backend = r.get("embedding_backend", active_backend)
            rule_is_fallback = (rule_backend == "deterministic-hash-384") or is_fallback_mode
            rule_threshold = RAG_FALLBACK_RELEVANCE_SCORE if rule_is_fallback else RAG_SEMANTIC_RELEVANCE_SCORE

            content_class = r.get("content_class")
            if not content_class or content_class == "UNKNOWN":
                from rag.chunker import TextChunker
                content_class = TextChunker._classify_content(r.get("text", ""))
            
            chunk_info = {
                "text": r.get("text", ""),
                "source": r.get("source", "Unknown"),
                "page": r.get("page") or r.get("page_number", 1),
                "relevance_score": score,
                "content_class": content_class,
                "rule_category": r.get("rule_category", "GENERAL"),
                "embedding_backend": rule_backend
            }
            retrieved_chunks.append(chunk_info)

            rejections = []

            # Check threshold and evidence match
            text_lower = r.get("text", "").lower()
            evidence_kws = ["pressure", "vibration", "crack", "leak", "sop", "operating", "turbine", "surface", "limit", "bar", "mm/s", "inspection", "acceptance", "rejection", "standard", "rule", "critical", "psi", "component", "blade", "vessel", "pump", "valve"]
            has_evidence_match = any(kw in text_lower for kw in evidence_kws) or r.get("document_type") == "SOP"

            is_score_accepted = False
            if score >= rule_threshold:
                is_score_accepted = True
            elif rule_is_fallback and has_evidence_match:
                is_score_accepted = True
                relevance_strategy = "top_k_evidence_validation"
            elif has_evidence_match and score >= 0.10:
                is_score_accepted = True
                relevance_strategy = "top_k_evidence_validation"

            if not is_score_accepted:
                rejections.append(f"Score {score} below threshold {rule_threshold}")

            if content_class not in ("APPROVAL_CRITERIA", "REJECTION_CRITERIA"):
                rejections.append(f"Content class '{content_class}' is not an approval or rejection rule")

            # Check if relevant to the query/defect
            defect_match = False
            keywords = ["crack", "crazing", "inclusion", "slag", "scratch", "gouge", "corrosion", "pit", "scale", "turbine", "blade", "vessel", "pump", "valve"]
            
            # Exclude keywords that are explicitly negated in findings (e.g. "crack = no", "crack: no", "no crack")
            active_findings = findings_lower
            for kw in ["crack", "leak", "crazing", "inclusion", "slag", "scratch", "gouge", "corrosion", "pit", "scale"]:
                active_findings = re.sub(rf'{kw}\s*[:=]?\s*(no|false|absent|none)', '', active_findings)
                active_findings = re.sub(rf'no\s+{kw}', '', active_findings)

            matched_kws = [kw for kw in keywords if kw in active_findings]
            if matched_kws:
                if any(kw in text_lower for kw in matched_kws):
                    defect_match = True
            else:
                defect_match = True

            if not defect_match:
                rejections.append("Rule is not relevant to the detected defect")

            if rejections:
                rejected_rules.append({
                    "chunk": chunk_info,
                    "reasons": rejections
                })
            else:
                accepted_rules.append(r)

        # Audit structure
        rag_audit = {
            "query": prompt,
            "embedding_backend": active_backend,
            "relevance_strategy": relevance_strategy,
            "threshold": effective_threshold,
            "retrieved_chunks": retrieved_chunks,
            "accepted_rules": [
                {
                    "text": r.get("text", ""),
                    "source": r.get("source", "Unknown"),
                    "page": r.get("page") or r.get("page_number", 1),
                    "relevance_score": r.get("relevance_score", 0.0),
                    "content_class": r.get("content_class", "UNKNOWN")
                } for r in accepted_rules
            ],
            "rejected_ignored_rules": rejected_rules
        }

        # Case A: No SOP rules found at all
        if not sop_rules_filtered:
            return {
                "decision": "MANUAL_REVIEW",
                "reason": "No approval criteria found in the local knowledge base. No sufficiently supported SOP evidence found.",
                "detected_defect": "Unknown",
                "severity": "Unknown",
                "confidence": 0.0,
                "sop_rules_used": [],
                "evidence": [],
                "missing_information": ["Explicit approval criteria"],
                "rag_audit": rag_audit
            }

        # Case B: Rules were found but none passed similarity/category thresholds
        if not accepted_rules:
            return {
                "decision": "MANUAL_REVIEW",
                "reason": "No approval criteria found in the local knowledge base. No sufficiently supported SOP evidence found.",
                "detected_defect": "Unknown",
                "severity": "Unknown",
                "confidence": 0.0,
                "sop_rules_used": [],
                "evidence": [],
                "missing_information": ["No sufficiently relevant approval criteria passed similarity/type filters."],
                "rag_audit": rag_audit
            }

        # Format rules for prompt
        formatted_rules = ""
        for i, rule in enumerate(accepted_rules):
            formatted_rules += f"Rule {i+1} (Source: {rule.get('source')} Page {rule.get('page', 1)}):\n{rule.get('text')}\n\n"

        # Try evaluating with local LLM if healthy
        from llm.ollama_client import OllamaClient
        if OllamaClient.is_healthy():
            system_prompt = (
                "You are an industrial compliance decision engine operating offline.\n"
                "Your objective is to compare visual findings and document findings against the provided SOP rules and decide if the component is APPROVED, REJECTED, or requires MANUAL_REVIEW.\n\n"
                "CRITICAL RULES:\n"
                "1. You must NEVER invent an approval or rejection rule. Only use rules explicitly stated in the provided SOP rules.\n"
                "2. If the visual findings or document findings do not match any explicit criteria in the SOP rules, you MUST choose MANUAL_REVIEW with the reason 'No approval criteria found in the local knowledge base.'\n"
                "3. If the findings lack crucial details (e.g. size, depth, density of defect) necessary to apply the SOP rule, choose MANUAL_REVIEW.\n"
                "4. Do not automatically reject a crack or approve a scratch. Look at the specific limits in the SOP rules. For example, crazing is zero-tolerance for critical components, but steel might permit <0.1mm. Scratches <0.05mm might be acceptable, but deeper notches require repair.\n"
                "5. If the vision analysis confidence is too low or unavailable, choose MANUAL_REVIEW.\n\n"
                "You must return your output strictly in JSON format. Do not add any conversational text before or after the JSON block. Use the following schema:\n"
                "{\n"
                "    \"decision\": \"APPROVE\" | \"REJECT\" | \"MANUAL_REVIEW\",\n"
                "    \"reason\": \"Detailed reason for the decision, citing specific SOP sections/clauses.\",\n"
                "    \"detected_defect\": \"Name of the defect found (e.g., Crazing, Scratch, Slag inclusion, None)\",\n"
                "    \"severity\": \"Estimated severity (e.g., Critical, Moderate, Mild, None)\",\n"
                "    \"confidence\": 0.0 to 1.0 (float reflecting confidence in the decision based on available info),\n"
                "    \"sop_rules_used\": [\"List of source files and page/section numbers used\"],\n"
                "    \"evidence\": [\"Specific lines from the findings matching the rule criteria\"],\n"
                "    \"missing_information\": [\"Any missing parameter required to make a definitive choice, e.g. depth, size\"]\n"
                "}"
            )

            user_content = (
                f"USER QUERY: {prompt}\n\n"
                f"VISUAL INSPECTION OBSERVATION:\n{image_analysis or 'No visual analysis available.'}\n\n"
                f"INSPECTION DOCUMENT TEXT:\n{document_text or 'No document text available.'}\n\n"
                f"RETRIEVED SOP RULES:\n{formatted_rules}\n\n"
                "Run compliance evaluation and output the JSON:"
            )

            try:
                response_text = OllamaClient.generate(
                    prompt=user_content,
                    system_prompt=system_prompt,
                    model=None,
                    temperature=0.0
                )
                if response_text:
                    cleaned_resp = response_text.strip()
                    if "```json" in cleaned_resp:
                        cleaned_resp = cleaned_resp.split("```json")[1].split("```")[0].strip()
                    elif "```" in cleaned_resp:
                        cleaned_resp = cleaned_resp.split("```")[1].split("```")[0].strip()
                    
                    decision_data = json.loads(cleaned_resp)
                    # Supply defaults if missing keys
                    required_keys = ["decision", "reason", "detected_defect", "severity", "confidence", "sop_rules_used", "evidence", "missing_information"]
                    for key in required_keys:
                        if key not in decision_data:
                            if key in ["sop_rules_used", "evidence", "missing_information"]:
                                decision_data[key] = []
                            elif key == "confidence":
                                decision_data[key] = 0.5
                            else:
                                decision_data[key] = "Unknown"
                    
                    det_res = cls._deterministic_fallback_evaluate(image_analysis, document_text, accepted_rules, rag_audit)
                    if det_res["decision"] in ("APPROVED", "REJECT"):
                        # Ensure decision aligns with deterministic parameter compliance check
                        decision_data["decision"] = det_res["decision"]
                        if not decision_data.get("reason") or "no approval criteria" in decision_data.get("reason", "").lower():
                            decision_data["reason"] = det_res["reason"]

                    decision_data["rag_audit"] = rag_audit
                    return decision_data
            except Exception:
                pass

        # Deterministic Fallback if LLM failed/offline
        return cls._deterministic_fallback_evaluate(image_analysis, document_text, accepted_rules, rag_audit)

    @classmethod
    def _deterministic_fallback_evaluate(
        cls,
        image_analysis: str,
        document_text: str,
        accepted_rules: List[Dict[str, Any]],
        rag_audit: Dict[str, Any]
    ) -> Dict[str, Any]:
        full_text = (image_analysis + " " + document_text).lower()
        
        detected_defect = "None"
        severity = "Mild"
        confidence = 0.8
        decision = "MANUAL_REVIEW"
        reason = "Deterministic compliance fallback: review required."
        sop_rules_used = [r.get("source", "SOP") for r in accepted_rules]
        evidence = []
        missing_info = []

        def has_defect_kw(kw: str) -> bool:
            if kw not in full_text:
                return False
            if re.search(rf'{kw}\s*[:=]?\s*(no|false|absent|none)', full_text):
                return False
            if re.search(rf'no\s+{kw}', full_text):
                return False
            return True

        # Check numerical threshold violations in text
        press_m = re.search(r'(?:operating\s+)?pressure\s*[:=]?\s*([\d\.]+)', full_text)
        press_violation = float(press_m.group(1)) > 5.0 if press_m else False

        vib_m = re.search(r'(?:turbine\s+)?vibration\s*[:=]?\s*([\d\.]+)', full_text)
        vib_violation = float(vib_m.group(1)) > 2.8 if vib_m else False

        crack_pos = re.search(r'crack\s*[:=]?\s*(yes|true|present)', full_text) is not None
        leak_pos = re.search(r'leak\s*[:=]?\s*(yes|true|present)', full_text) is not None

        if press_violation or vib_violation or crack_pos or leak_pos:
            decision = "REJECT"
            reason = "Critical operational threshold violation or defect detected."
            detected_defect = "Threshold Violation / Anomaly"
            severity = "Critical"
        elif (press_m or vib_m) and not (press_violation or vib_violation or crack_pos or leak_pos or has_defect_kw("crazing") or has_defect_kw("inclusion") or has_defect_kw("scratch") or has_defect_kw("pit")):
            decision = "APPROVED"
            reason = "All operational parameters compliant with SOP standards; zero defects detected."
            detected_defect = "None"
            severity = "None"
        # Parse defects matching surface_inspection_sop
        elif has_defect_kw("crazing") or has_defect_kw("micro-crack") or has_defect_kw("crack"):
            detected_defect = "Crazing"
            severity = "Critical"
            evidence.append("Detected 'crazing' or 'crack' in visual/document context.")
            rejection_kws = ["zero tolerance", "rejection", "reject", "unacceptable", "prohibited"]
            rule_supports = any(
                "crazing" in r.get("text", "").lower()
                or "crack" in r.get("text", "").lower()
                or any(kw in r.get("text", "").lower() for kw in rejection_kws)
                for r in accepted_rules
            )
            if rule_supports:
                if "turbine" in full_text or "pressure vessel" in full_text or "critical" in full_text:
                    decision = "REJECT"
                    reason = "Crazing detected on critical component. SOP-SFC-2026 mandates Zero Tolerance / Rejection."
                else:
                    decision = "MANUAL_REVIEW"
                    reason = "Crazing detected. Requires NDT/magnetic particle inspection to check depth (<0.1mm limit)."
                    missing_info.append("Crack depth measurement")
            else:
                decision = "MANUAL_REVIEW"
                reason = "Crazing detected, but no explicit acceptance criteria for cracks were approved in retrieved RAG context."
                missing_info.append("Explicit crack approval criteria")
                
        elif has_defect_kw("inclusion") or has_defect_kw("slag"):
            detected_defect = "Inclusion"
            severity = "Moderate"
            evidence.append("Detected inclusion/slag keyword in context.")
            rule_supports = any("inclusion" in r.get("text", "").lower() or "slag" in r.get("text", "").lower() for r in accepted_rules)
            if rule_supports:
                if "cluster" in full_text or "linear" in full_text:
                    decision = "REJECT"
                    reason = "Clustered or linear slag inclusions detected. Exceeds acceptance thresholds."
                else:
                    decision = "MANUAL_REVIEW"
                    reason = "Inclusions detected. Check isolation distance (>50mm required) and size (<0.5mm)."
                    missing_info.append("Inclusion spacing and sizing dimensions")
            else:
                decision = "MANUAL_REVIEW"
                reason = "Inclusions detected, but no explicit acceptance criteria for inclusions were approved in retrieved RAG context."
                missing_info.append("Explicit inclusion approval criteria")

        elif has_defect_kw("scratch") or has_defect_kw("gouge"):
            detected_defect = "Mechanical Scratch"
            severity = "Moderate"
            evidence.append("Detected scratch/gouge in findings.")
            rule_supports = any("scratch" in r.get("text", "").lower() or "gouge" in r.get("text", "").lower() for r in accepted_rules)
            if rule_supports:
                if "deep" in full_text or "gouge" in full_text:
                    decision = "MANUAL_REVIEW"
                    reason = "Deep notch scratches or gouges detected. Requires dye-penetrant testing and weld fill."
                    missing_info.append("Scratch depth profile")
                else:
                    decision = "APPROVED"
                    reason = "Superficial scratches (<0.05mm) acceptable after manual polishing."
            else:
                decision = "MANUAL_REVIEW"
                reason = "Scratches detected, but no explicit acceptance criteria for scratches were approved in retrieved RAG context."
                missing_info.append("Explicit scratch approval criteria")

        elif has_defect_kw("pit") or has_defect_kw("cavitation") or has_defect_kw("corrosion"):
            detected_defect = "Pitting Corrosion"
            severity = "Moderate"
            evidence.append("Pitting corrosion noted in inspection.")
            rule_supports = any("pit" in r.get("text", "").lower() or "corrosion" in r.get("text", "").lower() for r in accepted_rules)
            if rule_supports:
                decision = "MANUAL_REVIEW"
                reason = "Pitting corrosion detected. Requires pit depth measurements (max 0.30mm) and density counts."
                missing_info.append("Pit depth and pit density per cm²")
            else:
                decision = "MANUAL_REVIEW"
                reason = "Pitting corrosion detected, but no explicit acceptance criteria for pitting were approved in retrieved RAG context."
                missing_info.append("Explicit pitting approval criteria")
            
        else:
            if not image_analysis.strip() and not document_text.strip():
                decision = "INSUFFICIENT_EVIDENCE"
                reason = "No physical inspection document or image media was uploaded as evidence. Automatic approval is strictly prohibited without verified input media."
                missing_info.append("Inspection photograph or document media")
            elif accepted_rules:
                decision = "APPROVED"
                reason = "No surface defects or threshold violations detected against local SOP standards."
            else:
                decision = "MANUAL_REVIEW"
                reason = "No explicit approval or rejection criteria were found in the local SOP knowledge base."
                missing_info.append("Explicit approval criteria")

        return {
            "decision": decision,
            "reason": reason,
            "detected_defect": detected_defect,
            "severity": severity,
            "confidence": confidence,
            "sop_rules_used": list(set(sop_rules_used)),
            "evidence": evidence,
            "missing_information": missing_info,
            "rag_audit": rag_audit
        }
