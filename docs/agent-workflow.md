# Agentic Workflow & Bounded Planning

## Task Routing
The `TaskRouter` inspects:
- Task prompt keywords ("report", "image", "photo", "SOP")
- Input file extensions (`.pdf`, `.txt`, `.jpg`, `.png`)
- Multi-modal file combinations

### Agents
1. **Document Agent**: Specializes in reading PDF/text reports, extracting text, running OCR fallback, querying local RAG, and synthesizing technical reports.
2. **Vision Agent**: Inspects photographs and visual media, extracting dimension parameters, visual text labels, and structural wear indicators.

## Bounded Planning System
The `AgentPlanner` creates a step-by-step execution plan:
1. Task understood
2. Agent selected
3. Document loaded
4. Text extracted
5. Local OCR checked
6. Image analyzed (if visual)
7. Local knowledge se__arched
8. Document analyzed
9. Output generated (`Approval_Note.docx`)
10. Output verified (`VERIFICATION PASSED ✓`)
