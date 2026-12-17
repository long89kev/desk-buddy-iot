param()
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    New-Item -ItemType Directory -Force build | Out-Null
    & pdflatex -disable-installer -interaction=nonstopmode -halt-on-error -output-directory=build main.tex
    if ($LASTEXITCODE -ne 0) { throw 'First LaTeX pass failed.' }
    & bibtex build/main
    if ($LASTEXITCODE -ne 0) { throw 'Bibliography generation failed.' }
    1..2 | ForEach-Object {
        & pdflatex -disable-installer -interaction=nonstopmode -halt-on-error -output-directory=build main.tex
        if ($LASTEXITCODE -ne 0) { throw 'LaTeX reference pass failed.' }
    }
    $destination = Join-Path $PSScriptRoot '../output/pdf/DeskBuddy-IoT-Report-Draft.pdf'
    New-Item -ItemType Directory -Force (Split-Path $destination) | Out-Null
    Copy-Item -LiteralPath 'build/main.pdf' -Destination $destination -Force
    Write-Output "Report built: $destination"
} finally {
    Pop-Location
}
