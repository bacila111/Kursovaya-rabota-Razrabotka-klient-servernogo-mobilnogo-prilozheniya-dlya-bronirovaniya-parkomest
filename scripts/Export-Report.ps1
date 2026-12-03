param([Parameter(Mandatory=$true)][string]$InputDocx, [Parameter(Mandatory=$true)][string]$OutputPdf)
$ErrorActionPreference = 'Stop'
$reportDocPath = (Resolve-Path -LiteralPath $InputDocx).Path
$reportPdfPath = [IO.Path]::GetFullPath($OutputPdf)
$reportWord = New-Object -ComObject Word.Application
if ($reportWord.Documents.Count -ne 0) { throw 'Word instance has open documents' }
$reportWord.Visible = $false
$reportWord.DisplayAlerts = 0
$reportDoc = $null
try {
    $reportDoc = $reportWord.Documents.Open($reportDocPath, $false, $false)
    $reportDoc.Fields.Update() | Out-Null
    foreach ($reportToc in $reportDoc.TablesOfContents) {
        $reportToc.Update()
        $reportToc.Range.Font.Name = 'Times New Roman'
        $reportToc.Range.Font.Size = 12
        $reportToc.Range.ParagraphFormat.LineSpacingRule = 0
        $reportToc.Range.ParagraphFormat.SpaceBefore = 0
        $reportToc.Range.ParagraphFormat.SpaceAfter = 0
    }
    $reportDoc.Repaginate()
    foreach ($reportToc in $reportDoc.TablesOfContents) { $reportToc.UpdatePageNumbers() }
    $reportDoc.Save()
    $reportDoc.ExportAsFixedFormat($reportPdfPath, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false)
    Write-Output ('Pages: ' + $reportDoc.ComputeStatistics(2))
} finally {
    if ($reportDoc) { $reportDoc.Close(0) }
    $reportWord.Quit()
    [Runtime.InteropServices.Marshal]::ReleaseComObject($reportWord) | Out-Null
}
