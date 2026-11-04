import pymupdf
import io
import numpy as np
import re
from PIL import Image

# =========================================================
# EasyOCR (chargé une seule fois)
# =========================================================
_reader = None

def get_reader():
    global _reader
    if _reader is None:
        print("Initializing EasyOCR (this may take a moment)...")
        import easyocr
        _reader = easyocr.Reader(['fr', 'en'], gpu=False)
        print("EasyOCR ready.")
    return _reader


# =========================================================
# Nettoyage du texte (CORRIGÉ : garde les accents)
# =========================================================
def clean_extracted_text(text: str) -> str:
    """
    Nettoyage doux : garde les accents et les caractères UTF-8,
    supprime seulement les caractères de contrôle et les espaces multiples.
    """
    # 1. Supprime les caractères de contrôle (sauf \n, \t, \r)
    text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', ' ', text)
    # 2. Remplace les espaces multiples par un seul espace
    text = re.sub(r'[ \t]+', ' ', text)
    # 3. Remplace les sauts de ligne multiples par un seul
    text = re.sub(r'\n+', '\n', text).strip()
    return text


# =========================================================
# Extraction des pages (avec OCR si nécessaire)
# =========================================================
def extract_pages_from_pdf(pdf_path: str):
    document = pymupdf.open(pdf_path)
    pages = []
    reader = None  # Chargé à la demande (seulement si un scan est détecté)

    for page_number, page in enumerate(document, start=1):
        # 1. Extraction brute (texte natif)
        raw_text = page.get_text("text").strip()

        # 2. Si le texte est vide ou trop court -> OCR
        if len(raw_text) < 20:
            print(f"  [OCR] Page {page_number} seems scanned. Running EasyOCR...")

            if reader is None:
                reader = get_reader()

            # Convertir la page en image (haute résolution)
            pix = page.get_pixmap(dpi=150)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            img_array = np.array(img)

            try:
                results = reader.readtext(img_array, detail=0)
                raw_text = " ".join(results)
            except Exception as e:
                print(f"  [OCR] Error on page {page_number}: {e}")
                raw_text = ""

        # 3. Nettoyage (doux)
        text = clean_extracted_text(raw_text)

        if not text:
            continue

        pages.append({
            "page": page_number,
            "text": text
        })

    document.close()
    return pages


# =========================================================
# Extraction du texte complet (avec numéros de page)
# =========================================================
def extract_text_from_pdf(pdf_path: str) -> str:
    pages = extract_pages_from_pdf(pdf_path)
    return "\n\n".join(
        f"PAGE {page['page']}\n\n{page['text']}"
        for page in pages
    )