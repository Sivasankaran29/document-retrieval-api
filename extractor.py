import fitz  # PyMuPDF

def extract_text(file_path):
    text = ""
    if file_path.lower().endswith(".pdf"):
        with fitz.open(file_path) as doc:
            for page in doc:
                text += page.get_text()
    else:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            text = f.read()
    return text
