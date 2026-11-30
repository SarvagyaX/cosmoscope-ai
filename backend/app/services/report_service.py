"""Scientific research report generator supporting Markdown and PDF exports."""

import io
import json
from datetime import datetime, timezone
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def build_markdown_report(
    title: str,
    question: str,
    ai_mode: str,
    model_name: str,
    summary: str,
    methodology: str,
    tool_executions: List[Dict[str, Any]],
    findings: Dict[str, Any],
    limitations: str,
    sources: List[Dict[str, Any]],
    generated_at: str | None = None,
) -> str:
    """Render a structured scientific research report in Markdown."""
    ts = generated_at or datetime.now(timezone.utc).isoformat()
    lines: List[str] = [
        f"# {title}",
        "",
        "**Platform:** COSMOSCOPE AI — Astrophysics Research Report",
        f"**Generated:** {ts}",
        f"**Execution Mode:** `{ai_mode}` (`{model_name}`)",
        "",
        "## 1. Research Question",
        question,
        "",
        "## 2. Executive Summary",
        summary or "No summary available.",
        "",
        "## 3. Methodology",
        methodology or "Structured tool-driven scientific retrieval and deterministic computation.",
        "",
        "## 4. Retrieved Data & Tool Executions",
    ]

    if not tool_executions:
        lines.append("- No external or physics tools were executed for this query.")
    else:
        for t in tool_executions:
            step = t.get("step_index", 0)
            name = t.get("tool_name", "unknown")
            status = t.get("status", "unknown")
            dur = t.get("duration_ms", 0)
            lines.append(f"### Step {step}: `{name}` ({status}, {dur} ms)")
            lines.append("**Inputs:**")
            lines.append("```json")
            lines.append(json.dumps(t.get("input_json", {}), indent=2, default=str))
            lines.append("```")
            lines.append("**Output Snapshot:**")
            lines.append("```json")
            output_str = json.dumps(t.get("output_json", {}), indent=2, default=str)
            if len(output_str) > 2500:
                output_str = output_str[:2500] + "\n... [truncated for report readability]"
            lines.append(output_str)
            lines.append("```")
            lines.append("")

    lines.extend(
        [
            "## 5. Key Findings & Calculations",
        ]
    )
    key_points = findings.get("key_points", []) if isinstance(findings, dict) else []
    if key_points:
        for pt in key_points:
            lines.append(f"- {pt}")
    else:
        lines.append(json.dumps(findings, indent=2, default=str))

    lines.extend(
        [
            "",
            "## 6. Limitations & Uncertainty",
            limitations or "See individual tool provenance and physical model assumptions.",
            "",
            "## 7. Sources & References",
        ]
    )

    if not sources:
        lines.append("- No external archival references recorded.")
    else:
        for src in sources:
            name = src.get("name", "Reference")
            status = src.get("status", "unknown")
            url = src.get("url", "")
            detail = src.get("detail", "")
            line = f"- **{name}** (`{status}`)"
            if detail:
                line += f" — {detail}"
            if url:
                line += f" ({url})"
            lines.append(line)

    lines.append("")
    return "\n".join(lines)


def _escape_rl(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def build_pdf_report(
    title: str,
    question: str,
    ai_mode: str,
    model_name: str,
    summary: str,
    methodology: str,
    tool_executions: List[Dict[str, Any]],
    findings: Dict[str, Any],
    limitations: str,
    sources: List[Dict[str, Any]],
    generated_at: str | None = None,
) -> bytes:
    """Render a clean multi-section scientific PDF report using ReportLab."""
    ts = generated_at or datetime.now(timezone.utc).isoformat()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=48,
        leftMargin=48,
        topMargin=48,
        bottomMargin=48,
        title=title,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CosmoTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "CosmoH2",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1e3a8a"),
        spaceBefore=12,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "CosmoBody",
        parent=styles["BodyText"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#1e293b"),
    )
    meta_style = ParagraphStyle(
        "CosmoMeta",
        parent=styles["BodyText"],
        fontSize=9,
        textColor=colors.HexColor("#475569"),
    )

    story = [
        Paragraph(_escape_rl(title), title_style),
        Paragraph(
            _escape_rl(f"COSMOSCOPE AI Scientific Report | Generated: {ts} | Mode: {ai_mode} ({model_name})"),
            meta_style,
        ),
        Spacer(1, 12),
        Paragraph("1. Research Question", h2_style),
        Paragraph(_escape_rl(question), body_style),
        Paragraph("2. Executive Summary", h2_style),
        Paragraph(_escape_rl(summary or "No summary generated.").replace("\n", "<br/>"), body_style),
        Paragraph("3. Methodology", h2_style),
        Paragraph(_escape_rl(methodology or "Tool-grounded astrophysics workflow.").replace("\n", "<br/>"), body_style),
        Paragraph("4. Executed Scientific Tools", h2_style),
    ]

    if not tool_executions:
        story.append(Paragraph("No scientific tools executed.", body_style))
    else:
        for t in tool_executions:
            step_header = (
                f"Step {t.get('step_index', 0)}: {t.get('tool_name', 'unknown')} "
                f"[{t.get('status', 'ok')}, {t.get('duration_ms', 0)} ms]"
            )
            story.append(Paragraph(_escape_rl(step_header), ParagraphStyle("StepH", parent=body_style, fontName="Helvetica-Bold")))
            in_str = json.dumps(t.get("input_json", {}), default=str)
            out_str = json.dumps(t.get("output_json", {}), default=str)
            if len(out_str) > 900:
                out_str = out_str[:900] + "... [truncated]"
            story.append(Paragraph(_escape_rl(f"Inputs: {in_str}"), meta_style))
            story.append(Paragraph(_escape_rl(f"Outputs: {out_str}"), meta_style))
            story.append(Spacer(1, 6))

    story.append(Paragraph("5. Key Findings & Calculations", h2_style))
    key_points = findings.get("key_points", []) if isinstance(findings, dict) else []
    if key_points:
        for pt in key_points:
            story.append(Paragraph(_escape_rl(f"• {pt}"), body_style))
    else:
        story.append(Paragraph(_escape_rl(json.dumps(findings, default=str)[:1200]), body_style))

    story.append(Paragraph("6. Limitations & Uncertainty", h2_style))
    story.append(Paragraph(_escape_rl(limitations or "Standard observational and physical model bounds apply."), body_style))

    story.append(Paragraph("7. Sources & References", h2_style))
    if not sources:
        story.append(Paragraph("No external archival references recorded.", body_style))
    else:
        for src in sources:
            line = f"• {src.get('name', 'Reference')} ({src.get('status', 'unknown')}) — {src.get('detail', '')} {src.get('url', '')}"
            story.append(Paragraph(_escape_rl(line), body_style))

    doc.build(story)
    return buffer.getvalue()
