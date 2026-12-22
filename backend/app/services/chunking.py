from io import BytesIO

from pypdf import PdfReader


def chunk_text(text: str, max_chars: int = 800, overlap: int = 150) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()] 

    pieces: list[str] = [] 
    for paragraph in paragraphs: 
        if len(paragraph) <= max_chars: 
            pieces.append(paragraph) 
        else: 
            step = max_chars - overlap 
            pieces.extend(paragraph[i : i + max_chars] for i in range(0, len(paragraph), step))
            
    chunks: list[str] = [] 
    current = "" 
    for piece in pieces: 
        if current and len(current) + len(piece) + 2 > max_chars: 
            chunks.append(current) 
            current = piece 
        else: 
            current = f"{current}\n\n{piece}" if current else piece 
    if current: 
        chunks.append(current)
    return chunks


def extract_pdf_text(data: bytes) -> str:
    reader = PdfReader(BytesIO(data))
    return "\n\n".join(page.extract_text() or "" for page in reader.pages).strip()