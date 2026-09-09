from pathlib import Path
from typing import List, Dict, Any

class TextChunker:
    @staticmethod
    def chunk_parsed_pages(pages: List[Dict[str, Any]], chunk_size: int = 400, overlap: int = 50) -> List[Dict[str, Any]]:
        """
        Splits text into chunks while retaining source filename and page numbers.
        Adds metadata fields: document_type, document_name, page_number, section, rule_category, and content_class.
        """
        chunks = []
        for page_data in pages:
            text = page_data.get("text", "")
            source = page_data.get("source", "unknown")
            page_num = page_data.get("page", 1)

            if not text.strip():
                continue

            # Determine document type & name
            doc_type = "GENERAL"
            source_lower = source.lower()
            if "sop" in source_lower:
                doc_type = "SOP"
            elif "manual" in source_lower:
                doc_type = "MANUAL"
            elif "report" in source_lower or "example" in source_lower:
                doc_type = "REPORT"
                
            doc_name = Path(source).stem

            words = text.split()
            if len(words) <= chunk_size:
                chunk_text = text
                # Extract section, category and classification
                sec, cat = TextChunker._extract_section_category(chunk_text)
                content_cls = TextChunker._classify_content(chunk_text)
                chunks.append({
                    "text": chunk_text,
                    "source": source,
                    "filename": source,
                    "page": page_num,
                    "document_type": doc_type,
                    "document_name": doc_name,
                    "page_number": page_num,
                    "section": sec,
                    "rule_category": cat,
                    "content_class": content_cls
                })
            else:
                start = 0
                while start < len(words):
                    end = start + chunk_size
                    chunk_text = " ".join(words[start:end])
                    sec, cat = TextChunker._extract_section_category(chunk_text)
                    content_cls = TextChunker._classify_content(chunk_text)
                    chunks.append({
                        "text": chunk_text,
                        "source": source,
                        "filename": source,
                        "page": page_num,
                        "document_type": doc_type,
                        "document_name": doc_name,
                        "page_number": page_num,
                        "section": sec,
                        "rule_category": cat,
                        "content_class": content_cls
                    })
                    start += (chunk_size - overlap)
        return chunks

    @staticmethod
    def _extract_section_category(text: str) -> tuple:
        lower_text = text.lower()
        rule_category = "GENERAL"
        section = "GENERAL"
        
        # Match categories based on typical text
        if "crazing" in lower_text or "crack" in lower_text:
            rule_category = "CRAZING"
            section = "2.1"
        elif "inclusion" in lower_text or "slag" in lower_text:
            rule_category = "INCLUSIONS"
            section = "2.2"
        elif "surface patch" in lower_text or "uneven layer" in lower_text or "cold-lap" in lower_text:
            rule_category = "SURFACE PATCHES"
            section = "2.3"
        elif "pit" in lower_text or "cavitation" in lower_text or "corrosion crater" in lower_text:
            rule_category = "PITTED SURFACES"
            section = "2.4"
        elif "scale" in lower_text or "oxide" in lower_text:
            rule_category = "ROLLED-IN SCALE"
            section = "2.5"
        elif "scratch" in lower_text or "gouge" in lower_text or "groove" in lower_text:
            rule_category = "MECHANICAL SCRATCHES"
            section = "2.6"
        elif "disposition" in lower_text or "recommendation" in lower_text:
            rule_category = "DISPOSITION"
            section = "3"
            
        return section, rule_category

    @staticmethod
    def _classify_content(text: str) -> str:
        lower_text = text.lower()
        
        # 1. APPROVAL_CRITERIA
        # Must have explicit approval signals (e.g. acceptable, approved, permissible, allowed, permitted)
        # combined with thresholds/defect names
        approval_keywords = ["acceptable", "approved", "permissible", "allowed", "permitted", "acceptance limit", "allowable"]
        # 2. REJECTION_CRITERIA
        # Must have explicit rejection signals (e.g. reject, rejected, shall not be, unacceptable, zero tolerance)
        rejection_keywords = ["reject", "rejected", "shall not be approved", "unacceptable", "zero tolerance", "prohibited", "discard"]
        
        # Categorize
        if any(kw in lower_text for kw in approval_keywords):
            return "APPROVAL_CRITERIA"
        elif any(kw in lower_text for kw in rejection_keywords):
            return "REJECTION_CRITERIA"
        
        # 3. INSPECTION_PROCEDURE
        # E.g. clean, measure, calibrate, visual check, inspector, dye penetrant, magnetic particle
        procedure_keywords = ["clean", "measure", "calibrate", "visual inspection", "inspect", "procedure", "testing", "ndt", "prepare"]
        if any(kw in lower_text for kw in procedure_keywords):
            return "INSPECTION_PROCEDURE"
            
        # 5. DEFECT_DESCRIPTION
        # E.g. describes defect causes, stress, crack characteristics
        defect_keywords = ["crack", "defect", "crazing", "inclusion", "scratch", "gouge", "corrosion", "pit"]
        if any(kw in lower_text for kw in defect_keywords):
            if "cause" in lower_text or "occur" in lower_text or "due to" in lower_text or "stress" in lower_text or "form" in lower_text:
                return "DEFECT_DESCRIPTION"
                
        # 4. GENERAL_INFORMATION
        if "general" in lower_text or "scope" in lower_text or "introduction" in lower_text or "purpose" in lower_text:
            return "GENERAL_INFORMATION"
            
        return "UNKNOWN"


