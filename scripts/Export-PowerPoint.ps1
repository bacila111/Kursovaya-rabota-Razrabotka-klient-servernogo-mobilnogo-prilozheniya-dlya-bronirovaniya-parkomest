param([Parameter(Mandatory=$true)][string]$InputPptx, [Parameter(Mandatory=$true)][string]$OutputPdf)
$ErrorActionPreference='Stop'
$inPath=(Resolve-Path -LiteralPath $InputPptx).Path
$outPath=[IO.Path]::GetFullPath($OutputPdf)
$pp=New-Object -ComObject PowerPoint.Application
if($pp.Presentations.Count -ne 0) { throw 'Получен экземпляр PowerPoint с открытыми презентациями; экспорт остановлен' }
$deck=$null
try {
    $deck=$pp.Presentations.Open($inPath,-1,0,0)
    $deck.SaveAs($outPath,32)
    Write-Output ('Slides: '+$deck.Slides.Count)
} finally {
    if($deck){$deck.Close()}
    $pp.Quit()
    [Runtime.InteropServices.Marshal]::ReleaseComObject($pp) | Out-Null
}
