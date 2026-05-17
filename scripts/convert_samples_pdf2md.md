# Dev: batch-convert `samples/`

Uses the converter from `src/` in your working tree (no need to reinstall the `pdf2md` shim after edits). Outputs sit next to each PDF as `.md`; those files are gitignored under `samples/`.

From the repo root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
python scripts/convert_samples_pdf2md.py
```

On Windows (`cmd`): replace the activate step with `.venv\Scripts\activate.bat`. On PowerShell: `.venv\Scripts\Activate.ps1`.

Dry run (prints planned actions only, no imports):

```bash
python scripts/convert_samples_pdf2md.py --dry-run
```

To run the installed `pdf2md` executable instead:

```bash
python scripts/convert_samples_pdf2md.py --via-cli
```
