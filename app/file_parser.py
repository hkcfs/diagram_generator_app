import io
from docx import Document
import openpyxl

def parse_txt(file_content_bytes):
    """Parses text from a .txt file's byte content."""
    return file_content_bytes.decode('utf-8', errors='ignore')

def parse_docx(file_content_bytes):
    """Parses text from a .docx file's byte content."""
    try:
        doc = Document(io.BytesIO(file_content_bytes))
        full_text = []
        for para in doc.paragraphs:
            full_text.append(para.text)
        # Consider tables too if necessary
        # for table in doc.tables:
        #     for row in table.rows:
        #         for cell in row.cells:
        #             full_text.append(cell.text)
        return '\n'.join(full_text)
    except Exception as e:
        print(f"Error parsing DOCX: {e}")
        return ""

def parse_xlsx(file_content_bytes):
    """Parses text from an .xlsx file's byte content."""
    try:
        workbook = openpyxl.load_workbook(io.BytesIO(file_content_bytes))
        full_text = []
        for sheet_name in workbook.sheetnames:
            sheet = workbook[sheet_name]
            for row in sheet.iter_rows():
                row_text = []
                for cell in row:
                    if cell.value is not None:
                        row_text.append(str(cell.value))
                if row_text:
                    full_text.append('\t'.join(row_text)) # Join cells with tab, rows with newline
        return '\n'.join(full_text)
    except Exception as e:
        print(f"Error parsing XLSX: {e}")
        return ""