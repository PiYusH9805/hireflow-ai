"""Bounded extraction; preserves PDF page and DOCX paragraph/table references."""
from io import BytesIO
from pathlib import PurePath
from zipfile import ZipFile, BadZipFile

from docx import Document
from pypdf import PdfReader

from hireflow.schemas.resumes import WorkflowError

MAX_BYTES = 5 * 1024 * 1024
MAX_TEXT = 60000


def extract_resume(filename: str, content: bytes) -> dict:
    name = PurePath(filename.replace('\\', '/')).name
    suffix = PurePath(name).suffix.lower()
    if not content or len(content) > MAX_BYTES:
        raise WorkflowError('Upload a non-empty resume no larger than 5 MB.')
    if suffix not in ('.pdf', '.docx'):
        raise WorkflowError('Use a PDF or DOCX resume.')
    blocks, warnings = [], []
    try:
        if suffix == '.pdf':
            if not content.startswith(b'%PDF-'):
                raise WorkflowError('The file extension says PDF, but its contents are not a PDF.')
            pdf = PdfReader(BytesIO(content))
            if pdf.is_encrypted:
                raise WorkflowError('Password-protected PDFs are not supported. Upload an unlocked copy.')
            if len(pdf.pages) > 20:
                raise WorkflowError('Use a resume with at most 20 pages.')
            for page_number, page in enumerate(pdf.pages, 1):
                text = (page.extract_text() or '').strip()
                if text:
                    blocks.append({'id': f'p{page_number}', 'label': f'Page {page_number}', 'text': text})
                else:
                    if page.get_contents() is None and not page.get('/Annots'):
                        warnings.append(f'Page {page_number} has no content stream or annotations and was skipped as blank.')
                    else:
                        warnings.append(f'Page {page_number} has no extractable text. It may be blank or image-based; inspect the original before screening. Image-based text needs OCR.')
        else:
            with ZipFile(BytesIO(content)) as archive:
                info = archive.infolist()
                if len(info) > 2000 or sum(item.file_size for item in info) > 25 * 1024 * 1024:
                    raise WorkflowError('DOCX expanded size is too large.')
                if 'word/document.xml' not in archive.namelist():
                    raise WorkflowError('This file is not a supported Word document.')
                if any('vbaProject' in item.filename for item in info):
                    raise WorkflowError('Macro-enabled documents are not accepted.')
            document = Document(BytesIO(content))
            for number, element in enumerate(document.iter_inner_content(), 1):
                if hasattr(element, 'rows'):
                    text = '\n'.join(' | '.join(cell.text for cell in row.cells) for row in element.rows)
                else:
                    text = element.text
                if text.strip():
                    blocks.append({'id': f'b{number}', 'label': f'Body block {number}', 'text': text.strip()})
            warnings.append('DOCX body paragraphs and tables extracted; text boxes, images, headers and footers may be omitted. Check the preview.')
    except WorkflowError:
        raise
    except Exception:
        raise WorkflowError('This document could not be read. Re-export it as a text-based PDF or DOCX.') from None
    total = sum(len(item['text']) for item in blocks)
    if total < 20:
        raise WorkflowError('No usable resume text found. Scanned resumes need OCR, which is not enabled yet.')
    if total > MAX_TEXT:
        raise WorkflowError('Extracted text exceeds 60,000 characters. Upload a shorter resume.')
    return {'filename': name[:200], 'blocks': blocks, 'warnings': warnings, 'characters': total}
