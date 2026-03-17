import os
import pdfplumber
import easyocr
from PIL import Image
from docx import Document
import pandas as pd

# Initialize EasyOCR (loads model once)
reader = easyocr.Reader(['en'])  # add 'hi' if needed


# -----------------------------
# DOCX PROCESSING
# -----------------------------
def process_docx(file_path):
    doc = Document(file_path)
    content = []

    for para in doc.paragraphs:
        if para.text.strip():
            content.append(para.text)

    # Extract tables
    for table in doc.tables:
        table_data = []
        for row in table.rows:
            row_data = [cell.text.strip() for cell in row.cells]
            table_data.append(row_data)

        df = pd.DataFrame(table_data)
        content.append("\n[Table]\n")
        content.append(df.to_markdown(index=False))

    return "\n".join(content)


# -----------------------------
# OCR FUNCTION (EasyOCR)
# -----------------------------
def extract_text_from_image(pil_image):
    try:
        # Optional improvement (better accuracy)
        pil_image = pil_image.convert("L")

        results = reader.readtext(pil_image)
        text = " ".join([res[1] for res in results])

        return text
    except Exception as e:
        return f"[OCR Error]: {str(e)}"


# -----------------------------
# PDF PROCESSING
# -----------------------------
def process_pdf(file_path):
    content = []

    with pdfplumber.open(file_path) as pdf:
        for page_num, page in enumerate(pdf.pages):

            content.append(f"\n--- Page {page_num+1} ---\n")

            # 1. Extract text
            text = page.extract_text()
            if text:
                content.append(text)

            # 2. Extract tables
            tables = page.extract_tables()
            for table in tables:
                df = pd.DataFrame(table)
                content.append("\n[Table]\n")
                content.append(df.to_markdown(index=False))

            # 3. Extract images and run EasyOCR
            if page.images:
                for img_index, img in enumerate(page.images):
                    try:
                        x0, top, x1, bottom = img["x0"], img["top"], img["x1"], img["bottom"]

                        cropped = page.within_bbox((x0, top, x1, bottom)).to_image()
                        pil_image = cropped.original

                        ocr_text = extract_text_from_image(pil_image)

                        if ocr_text.strip():
                            content.append(f"\n[Image OCR - {img_index+1}]\n")
                            content.append(ocr_text)

                    except Exception as e:
                        content.append(f"[Image OCR Error]: {str(e)}")

    return "\n".join(content)


# -----------------------------
# MAIN PROCESSOR
# -----------------------------
def process_file(file_path, output_dir):
    filename = os.path.basename(file_path)
    name, ext = os.path.splitext(filename)

    try:
        if ext.lower() == ".docx":
            text = process_docx(file_path)

        elif ext.lower() == ".pdf":
            text = process_pdf(file_path)

        else:
            return

        # Save as markdown (BEST for Copilot)
        output_path = os.path.join(output_dir, name + ".md")

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(text)

        print(f"✅ Processed: {filename}")

    except Exception as e:
        print(f"❌ Error processing {filename}: {e}")


# -----------------------------
# AUTO PROCESS FOLDER
# -----------------------------
def process_folder(input_dir, output_dir):
    os.makedirs(output_dir, exist_ok=True)

    for file in os.listdir(input_dir):
        if file.endswith((".pdf", ".docx")):
            process_file(os.path.join(input_dir, file), output_dir)


# -----------------------------
# RUN
# -----------------------------
if __name__ == "__main__":
    process_folder("input_docs", "docs")