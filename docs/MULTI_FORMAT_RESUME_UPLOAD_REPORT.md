# Multi-format resume upload

## Delivered

- Added content-signature and size/container checks for PDF, DOCX, legacy DOC, TXT, JPEG, and PNG uploads.
- Added TXT decoding for UTF-8 (including BOM), UTF-16, and Windows-1252, with binary and empty-text rejection.
- Added local Tesseract image OCR with orientation correction, bounded image dimensions, timeout handling, and actual word-confidence reporting.
- PDF OCR is limited to sparse pages and merged in original page order. The configured page limit is enforced instead of silently skipping pages.
- Legacy DOC uses LibreOffice headless conversion in an isolated temporary profile and directory with a timeout. If LibreOffice is unavailable, the user sees setup guidance.
- Upload choices reflect available local capabilities. OCR metadata and warnings are retained; extracted source text and corrected ATS text are stored separately.
- Added a correction flow before the first ATS run. Once evaluations exist, the version is locked so saved report evidence stays consistent.
- Added an additive migration for existing resume tables. It preserves rows and is safe to run repeatedly.

## Validation and limitations

The backend suite passes. OCR is mocked only where unit tests need deterministic behavior; a live OCR integration check is skipped when the Tesseract executable is absent. DOC conversion is similarly conditional on LibreOffice. Local PDF/DOCX extraction and the additional TXT paths are covered by the project tests.

For TXT and image sources, visual page layout is not present in extracted text. Existing ATS scoring remains unchanged; formatting checks are text-based heuristics and cannot judge the original visual layout for those formats. OCR confidence is only reported when Tesseract supplies word confidence values.

## Windows setup

1. Tesseract OCR: install the Windows build linked from the [official Tesseract installation documentation](https://tesseract-ocr.github.io/tessdoc/Installation). If auto-detection does not find it, set `TESSERACT_CMD` in `backend/.env` to the full `tesseract.exe` path and restart.
2. DOC conversion: install [LibreOffice](https://www.libreoffice.org/download/). If `soffice.exe` is not on PATH, set `LIBREOFFICE_PATH` in `backend/.env` to its full path and restart.
3. Preserve existing data and add the metadata columns from the `backend` directory:

   ```powershell
   ..\..\.venv\Scripts\python.exe -m flask --app run upgrade-db
   ```

4. Run the application as usual. The Upload page displays formats enabled on the current machine.
