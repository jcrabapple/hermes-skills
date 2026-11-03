---
name: document-conversion
description: Convert documents between various formats including DOC, DOCX, TXT, MD, PDF, HTML, and more
---

# Document Conversion

Convert documents between various formats including DOCX, PDF, TXT, MD, HTML, and more.

## Supported Formats

| Input | Output | Notes |
|-------|--------|-------|
| DOCX | PDF, TXT, MD, HTML | Microsoft Word format |
| PDF | TXT, MD | Text extraction from PDFs |
| MD | DOCX, HTML, PDF | Markdown format |
| TXT | DOCX, MD, HTML | Plain text |
| HTML | DOCX, MD, TXT | Web pages |

## Prerequisites

### Required Tools

The following tools should be installed:

```bash
# Fedora/Aurora (rpm-ostree)
rpm-ostree install pandoc libreoffice

# Ubuntu/Debian
sudo apt-get install pandoc libreoffice

# macOS
brew install pandoc libreoffice
```

### Python Dependencies

```bash
pip install python-docx pypdf pdfplumber markdown beautifulsoup4 lxml
```

## Usage Examples

### Convert DOCX to PDF
```
Convert ~/Documents/myfile.docx to PDF format
```

### Convert PDF to TXT
```
Extract text from ~/Documents/report.pdf
```

### Convert Markdown to DOCX
```
Convert my-document.md to Word format
```

### Batch Conversion
```
Convert all .txt files in ~/notes/ to .md format
```

## Conversion Methods

### Method 1: LibreOffice (Best for DOCX ↔ PDF)
```bash
libreoffice --headless --convert-to pdf input.docx --outdir /output/path/
libreoffice --headless --convert-to docx input.pdf --outdir /output/path/
```

### Method 2: Pandoc (Best for MD ↔ DOCX ↔ HTML)
```bash
pandoc input.md -o output.docx
pandoc input.docx -o output.md
pandoc input.html -o output.pdf
```

### Method 3: Python Scripting (Custom processing)

For DOCX manipulation:
```python
from docx import Document
doc = Document('input.docx')
# Process content
doc.save('output.docx')
```

For PDF text extraction:
```python
import pdfplumber
with pdfplumber.open('input.pdf') as pdf:
    text = '\n'.join(page.extract_text() for page in pdf.pages)
```

## Common Pitfalls

1. **lxml import errors**: Install system lxml via package manager, not just pip
2. **LibreOffice not found**: Use absolute path or ensure in system PATH
3. **PDF extraction quality**: Scanned PDFs need OCR (use ocrmypdf or similar)
4. **Formatting loss**: Complex formatting may not transfer perfectly between formats
5. **Aurora/Fedora Atomic (immutable OS) — CRITICAL**: On Aurora, Silverblue, or other rpm-ostree systems, you cannot install pandoc or LibreOffice without sudo access. The skill's Python fallbacks (`python-docx`, `pdfplumber`, `pypdf`) will work, but complex conversions (DOCX↔PDF, HTML→PDF) will fail. If you hit this:
   - Use `execute_code` with pure Python libraries (no system deps)
   - For DOCX→PDF: convert to HTML first, then use a headless browser or cloud API
   - For PDF→TXT: `pdfplumber` and `pypdf` work without system packages
   - Request user install via `rpm-ostree install pandoc libreoffice` if they have sudo, or use a container/toolbox

## Quick Reference

| Task | Best Tool |
|------|-----------|
| DOCX → PDF | LibreOffice |
| PDF → Text | pdfplumber |
| MD → DOCX | Pandoc |
| HTML → MD | Pandoc |
| DOCX → MD | Pandoc |
| Complex DOCX edits | python-docx |
