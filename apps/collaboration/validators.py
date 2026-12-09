import magic
import zipfile

from pathlib import Path
from rest_framework.exceptions import ValidationError


ALLOWED_MIME_TYPES = {
    ".pdf": ["application/pdf"],
    ".png": ["image/png"],
    ".jpg": ["image/jpeg"],
    ".jpeg": ["image/jpeg"],
    ".txt": ["text/plain"],
    ".doc": ["application/msword"],
    ".xls": ["application/vnd.ms-excel"],
    ".docx": [
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ],
    ".xlsx": [
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    ],
}


def validate_attachment_content(uploaded_file):
    extension = Path(uploaded_file.name).suffix.lower()

    if extension not in ALLOWED_MIME_TYPES:
        raise ValidationError("File extension is not allowed.")

    file_content = uploaded_file.read(2048)
    uploaded_file.seek(0)

    detected_mime = magic.from_buffer(file_content, mime=True)

    # DOCX and XLSX are ZIP-based formats.
    if extension in [".docx", ".xlsx"]:
        uploaded_file.seek(0)

        try:
            with zipfile.ZipFile(uploaded_file) as archive:
                names = archive.namelist()

                if "[Content_Types].xml" not in names:
                    raise ValidationError("Invalid Office document.")

                if extension == ".docx" and "word/document.xml" not in names:
                    raise ValidationError("Invalid DOCX document.")

                if extension == ".xlsx" and "xl/workbook.xml" not in names:
                    raise ValidationError("Invalid XLSX document.")

        except zipfile.BadZipFile:
            raise ValidationError("Invalid Office document.")

        finally:
            uploaded_file.seek(0)

        return

    if detected_mime not in ALLOWED_MIME_TYPES[extension]:
        raise ValidationError("File content does not match its extension.")

    uploaded_file.seek(0)