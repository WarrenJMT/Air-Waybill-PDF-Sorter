 # OCR PADDLE PDF READ & SORT FOR AWB'S
 
import sqlite3
import re
from paddleocr import PaddleOCR
from pathlib import Path
from pdf2image import convert_from_path
from PIL import Image, ImageOps
from tqdm import tqdm 
import os

# CONFIGURATION SECTION
PDF_FOLDER = "pdfs"
SORTED_FOLDER = "sorted"
DB_NAME = "awb.db"
LOCAL_POPPLER_PATH = Path("poppler-25.07.0/Library/bin")
POPPLER_PATH = os.getenv("POPPLER_PATH") or (str(LOCAL_POPPLER_PATH) if LOCAL_POPPLER_PATH.exists() else None)

# ALLOWED AWB PREFIXES
PREFIXES = [
    "047","649","131","230","205","827","086","235","695","724020",
    "176","014","001","074","057","999","784","607","079","180","272",
    "369","396","871","992","106","729","906","114","136","160","239",
    "355","417","456","501","147","510","700","706","810","838","881","988",
    "901","108","081"
]

PREFIX_PATTERN = "|".join(PREFIXES)

# AWB pattern: optional AWB/A.W.B, optional separator, then prefix + 8 digits

IDENTIFIER_PATTERN = rf"\b(?:AWB|A\.?W\.?B\.?)?\s*[:#-]?\s*(?:{PREFIX_PATTERN})[-\s]?\d{{4}}[-\s]?\d{{4}}\b"

LANG = "eng"
DPI = 300

# DATABASE CONFIGURATION

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                        id TEXT PRIMARY KEY,
                        name TEXT,
                        age INTEGER
                    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS documents (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        identifier TEXT,
                        file_path TEXT
                )''')
    conn.commit()
    conn.close()

# PDF -> IMAGE CONVERSION

def pdf_to_images(pdf_file):
    try:
        images = convert_from_path(pdf_path=pdf_file, dpi=DPI, poppler_path=POPPLER_PATH)
        return images
    except Exception as e:
        print(f"[ERROR] Fails to convert {pdf_file} to images: {e}")
        return []

# IMAGE PREPROCESSING

def preprocess_image(img):
    img = img.convert("L")
    img = ImageOps.autocontrast(img)
    img = img.point(lambda x: 0 if x < 150 else 255, '1')
    return img

# OCR TEXT EXTRACTION

ocr_model = PaddleOCR(lang="en", use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False)

def ocr_image(image):
    temp_path = "temp_page.png"
    image.save(temp_path)
    result = ocr_model.predict(temp_path)
    text_lines = []
    if not result:
        return ""
    for res in result:
        if isinstance(res, dict):
            if "rec_texts" in res:
                text_lines.extend(res["rec_texts"])
            elif "res" in res and isinstance(res["res"], dict) and "rec_texts" in res["res"]:
                text_lines.extend(res["res"]["rec_texts"])
        elif isinstance(res, list):
            for item in res:
                if isinstance(item, (list, tuple)) and len(item) >= 2 and isinstance(item[1], (list, tuple)):
                    text_lines.append(item[1][0])
    text = " ".join(text_lines)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def normalize_identifier(raw_id):
    s = re.sub(r"AWB|A\.?W\.?B\.?|\s|[:#-]", "", raw_id, flags=re.IGNORECASE)
    for prefix in PREFIXES:
        if s.startswith(prefix):
            rest = s[len(prefix):]
            if len(rest) == 8:
                return f"{prefix}-{rest}"
    return raw_id

def store_result(file_path, identifier):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO documents(identifier, file_path) VALUES (?, ?)", (identifier, file_path))
    conn.commit()
    conn.close()
    print(f"[DB] Stored record for {file_path} → {identifier}")

def sort_file(image, file_path, page_number, identifier):
    folder_name = identifier or "uncategorized"
    dest_folder = Path(SORTED_FOLDER) / folder_name
    dest_folder.mkdir(parents=True, exist_ok=True)
    page_filename = f"{file_path.stem}_page{page_number}.pdf"
    page_output_path = dest_folder / page_filename
    image.save(page_output_path, "PDF", resolution=DPI)
    print(f"[SORT] Saved page {page_number} → {page_output_path}")
    return page_output_path

# MAIN 

def process_pdfs():
    pdf_folder = Path(PDF_FOLDER)
    pdf_files = list(pdf_folder.glob("*.pdf"))
    
    if not pdf_files:
        print(f"[DEBUG] Looking for PDFs in: {pdf_folder}")
        print(f"[DEBUG] Found files: {list(pdf_folder.iterdir())}")
        print("[INFO] No PDFs found in folder.")
        return

    print(f"[START] Found {len(pdf_files)} PDF(s) to process.\n")

    for pdf_path in tqdm(pdf_files, desc="Processing PDFs", unit="pdf"):
        images = pdf_to_images(pdf_path)
        
        for page_num, image in enumerate(images, start=1):
            processed = preprocess_image(image)
            text = ocr_image(processed)
            
            # --- DEBUG BLOCK ---
            print(f"[DEBUG] Processing PDF: {pdf_path.name}, Page {page_num}")
            print(f"[DEBUG] OCR text preview (first 300 chars): {text[:300]}")
            matches = re.findall(IDENTIFIER_PATTERN, text)
            if not matches:
                print(f"[DEBUG] No regex matches found for this page.")
                # AWB-like pattern for debugging potential misreads
                loose_matches = re.findall(r"\b\d{3}[-\s]?\d{4}[-\s]?\d{4}\b", text)
                if loose_matches:
                    print(f"[DEBUG] Potential AWB-like patterns: {loose_matches}")
            else:
                print(f"[DEBUG] Raw regex matches: {matches}")
            # --- DEBUG BLOCK ---
            
            identifier = normalize_identifier(matches[0]) if matches else None
            page_output_path = sort_file(image, pdf_path, page_num, identifier)
            try:
                store_result(str(page_output_path), identifier)
            except sqlite3.IntegrityError:
                print(f"[DB] Duplicate entry skipped for {identifier}")

if __name__ == "__main__":
    Path(PDF_FOLDER).mkdir(exist_ok=True)
    Path(SORTED_FOLDER).mkdir(exist_ok=True)
    init_db()
    process_pdfs()
