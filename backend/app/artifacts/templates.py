"""Reusable document templates for artifact generation."""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from backend.app.artifacts.base import ArtifactContent, DocumentSection


@dataclass
class DocumentTemplate:
    """A reusable template for document generation."""
    id: str = ""
    name: str = ""
    description: str = ""
    format: str = "pdf"
    sections: List[Dict[str, Any]] = field(default_factory=list)
    default_options: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def build_content(self, title: str, data: Optional[Dict[str, Any]] = None) -> ArtifactContent:
        """Build ArtifactContent from this template with given title and data."""
        data = data or {}
        sections = []
        for sec_def in self.sections:
            content_text = sec_def.get("content", "")
            # Simple placeholder replacement
            for key, val in data.items():
                content_text = content_text.replace(f"{{{{{key}}}}}", str(val))
            sections.append(DocumentSection(
                title=sec_def.get("title", ""),
                content=content_text,
                level=sec_def.get("level", 1),
            ))
        return ArtifactContent(
            title=title,
            sections=sections,
            options=self.default_options.copy(),
            metadata=self.metadata.copy(),
        )


_TEMPLATES: Dict[str, DocumentTemplate] = {}


def _register_templates():
    global _TEMPLATES
    _TEMPLATES = {
        "report": DocumentTemplate(
            id="report",
            name="Report",
            description="Standard report with title, executive summary, body sections, and conclusion.",
            sections=[
                {"title": "Executive Summary", "level": 1},
                {"title": "Introduction", "level": 1},
                {"title": "Main Body", "level": 1},
                {"title": "Analysis", "level": 2},
                {"title": "Findings", "level": 2},
                {"title": "Conclusion", "level": 1},
                {"title": "References", "level": 1},
            ],
            default_options={"include_toc": True, "include_sources": True},
        ),
        "research_report": DocumentTemplate(
            id="research_report",
            name="Research Report",
            description="Research-focused report with methodology, findings, and citations.",
            sections=[
                {"title": "Abstract", "level": 1},
                {"title": "Introduction", "level": 1},
                {"title": "Methodology", "level": 1},
                {"title": "Literature Review", "level": 1},
                {"title": "Findings", "level": 1},
                {"title": "Discussion", "level": 1},
                {"title": "Conclusion", "level": 1},
                {"title": "References", "level": 1},
            ],
            default_options={"include_toc": True, "include_sources": True, "include_citations": True},
        ),
        "project_report": DocumentTemplate(
            id="project_report",
            name="Project Report",
            description="Project status report with milestones, risks, and next steps.",
            sections=[
                {"title": "Project Overview", "level": 1},
                {"title": "Current Status", "level": 1},
                {"title": "Milestones", "level": 1},
                {"title": "Risks & Issues", "level": 1},
                {"title": "Next Steps", "level": 1},
                {"title": "Appendix", "level": 1},
            ],
        ),
        "technical_documentation": DocumentTemplate(
            id="technical_documentation",
            name="Technical Documentation",
            description="Technical documentation with architecture, API, and implementation details.",
            sections=[
                {"title": "Overview", "level": 1},
                {"title": "Architecture", "level": 1},
                {"title": "API Reference", "level": 1},
                {"title": "Implementation Details", "level": 1},
                {"title": "Configuration", "level": 1},
                {"title": "Troubleshooting", "level": 1},
            ],
        ),
        "presentation": DocumentTemplate(
            id="presentation",
            name="Presentation",
            description="Slide presentation with title, content, and summary slides.",
            format="pptx",
            sections=[
                {"title": "Title Slide", "level": 1},
                {"title": "Problem Statement", "level": 1},
                {"title": "Solution", "level": 1},
                {"title": "Architecture", "level": 1},
                {"title": "Features", "level": 1},
                {"title": "Demo", "level": 1},
                {"title": "Results", "level": 1},
                {"title": "Future Work", "level": 1},
                {"title": "Q&A", "level": 1},
            ],
        ),
        "data_analysis": DocumentTemplate(
            id="data_analysis",
            name="Data Analysis",
            description="Data analysis report with summary statistics, visualizations, and insights.",
            sections=[
                {"title": "Data Overview", "level": 1},
                {"title": "Summary Statistics", "level": 1},
                {"title": "Analysis", "level": 1},
                {"title": "Visualizations", "level": 1},
                {"title": "Insights", "level": 1},
                {"title": "Recommendations", "level": 1},
            ],
        ),
        "resume": DocumentTemplate(
            id="resume",
            name="Resume",
            description="Professional resume template.",
            sections=[
                {"title": "Contact Information", "level": 1},
                {"title": "Summary", "level": 1},
                {"title": "Experience", "level": 1},
                {"title": "Education", "level": 1},
                {"title": "Skills", "level": 1},
                {"title": "Projects", "level": 1},
            ],
        ),
        "invoice": DocumentTemplate(
            id="invoice",
            name="Invoice",
            description="Invoice template with line items and totals.",
            sections=[
                {"title": "Invoice Details", "level": 1},
                {"title": "Line Items", "level": 1},
                {"title": "Summary", "level": 1},
            ],
        ),
    }


_register_templates()


def get_template(template_id: str) -> Optional[DocumentTemplate]:
    """Get a template by ID."""
    return _TEMPLATES.get(template_id)


def list_templates() -> List[DocumentTemplate]:
    """List all available templates."""
    return list(_TEMPLATES.values())
