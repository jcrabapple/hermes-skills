import sys
import re
import tempfile
import subprocess
from pathlib import Path

def run_js_syntax_check(html_file_path):
    html_content = Path(html_file_path).read_text()
    script_blocks = re.findall(r'<script>(.*?)</script>', html_content, re.S)

    if not script_blocks:
        print("No script blocks found in the HTML file.", file=sys.stderr)
        return 0 # Success if no JS to check

    temp_js_path = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix=".js") as temp_js_file:
            temp_js_path = Path(temp_js_file.name)
            for script_content in script_blocks:
                temp_js_file.write(script_content)
                temp_js_file.write("\n") # Add newline between script blocks

        cmd = ["node", "--check", str(temp_js_path)]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)

        if result.returncode == 0:
            print("JavaScript syntax: OK")
        else:
            print(f"JavaScript syntax errors found:\n{result.stderr}", file=sys.stderr)

        return result.returncode

    finally:
        if temp_js_path and temp_js_path.exists():
            temp_js_path.unlink()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python js_syntax_check.py <html_file_path>", file=sys.stderr)
        sys.exit(1)
    
    html_file = sys.argv[1]
    exit_code = run_js_syntax_check(html_file)
    sys.exit(exit_code)
