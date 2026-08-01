import re

import fitz  # PyMuPDF


def _normalize_page_text(text: str) -> str:
    normalized_lines = []
    for raw_line in text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        if line:
            normalized_lines.append(line)
        elif normalized_lines and normalized_lines[-1] != "":
            normalized_lines.append("")

    normalized_text = "\n".join(normalized_lines).strip()
    return re.sub(r"\n{3,}", "\n\n", normalized_text)

def parse_pdf_text_with_pages(pdf_bytes: bytes) -> list[dict]:
    """
    Extracts text from a PDF bytes object.
    Returns a list of dictionaries with 'page_number' and 'text' keys.
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages_data = []
    
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        text = page.get_text("text")
        text = _normalize_page_text(text)
            
        if text:
            pages_data.append({
                "page_number": page_num + 1,
                "text": text
            })
            
    doc.close()
    return pages_data

def split_text_into_clauses(text: str) -> list[str]:
    """
    Very basic heuristic clause splitter.
    In the LangGraph pipeline, Node 1 will use this to generate the list of clauses.
    """
    normalized_text = _normalize_page_text(text)
    if not normalized_text:
        return []

    def is_heading_line(line: str) -> bool:
        if re.match(r"^(?:Article|Section)\s+\d+\b", line):
            return True
        if re.match(r"^\d+(?:\.\d+)*\.?\s+[A-Z]", line):
            return True

        words = line.split()
        if 1 <= len(words) <= 8 and len(line) <= 80:
            capitalized_words = 0
            for word in words:
                cleaned_word = re.sub(r"[^A-Za-z/&()-]", "", word)
                if cleaned_word and cleaned_word[0].isupper():
                    capitalized_words += 1
            if capitalized_words >= max(1, len(words) - 1):
                return True

        return False

    clauses = []
    current_lines = []
    for line in normalized_text.splitlines():
        if not line:
            continue

        if is_heading_line(line) and current_lines:
            clauses.append(" ".join(current_lines).strip())
            current_lines = [re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", line).strip()]
            continue

        current_lines.append(re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", line).strip())

    if current_lines:
        clauses.append(" ".join(current_lines).strip())

    compact_clauses = [re.sub(r"\s+", " ", clause).strip() for clause in clauses if len(clause.strip()) > 30]
    return compact_clauses

def extract_clauses_with_pages(pages_data: list[dict]) -> list[dict]:
    """
    Splits each page into clause-like chunks while retaining a best-effort page mapping.
    """
    extracted = []

    for page in pages_data:
        page_number = page["page_number"]
        page_text = page["text"]
        clauses = split_text_into_clauses(page_text)

        if not clauses and page_text.strip():
            clauses = [page_text.strip()]

        for clause in clauses:
            extracted.append({
                "page_number": page_number,
                "text": clause,
            })

    return extracted
