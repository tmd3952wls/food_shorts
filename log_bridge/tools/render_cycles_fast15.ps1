param(
    [int]$FStep = 3,
    [int]$Samples = 20,
    [int]$ResPct = 50
)
$ErrorActionPreference = "Stop"
$blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
$script = "C:\Users\tmd39\Desktop\factory_shorts\log_bridge\tools\build_preview15_cycles_photoreal.py"
$compose = "C:\Users\tmd39\Desktop\factory_shorts\log_bridge\tools\compose_cycles_preview.py"
$blendFile = "C:\Users\tmd39\Desktop\factory_shorts\log_bridge\preview15\renders_cycles\photoreal_drone15.blend"
$framesDir = "C:\Users\tmd39\Desktop\factory_shorts\log_bridge\preview15\renders_cycles\frames_fast"
$outMp4 = "C:\Users\tmd39\Desktop\factory_shorts\log_bridge\preview15\외나무다리_15초_실사Cycles드론_저화질프리뷰.mp4"

if (Test-Path $framesDir) { Remove-Item "$framesDir\f_*.jpg" -Force -ErrorAction SilentlyContinue }
New-Item -ItemType Directory -Force -Path $framesDir | Out-Null

# 2개 병렬 RTX 4060 OptiX 프로세스로 1..910 프레임을 반씩 분담 렌더링 (GPU 유휴 시간 0%!)
$mid = 454
$w2Start = 1 + ([math]::Floor(($mid - 1) / $FStep) + 1) * $FStep
$log1 = Join-Path $framesDir "worker1.log"
$log2 = Join-Path $framesDir "worker2.log"

$t0 = Get-Date
$p1 = Start-Process -FilePath $blender -ArgumentList @("-b", "--factory-startup", "-P", $script, "--", "--mode", "render_range", "--blend", $blendFile, "--out", $framesDir, "--samples", "$Samples", "--res-pct", "$ResPct", "--f-start", "1", "--f-end", "$mid", "--f-step", "$FStep") -NoNewWindow -PassThru -RedirectStandardOutput $log1
$p2 = Start-Process -FilePath $blender -ArgumentList @("-b", "--factory-startup", "-P", $script, "--", "--mode", "render_range", "--blend", $blendFile, "--out", $framesDir, "--samples", "$Samples", "--res-pct", "$ResPct", "--f-start", "$w2Start", "--f-end", "910", "--f-step", "$FStep") -NoNewWindow -PassThru -RedirectStandardOutput $log2

Wait-Process -Id $p1.Id, $p2.Id
$dt = ((Get-Date) - $t0).TotalSeconds
$cnt = (Get-ChildItem "$framesDir\f_*.jpg").Count
Write-Host "[PARALLEL CYCLES DONE] Rendered $cnt frames in $([math]::Round($dt, 1))s"

if ($p1.ExitCode -ne 0 -or $p2.ExitCode -ne 0) {
    throw "Worker failed: p1=$($p1.ExitCode), p2=$($p2.ExitCode)"
}

python $compose --frames-dir $framesDir --f-step $FStep --out-mp4 $outMp4 --interpolate-60
if ($LASTEXITCODE -ne 0) { throw "Compose failed" }
Write-Host "[ALL READY] $outMp4"
