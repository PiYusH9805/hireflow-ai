$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath ".venv\Scripts\python.exe")) {
    throw "Run the setup commands in README.md first."
}
& ".\.venv\Scripts\python.exe" -m streamlit run app.py
if ($LASTEXITCODE -ne 0) { throw "Streamlit stopped with an error. Check the output above." }
