import re
from typing import List, Dict, Any, Optional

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

        findings_text = f"{image_analysis}\n{document_text}"
        if not findings_text.strip():
            # Typed values can be rejected, but never approved without an uploaded report or photo
            findings_text = "\n".join(
                t for t in cls._sentences(prompt)
                if not re.search(r'\?|\b(?:check|inspect|look|examine|analy[sz]e|identify|detect|evaluate|assess|determine|whether)\b', t, re.I)
            )
            typed = cls._deterministic_evaluate(findings_text, sop_rules, {})
            if typed["decision"] != "REJECT":
                typed["decision"] = "INSUFFICIENT_EVIDENCE"
                typed["reason"] = (
                    "No inspection report or photo was uploaded, so nothing can be approved. From the typed text: " + typed["reason"]
                )
            else:
                typed["reason"] = "Based on typed values only, no report uploaded. " + typed["reason"]
            typed["rag_audit"] = {
                "query": prompt,
                "embedding_backend": default_active_backend,
                "relevance_strategy": "typed_values_only",
                "threshold": RAG_FALLBACK_RELEVANCE_SCORE if default_is_fallback else RAG_SEMANTIC_RELEVANCE_SCORE,
                "retrieved_chunks": [],
                "accepted_rules": [],
                "rejected_ignored_rules": []
            }
            return typed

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
            rule_is_fallback = rule_backend == "deterministic-hash-384"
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
                "sop_rules_used": [],
                "evidence": [],
                "missing_information": ["No sufficiently relevant approval criteria passed similarity/type filters."],
                "rag_audit": rag_audit
            }

        # The verdict comes only from explicit rules; the LLM explains it later and cannot change it
        return cls._deterministic_evaluate(findings_text, accepted_rules, rag_audit)

    @classmethod
    def _deterministic_evaluate(
        cls,
        findings_text: str,
        accepted_rules: List[Dict[str, Any]],
        rag_audit: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Every check must pass explicitly before approval; silence or unreadable input is never approval."""
        violations, unresolved, missing, evidence, defects = [], [], [], [], []

        # shortcut: limits mirror inspection_sop.txt and surface_inspection_sop.txt, update here when those SOPs change
        pressure = cls._max_reading(findings_text, "pressure", cls.PRESSURE_UNITS)
        vibration = cls._max_reading(findings_text, "vibration", cls.VIBRATION_UNITS)
        crack = cls._status(cls.CRACK, findings_text)
        leak = cls._status(cls.LEAK, findings_text)

        if pressure is None:
            missing.append("Operating pressure")
        else:
            evidence.append(f"Operating pressure {pressure:g} Bar (SOP-INS-2026 limit 3.5 to 5.0 Bar)")
            if pressure > 5.0:
                violations.append(f"operating pressure {pressure:g} Bar is above the 5.0 Bar limit")
            elif pressure < 3.5:
                unresolved.append(f"operating pressure {pressure:g} Bar is below the 3.5 Bar operating range")

        if vibration is None:
            missing.append("Vibration level")
        else:
            evidence.append(f"Vibration {vibration:g} mm/s (SOP-INS-2026 limit 2.8 mm/s)")
            if vibration > 2.8:
                violations.append(f"vibration {vibration:g} mm/s is above the 2.8 mm/s limit")

        if crack is None:
            missing.append("Crack inspection result")
        else:
            evidence.append(f"Cracks / crazing: {crack}")
            if crack == "present":
                defects.append("Crazing / Crack")
                depth = cls._max_in_sentences(cls.CRACK, findings_text, cls.LENGTH_UNITS)
                if depth is not None and depth < 0.1 and re.search(r'non[- ]load', findings_text, re.I):
                    unresolved.append("crazing under 0.1 mm on a non-load-bearing member needs magnetic particle verification")
                else:
                    violations.append("crack or crazing reported, and the SOP has zero tolerance for cracks")

        if leak is None:
            missing.append("Leak inspection result")
        else:
            evidence.append(f"Fluid leak: {leak}")
            if leak == "present":
                defects.append("Fluid Leak")
                violations.append("fluid leak reported, and the SOP has zero tolerance for leaks")

        # Surface defects, SOP-SFC-2026 section 2: (name, pattern, units, accept up to, reject above, what to measure)
        surface_ok = False
        for name, pattern, units, accept, reject, needed in cls.SURFACE_RULES:
            if cls._status(pattern, findings_text) != "present":
                continue
            defects.append(name)
            size = cls._max_in_sentences(pattern, findings_text, units)
            evidence.append(f"{name}: {'size not measured' if size is None else f'measured {size:g}'}")
            if name == "Inclusion" and re.search(r'\bcluster', findings_text, re.I):
                violations.append("clustered inclusions are not acceptable")
            elif size is None:
                unresolved.append(f"{name.lower()} found but not measured")
                missing.append(needed)
            elif reject is not None and size > reject:
                violations.append(f"{name.lower()} measures {size:g}, above the {reject:g} limit")
            elif accept is not None and size <= accept:
                surface_ok = True
            else:
                unresolved.append(f"{name.lower()} measures {size:g} and needs follow-up")
                missing.append(needed)

        density = cls._max_in_sentences(cls.PITTING, findings_text, {r'pits?\s*(?:per|/)\s*(?:sq|cm)': 1.0})
        if density is not None and density > 4:
            violations.append(f"pit density {density:g} per cm² is above the limit of 4")

        if cls._status(r'\b(?:exceed|violat|fail|abnormal)\w*|\bout of (?:range|spec|tolerance)\b', findings_text, skip_quoted_limits=False) == "present":
            unresolved.append("the report mentions a failure or an exceeded limit")
        if cls.PHOTO_CLEAN in findings_text:
            evidence.append("Photo: surface matches clean steel")
        if cls.PHOTO_NOT_ASSESSED in findings_text:
            unresolved.append("the photo classifier is not certain about a photo, so a person must look at it")

        operational = pressure is not None or vibration is not None or leak is not None
        if violations:
            decision, severity = "REJECT", "Critical"
            reason = "Rejected: " + "; ".join(violations) + "."
        elif unresolved:
            decision, severity = "MANUAL_REVIEW", "Undetermined"
            reason = "Needs an engineer: " + "; ".join(unresolved) + "."
        elif operational and not missing:
            decision, severity = "APPROVED", "None"
            reason = "Pressure, vibration, crack and leak results were all found and are all within SOP limits."
        elif not operational and surface_ok and crack == "absent":
            decision, severity, missing = "APPROVED", "Minor", []
            reason = "The measured surface defects are within SOP limits and no cracks were reported."
        elif evidence:
            decision, severity = "MANUAL_REVIEW", "Undetermined"
            reason = "Nothing failed, but the SOP does not allow approval while results are missing: " + ", ".join(missing) + "."
        else:
            decision, severity = "MANUAL_REVIEW", "Unknown"
            reason = "No inspection measurements or defects were recognised in the input, so there is nothing to approve."

        return {
            "decision": decision,
            "reason": reason,
            "detected_defect": ", ".join(defects) or "None",
            "severity": severity,
            "sop_rules_used": sorted({r.get("source", "SOP") for r in accepted_rules}),
            "evidence": evidence,
            "missing_information": missing,
            "rag_audit": rag_audit
        }

    PHOTO_NOT_ASSESSED = "PHOTO NOT ASSESSED"
    PHOTO_CLEAN = "PHOTO CLEAN"
    PRESSURE_UNITS = {r'bar[ag]?\b': 1.0, r'psi[ag]?\b': 0.0689476, r'kpa\b': 0.01, r'mpa\b': 10.0}
    VIBRATION_UNITS = {r'mm/s(?:ec)?\b(?!\s*(?:\^?2|²))': 1.0, r'(?:in/s|ips)\b': 25.4}
    LENGTH_UNITS = {r'mm\b(?!/)': 1.0, r'(?:um|µm|μm|microns?)\b': 0.001}
    CRACK = r'\b(?:micro-?\s?)?(?:crack|fissure|fractur|crazing)\w*'
    LEAK = r'\b(?:leak|seepage)\w*'
    PITTING = r'\b(?:pit|pits|pitting|pitted|cavitation)\b'
    SURFACE_RULES = [
        ("Pitting Corrosion", PITTING, LENGTH_UNITS, 0.30, 0.30, "Pit depth (max 0.30 mm) and density (max 4 per cm²)"),
        ("Corrosion", r'\b(?:corrosion|corroded|rust\w*)\b', LENGTH_UNITS, None, None, "Corrosion depth"),
        ("Inclusion", r'\b(?:inclusions?|slag)\b', LENGTH_UNITS, None, 2.0, "Inclusion size and spacing"),
        ("Surface Patches", r'\bpatch(?:es)?\b', LENGTH_UNITS, 0.5, None, "Patch height variance (max 0.5 mm)"),
        ("Rolled-in Scale", r'\b(?:rolled[- ]in|mill|oxide)[- ]scale\b', {r'%': 1.0}, 3.0, 5.0, "Scale coverage (max 3%)"),
        ("Mechanical Scratch", r'\b(?:scratch|gouge)\w*', LENGTH_UNITS, 0.05, None, "Scratch depth (max 0.05 mm)"),
    ]
    _NUMBER = r'(?<![\d.,])(\d+(?:[.,]\d+)?)'
    _LIMIT_BEFORE = re.compile(
        r'(?:limit|threshold|allowable|permissible|allowed|tolerance|exceed\w*|above|over|below|under|within|than|baseline|rated|design|<=?|>=?|≤|≥)'
        r'\s*(?:pressure|value|is|of|at|for|[:=(])*\s*$', re.I)
    _LIMIT_AFTER = re.compile(r'^\s*(?:max\b|limit|allowable)', re.I)

    @staticmethod
    def _sentences(text: str) -> List[str]:
        # PDF text wraps mid-sentence, so a newline only ends a sentence when a new item starts after it
        parts = re.split(
            r'(?<=[.!?;])\s+|\n\s*\n|\n(?=\s*(?:[-•*]|\d+[.)]\s|[A-Z]))(?!\s*(?:yes|no|none|true|false)\s*(?:\n|$))',
            text, flags=0)
        return [" ".join(p.split()) for p in parts if p and p.strip()]

    @classmethod
    def _readings(cls, text: str, units: Dict[str, float]) -> List[float]:
        values = []
        for unit, factor in units.items():
            for m in re.finditer(cls._NUMBER + r'\s*' + unit, text, re.I):
                if cls._LIMIT_BEFORE.search(text[:m.start()]) or cls._LIMIT_AFTER.search(text[m.end():]):
                    continue
                values.append(cls._to_float(m.group(1)) * factor)
        return values

    @staticmethod
    def _to_float(number: str) -> float:
        return float(number.replace(",", "") if re.fullmatch(r'\d+,\d{3}', number) else number.replace(",", "."))

    @classmethod
    def _max_reading(cls, text: str, label: str, units: Dict[str, float]) -> Optional[float]:
        values = []
        for s in cls._sentences(text):
            values += cls._readings(s, units)
            # A bare "Pressure: 4.2" is taken in the SOP's own unit
            bare = re.finditer(label + r'\s*[:=]?\s*' + cls._NUMBER + r'(?=\s*(?:[,;)]|\.(?!\d)|$))', s, re.I)
            values += [cls._to_float(m.group(1)) for m in bare]
        return round(max(values), 3) if values else None

    @classmethod
    def _max_in_sentences(cls, pattern: str, text: str, units: Dict[str, float]) -> Optional[float]:
        values = [v for s in cls._sentences(text) if re.search(pattern, s, re.I) for v in cls._readings(s, units)]
        return max(values) if values else None

    @classmethod
    def _status(cls, pattern: str, text: str, skip_quoted_limits: bool = True) -> Optional[str]:
        """'present', 'absent', or None when the text does not say. Any 'present' wins."""
        found = [cls._mention(s[:m.start()], s[m.end():], skip_quoted_limits)
                 for s in cls._sentences(text) for m in re.finditer(pattern, s, re.I)]
        return "present" if "present" in found else "absent" if "absent" in found else None

    @staticmethod
    def _mention(before: str, after: str, skip_quoted_limits: bool) -> Optional[str]:
        before, after = before.lower(), after.lower()
        positive = r'\b(?:yes|true|present|found|detected|observed|visible|exceed\w*|over|above|beyond)\b'
        test = re.match(r'^[- ](?:test|inspection|check|detection)\w*(.*)', after)
        if test:
            outcome = test.group(1)
            if re.search(r'\bfail', outcome):
                return "present"
            return "absent" if re.search(r'\b(?:pass|ok\b|negative|clear)', outcome) else None
        if re.match(r'^(?:[- ]?(?:free|proof|tight)\b|(?:\s+\w+){0,2}\s*[:=]\s*(?:no|none|nil|not|absent|false|negative|zero|0)\b'
                    r'|\s*(?:no|none|nil|absent|false)\s*(?:[,.;)]|$)|\s+(?:(?:was|were|is|are|has been|have been)\s+)?(?:not|absent)\b)', after):
            return "absent"
        clause = re.split(r'\b(?:but|however|although|though|except|yet|and (?:a|an|the|there|one|some|\d+))\b|;', before)[-1]
        negators = list(re.finditer(r'\b(?:no|without|zero|nil|neither|nor|free (?:of|from)|absence of)\b|\bnot\b(?! only)(?=\s+(?:\w+\s+){0,2}$)', clause))
        if negators:
            between = clause[negators[-1].end():]
            # "No wear, cracks or leaks" negates the whole list; "No wear, crack on blade" does not
            if "," not in between or re.search(r'\bn?or\b', between) or re.match(r'^(?:,[\w\- ]+)*,?\s+n?or\b', after):
                return "absent"
        # A quoted SOP limit is not a finding
        if skip_quoted_limits and re.search(r'\b(?:limit|tolerance|acceptance|shall|must)\b', before + after) and not re.search(positive, after):
            return None
        return "present"
