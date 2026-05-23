# Dev: batch-convert `samples/`

Uses the converter from `src/` in your working tree (no need to reinstall the `pdf2md` shim after edits). The default path creates one Docling converter for the whole batch, so model loading is shared across all PDFs in the run. Outputs sit next to each PDF as `.md`; those files are gitignored under `samples/`.

From the repo root:

```bash
python3 -m venv ~/.venv/pdf-to-markdown
source ~/.venv/pdf-to-markdown/bin/activate
pip install -e .
python scripts/convert_samples_pdf2md.py
```

On Windows (`cmd`): replace the activate step with `%USERPROFILE%\.venv\pdf-to-markdown\Scripts\activate.bat`. On PowerShell: `%USERPROFILE%\.venv\pdf-to-markdown\Scripts\Activate.ps1`.

Dry run (prints planned actions only, no imports):

```bash
python scripts/convert_samples_pdf2md.py --dry-run
```

To run the installed `pdf2md` executable instead:

```bash
python scripts/convert_samples_pdf2md.py --via-cli
```

`--via-cli` starts a fresh `pdf2md` process for every file, so it is useful for testing the installed command but slower for bulk conversion.
