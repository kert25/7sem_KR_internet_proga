param(
    [Parameter(Mandatory = $true)][string]$Docx,
    [Parameter(Mandatory = $true)][string]$Pdf
)

# Refresh Word fields (table of contents, page numbers), compact the TOC styles,
# save the document and export a PDF copy used for visual verification.
# The compaction/update cycle runs twice: the first pass creates the TOC styles,
# the second pass applies the compact formatting to the regenerated field.

$ErrorActionPreference = 'Stop'

# Word открывает относительные пути от собственного рабочего каталога, а не от
# каталога вызывающего: превращаем пути в абсолютные относительно корня проекта.
$ProjectRoot = Split-Path -Parent $PSScriptRoot
function Resolve-ProjectPath([string]$Value) {
    if ([System.IO.Path]::IsPathRooted($Value)) { return $Value }
    return [System.IO.Path]::GetFullPath((Join-Path $ProjectRoot $Value))
}
$Docx = Resolve-ProjectPath $Docx
$Pdf = Resolve-ProjectPath $Pdf


$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0

try {
    $document = $word.Documents.Open($Docx, $false, $false)

    for ($pass = 0; $pass -lt 2; $pass++) {
        foreach ($paragraph in $document.Paragraphs) {
            $styleName = $paragraph.Style.NameLocal
            if ($styleName -match '^(Оглавление|TOC)') {
                try {
                    $paragraph.Style.Font.Size = 12
                    $paragraph.Style.ParagraphFormat.LineSpacingRule = 0
                    $paragraph.Style.ParagraphFormat.SpaceAfter = 0
                    $paragraph.Style.ParagraphFormat.SpaceBefore = 0
                    $paragraph.Style.ParagraphFormat.FirstLineIndent = 0
                    $paragraph.Style.ParagraphFormat.LeftIndent = 0
                }
                catch {
                    # Style is protected; leave it as is.
                }
            }
        }
        $document.Fields.Update() | Out-Null
        foreach ($toc in $document.TablesOfContents) {
            $toc.Update()
        }
    }

    $document.Repaginate()
    $pages = $document.ComputeStatistics(2)
    $words = $document.ComputeStatistics(0)
    $document.Save()
    $document.SaveAs2($Pdf, 17)
    $document.Close($false)
    Write-Output "pages=$pages words=$words"
}
finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
