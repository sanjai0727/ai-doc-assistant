import io
import os
import re

import markdown
import requests
from docx import Document
from docx.shared import Inches, Mm, Pt
from flask import Flask, jsonify, render_template, request, send_file

app = Flask(__name__)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = os.environ.get("DEFAULT_MODEL", "llama-3.3-70b-versatile")

SYSTEM_PROMPT = (
    "You are an expert AI Document Assistant. Generate well-structured, "
    "professional documents in clean Markdown. Use clear headings (#, ##, ###), "
    "bulleted or numbered lists where appropriate, and concise paragraphs so "
    "the output converts cleanly into a formatted Word (.docx) document."
)


def _add_formatted_runs(paragraph, text: str) -> None:
    """Parse basic inline Markdown (**bold**, *italic*, `code`) into docx runs."""
    tokens = re.split(r"(\*\*.*?\*\*|\*.*?\*|`.*?`)", text)
    for token in tokens:
        if not token:
            continue
        if token.startswith("**") and token.endswith("**") and len(token) > 4:
            run = paragraph.add_run(token[2:-2])
            run.bold = True
        elif token.startswith("*") and token.endswith("*") and len(token) > 2:
            run = paragraph.add_run(token[1:-1])
            run.italic = True
        elif token.startswith("`") and token.endswith("`") and len(token) > 2:
            run = paragraph.add_run(token[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(10)
        else:
            paragraph.add_run(token)


def markdown_to_docx(md_text: str) -> io.BytesIO:
    """Convert Markdown text into an A4-formatted Word (.docx) byte stream."""
    doc = Document()

    # Configure A4 page size (210mm x 297mm) with 1-inch margins
    for section in doc.sections:
        section.page_width = Mm(210)
        section.page_height = Mm(297)
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    lines = md_text.splitlines()
    in_code_block = False

    for raw_line in lines:
        line = raw_line.rstrip()

        if line.strip().startswith("```"):
            in_code_block = not in_code_block
            continue

        if in_code_block:
            p = doc.add_paragraph()
            run = p.add_run(line)
            run.font.name = "Consolas"
            run.font.size = Pt(9.5)
            continue

        stripped = line.strip()
        if not stripped:
            continue

        # Headings (H1 - H4)
        heading_match = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            text = heading_match.group(2).strip()
            p = doc.add_heading(level=level)
            _add_formatted_runs(p, text)
            continue

        # Bullet list
        bullet_match = re.match(r"^[-*+]\s+(.*)$", stripped)
        if bullet_match:
            p = doc.add_paragraph(style="List Bullet")
            _add_formatted_runs(p, bullet_match.group(1))
            continue

        # Numbered list
        num_match = re.match(r"^\d+[.)]\s+(.*)$", stripped)
        if num_match:
            p = doc.add_paragraph(style="List Number")
            _add_formatted_runs(p, num_match.group(1))
            continue

        # Horizontal rule
        if re.match(r"^[-*_]{3,}$", stripped):
            continue

        # Regular paragraph
        p = doc.add_paragraph()
        _add_formatted_runs(p, stripped)

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer


@app.route("/")
def index():
    return render_template("index.html", default_model=DEFAULT_MODEL)


@app.route("/generate", methods=["POST"])
def generate():
    data = request.get_json(silent=True) or {}
    prompt = (data.get("prompt") or "").strip()
    api_key = (data.get("api_key") or os.environ.get("GROQ_API_KEY") or "").strip()
    model = (data.get("model") or DEFAULT_MODEL).strip()

    if not api_key:
        return jsonify({"error": "Groq API key is missing. Enter your key in the UI or set GROQ_API_KEY."}), 401

    if not prompt:
        return jsonify({"error": "Please enter a prompt describing the document you want to create."}), 400

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.6,
        "max_tokens": 4096,
    }

    try:
        resp = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=60)
    except requests.RequestException as exc:
        return jsonify({"error": f"Failed to reach Groq API: {exc}"}), 502

    if resp.status_code == 401:
        return jsonify({"error": "Invalid Groq API key."}), 401

    if not resp.ok:
        try:
            err_msg = resp.json().get("error", {}).get("message", resp.text)
        except ValueError:
            err_msg = resp.text
        return jsonify({"error": f"Groq API error ({resp.status_code}): {err_msg}"}), resp.status_code

    result = resp.json()
    md_content = result["choices"][0]["message"]["content"]
    html_content = markdown.markdown(
        md_content,
        extensions=["fenced_code", "tables", "nl2br"],
    )

    return jsonify({"markdown": md_content, "html": html_content})


@app.route("/download", methods=["POST"])
def download():
    data = request.get_json(silent=True) or {}
    md_content = (data.get("markdown") or "").strip()
    if not md_content:
        return jsonify({"error": "No document content to export."}), 400

    try:
        docx_stream = markdown_to_docx(md_content)
    except Exception as exc:
        return jsonify({"error": f"DOCX generation failed: {exc}"}), 500

    return send_file(
        docx_stream,
        as_attachment=True,
        download_name="ai-document.docx",
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=True)
