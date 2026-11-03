#!/usr/bin/env python3
"""
Document conversion utility supporting DOCX, PDF, TXT, MD, HTML formats.
Used by the document-conversion skill.
"""

import sys
import os
import subprocess
import argparse
from pathlib import Path

# Try to import optional dependencies
try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False

try:
    import markdown
    MARKDOWN_AVAILABLE = True
except ImportError:
    MARKDOWN_AVAILABLE = False

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False


def get_file_extension(filepath):
    """Get lowercase file extension."""
    return Path(filepath).suffix.lower()


def docx_to_text(input_path, output_path=None):
    """Extract text from DOCX using python-docx."""
    if not DOCX_AVAILABLE:
        return None, "python-docx not installed. Install with: pip install python-docx"
    
    try:
        doc = Document(input_path)
        text = []
        for para in doc.paragraphs:
            text.append(para.text)
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text for cell in row.cells]
                text.append(' | '.join(row_text))
        
        result = '\n\n'.join(text)
        
        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(result)
            return f"Saved to {output_path}", None
        return result, None
    except Exception as e:
        return None, f"Error converting DOCX: {str(e)}"


def docx_to_md(input_path, output_path=None):
    """Convert DOCX to Markdown."""
    if not DOCX_AVAILABLE:
        return None, "python-docx not installed"
    
    try:
        doc = Document(input_path)
        md_lines = []
        
        for para in doc.paragraphs:
            style = para.style.name if para.style else 'Normal'
            text = para.text.strip()
            if not text:
                md_lines.append('')
                continue
            
            # Apply markdown formatting based on style
            if style.startswith('Heading 1'):
                md_lines.append(f"# {text}")
            elif style.startswith('Heading 2'):
                md_lines.append(f"## {text}")
            elif style.startswith('Heading 3'):
                md_lines.append(f"### {text}")
            elif style.startswith('Heading'):
                level = int(style.split()[-1]) if style.split()[-1].isdigit() else 4
                md_lines.append(f"{'#' * min(level, 6)} {text}")
            else:
                md_lines.append(text)
        
        result = '\n\n'.join(md_lines)
        
        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(result)
            return f"Saved to {output_path}", None
        return result, None
    except Exception as e:
        return None, f"Error converting DOCX: {str(e)}"


def pdf_to_text(input_path, output_path=None):
    """Extract text from PDF using pdfplumber."""
    if not PDFPLUMBER_AVAILABLE:
        return None, "pdfplumber not installed. Install with: pip install pdfplumber"
    
    try:
        text_parts = []
        with pdfplumber.open(input_path) as pdf:
            for i, page in enumerate(pdf.pages):
                text = page.extract_text()
                if text:
                    text_parts.append(f"--- Page {i+1} ---\n{text}")
        
        result = '\n\n'.join(text_parts)
        
        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(result)
            return f"Saved to {output_path}", None
        return result, None
    except Exception as e:
        return None, f"Error reading PDF: {str(e)}"


def html_to_text(input_path, output_path=None):
    """Extract text from HTML."""
    if not BS4_AVAILABLE:
        return None, "beautifulsoup4 not installed. Install with: pip install beautifulsoup4"
    
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            html = f.read()
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        text = soup.get_text()
        
        # Clean up whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        result = '\n'.join(chunk for chunk in chunks if chunk)
        
        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(result)
            return f"Saved to {output_path}", None
        return result, None
    except Exception as e:
        return None, f"Error processing HTML: {str(e)}"


def md_to_html(input_path, output_path=None):
    """Convert Markdown to HTML."""
    if not MARKDOWN_AVAILABLE:
        return None, "markdown library not installed. Install with: pip install markdown"
    
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            md_content = f.read()
        
        html = markdown.markdown(md_content, extensions=['tables', 'fenced_code'])
        
        # Wrap in basic HTML structure
        result = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Converted Document</title>
</head>
<body>
{html}
</body>
</html>"""
        
        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(result)
            return f"Saved to {output_path}", None
        return result, None
    except Exception as e:
        return None, f"Error converting Markdown: {str(e)}"


def text_to_docx(input_path, output_path):
    """Convert text file to DOCX."""
    if not DOCX_AVAILABLE:
        return None, "python-docx not installed"
    
    try:
        doc = Document()
        
        with open(input_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Simple heuristic: treat double newlines as paragraph breaks
        paragraphs = content.split('\n\n')
        for para in paragraphs:
            para = para.strip()
            if para:
                doc.add_paragraph(para)
        
        doc.save(output_path)
        return f"Saved to {output_path}", None
    except Exception as e:
        return None, f"Error creating DOCX: {str(e)}"


def use_pandoc(input_path, output_path, extra_args=None):
    """Use pandoc for conversion if available."""
    try:
        cmd = ['pandoc', input_path, '-o', output_path]
        if extra_args:
            cmd.extend(extra_args)
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            return f"Converted using pandoc: {output_path}", None
        else:
            return None, f"Pandoc error: {result.stderr}"
    except FileNotFoundError:
        return None, "pandoc not found in PATH"
    except subprocess.TimeoutExpired:
        return None, "Pandoc conversion timed out"
    except Exception as e:
        return None, f"Pandoc error: {str(e)}"


def use_libreoffice(input_path, output_dir, output_format):
    """Use LibreOffice for conversion if available."""
    try:
        cmd = [
            'libreoffice',
            '--headless',
            '--convert-to', output_format,
            '--outdir', output_dir,
            input_path
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120
        )
        
        if result.returncode == 0:
            output_name = Path(input_path).stem + '.' + output_format
            output_path = os.path.join(output_dir, output_name)
            return f"Converted using LibreOffice: {output_path}", None
        else:
            return None, f"LibreOffice error: {result.stderr}"
    except FileNotFoundError:
        return None, "libreoffice not found in PATH"
    except subprocess.TimeoutExpired:
        return None, "LibreOffice conversion timed out"
    except Exception as e:
        return None, f"LibreOffice error: {str(e)}"


def convert_file(input_path, output_path=None, output_format=None):
    """Main conversion function."""
    input_path = os.path.expanduser(input_path)
    
    if not os.path.exists(input_path):
        return None, f"Input file not found: {input_path}"
    
    input_ext = get_file_extension(input_path)
    
    # Determine output format
    if output_format:
        output_ext = '.' + output_format.lower().lstrip('.')
    elif output_path:
        output_ext = get_file_extension(output_path)
    else:
        return None, "Either output_path or output_format must be specified"
    
    # Generate output path if not provided
    if not output_path:
        input_stem = Path(input_path).stem
        output_path = os.path.join(
            os.path.dirname(input_path) or '.',
            input_stem + output_ext
        )
    
    output_path = os.path.expanduser(output_path)
    
    # Route to appropriate converter
    conversion = (input_ext, output_ext)
    
    # Try pandoc first for supported conversions
    pandoc_supported = {
        ('.md', '.docx'), ('.md', '.html'), ('.md', '.pdf'),
        ('.docx', '.md'), ('.docx', '.html'),
        ('.html', '.md'), ('.html', '.docx'), ('.html', '.txt'),
        ('.txt', '.md'), ('.txt', '.html'),
    }
    
    if conversion in pandoc_supported:
        result, error = use_pandoc(input_path, output_path)
        if not error:
            return result, None
        print(f"Pandoc failed: {error}. Trying fallback...")
    
    # Try LibreOffice for document conversions
    if input_ext in ['.docx', '.doc', '.odt'] and output_ext in ['.pdf', '.docx', '.odt']:
        output_dir = os.path.dirname(output_path) or '.'
        result, error = use_libreoffice(input_path, output_dir, output_ext.lstrip('.'))
        if not error:
            # LibreOffice uses input filename for output, rename if needed
            expected_name = Path(input_path).stem + output_ext
            actual_output = os.path.join(output_dir, expected_name)
            if actual_output != output_path and os.path.exists(actual_output):
                os.rename(actual_output, output_path)
            return f"Saved to {output_path}", None
        print(f"LibreOffice failed: {error}. Trying fallback...")
    
    # Custom Python converters
    converters = {
        ('.docx', '.txt'): docx_to_text,
        ('.docx', '.md'): docx_to_md,
        ('.pdf', '.txt'): pdf_to_text,
        ('.html', '.txt'): html_to_text,
        ('.md', '.html'): md_to_html,
        ('.txt', '.docx'): text_to_docx,
    }
    
    if conversion in converters:
        result, error = converters[conversion](input_path, output_path)
        return result, error
    
    return None, f"Unsupported conversion: {input_ext} → {output_ext}"


def main():
    parser = argparse.ArgumentParser(description='Convert documents between formats')
    parser.add_argument('input', help='Input file path')
    parser.add_argument('-o', '--output', help='Output file path')
    parser.add_argument('-f', '--format', help='Output format (e.g., pdf, md, txt)')
    
    args = parser.parse_args()
    
    result, error = convert_file(args.input, args.output, args.format)
    
    if error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
    else:
        print(result)


if __name__ == '__main__':
    main()
