param(
    [string]$OrigCsv = "agents\blog_writer\data\pautas_proximo.csv",
    [string]$ResultsCsv = "agents\blog_writer\data\batch_results.csv",
    [double]$IntervalHours = 24,
    [int]$Delay = 8,
    [int]$PastOffsetDays = 10
)

$pyExe = ".\.venv\Scripts\python.exe"
$pyScript = "agents\blog_writer\retry_errors.py"

foreach ($line in (& $pyExe $pyScript plan $OrigCsv $ResultsCsv $IntervalHours $PastOffsetDays)) {
    if ($line -like "GROUP|*") {
        $p = $line -split '\|', 6
        Write-Host "=== Reprocessando Grupo $($p[1]) ($($p[2])) em $($p[4]) ===" -ForegroundColor Cyan
        & $pyExe -m agents.blog_writer.src.main --csv $p[2] --output-csv $p[3] --delay $Delay --schedule-start $p[4] --schedule-interval $p[5]
        & $pyExe $pyScript sync $ResultsCsv $p[3]
    } else {
        Write-Host $line
    }
}
