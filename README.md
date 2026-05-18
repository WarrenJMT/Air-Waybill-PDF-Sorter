# PDF Scanner V2

PDF Scanner V2 is a Python-based PDF sorting tool for air waybill (AWB) documents. It scans PDF files, reads each page with OCR, detects AWB numbers, and saves each page into a sorted folder named after the detected AWB.

The goal is simple: place unsorted PDF files into the input folder, run the scanner, and collect organized PDFs from the output folder.

## What It Does

- Reads PDF files from the `pdfs` folder.
- Converts each PDF page into an image using Poppler.
- Improves image contrast before OCR for better text recognition.
- Uses PaddleOCR to extract text from each page.
- Searches the OCR text for supported AWB number formats.
- Saves each page as a separate PDF inside `sorted/<AWB number>/`.
- Sends pages with no detected AWB to `sorted/uncategorized/`.
- Stores processing results in the local SQLite database `awb.db`.

## Project Structure

```text
PDF Scanner v2/
├── main.py                 # Main scanner script
├── temp.py                 # OCR testing script
├── requirements.txt        # Python package list
├── .gitignore              # Keeps generated files and dependencies out of Git
├── pdfs/                   # Place input PDF files here
├── sorted/                 # Sorted PDF pages are saved here
├── output/                 # OCR/output artifacts generated during processing
└── README.md               # Project documentation
```

## Requirements

PDF Scanner V2 is designed to run on Windows with Python installed.

Required Python packages:

- `paddleocr`
- `pdf2image`
- `Pillow`
- `tqdm`

Poppler is also required for PDF-to-image conversion. It is not included in this repository so the project stays lightweight for GitHub.

You can provide Poppler in either of these ways:

- Install Poppler and add its `bin` folder to your system `PATH`.
- Set a `POPPLER_PATH` environment variable that points to the Poppler `bin` folder.
- Place a local Poppler folder at `poppler-25.07.0/Library/bin` if you prefer the original bundled layout.

## Setup

1. Open a terminal in the project folder:

   ```powershell
   cd "C:\Users\warre\IdeaProjects\PDF Scanner v2"
   ```

2. Create a virtual environment:

   ```powershell
   python -m venv .venv
   ```

3. Activate the virtual environment:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

4. Install the required Python packages:

   ```powershell
   pip install -r requirements.txt
   ```

5. Install or configure Poppler.

   If Poppler is not already on your system `PATH`, set `POPPLER_PATH` before running the scanner:

   ```powershell
   $env:POPPLER_PATH = "C:\path\to\poppler\Library\bin"
   ```

## How To Use

1. Copy the PDF files you want to scan into the `pdfs` folder.

2. Run the scanner:

   ```powershell
   python main.py
   ```

3. Wait for processing to finish. The terminal will show progress and debug messages.

4. Open the `sorted` folder to view the results.

## Output

When an AWB number is found, the page is saved in a folder named after that AWB number.

Example:

```text
sorted/
└── 123-12345678/
    └── original_file_page1.pdf
```

When no AWB number is found, the page is saved here:

```text
sorted/
└── uncategorized/
    └── original_file_page1.pdf
```

Each page is saved as its own PDF. A multi-page source PDF can therefore produce multiple output PDF files.

## Supported AWB Detection

The scanner looks for AWB numbers using approved airline prefixes configured in `main.py`.

Supported examples include:

```text
123-12345678
123 1234 5678
AWB 123-1234-5678
A.W.B. 123 1234 5678
```

If a page contains more than one AWB number, the scanner uses the first match found in the OCR text.

## Configuration

The main settings are near the top of `main.py`:

```python
PDF_FOLDER = "pdfs"
SORTED_FOLDER = "sorted"
DB_NAME = "awb.db"
LANG = "eng"
DPI = 300
```

Common changes:

- Change `PDF_FOLDER` if input PDFs should come from another folder.
- Change `SORTED_FOLDER` if sorted files should be written somewhere else.
- Add or remove AWB prefixes in the `PREFIXES` list.
- Adjust `DPI` if OCR quality or processing speed needs tuning.

Higher DPI can improve OCR quality, but it usually makes processing slower.

## Database

Processing results are stored in `awb.db`, a local SQLite database.

The `documents` table stores:

- `identifier`: the detected AWB number, or empty if no AWB was found.
- `file_path`: the sorted output file path.

The database is created automatically when `main.py` runs.

## Troubleshooting

### No PDFs were found

Make sure your files are inside the `pdfs` folder and have a `.pdf` extension.

### Output goes to `uncategorized`

This usually means OCR did not detect a supported AWB number. Check that:

- The PDF page is clear and readable.
- The AWB number uses a supported prefix from the `PREFIXES` list.
- The number is not handwritten, heavily blurred, rotated, or cut off.

### Poppler conversion fails

Make sure Poppler is installed and available. The scanner checks for Poppler in this order:

1. The `POPPLER_PATH` environment variable.
2. A local `poppler-25.07.0/Library/bin` folder.
3. Your system `PATH`.

### PaddleOCR takes a long time on first run

The first run can take longer because PaddleOCR may initialize or download OCR model files. Later runs are usually faster.

### PowerShell blocks virtual environment activation

If PowerShell prevents activation, run:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then activate the environment again:

```powershell
.\.venv\Scripts\Activate.ps1
```

## Development Notes

- `main.py` is the production scanner script.
- `temp.py` is a small OCR test script and is not required for normal use.
- Temporary image files such as `temp_page.png` may be created during OCR.
- Generated folders such as `sorted` and `output` can be cleared when you want a fresh run.
- Do not commit local PDFs, generated output, databases, virtual environments, wheels, or third-party binaries.

## Recommended Workflow

1. Clear or review the existing `sorted` folder if needed.
2. Add new PDFs to `pdfs`.
3. Run `python main.py`.
4. Review `sorted`.
5. Check `sorted/uncategorized` for pages that need manual review.

## License

No license file is currently included in this project. Add a license before sharing or distributing the project outside your organization.
