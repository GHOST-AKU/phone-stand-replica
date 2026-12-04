param(
  [int]$Port = 5173
)

$ErrorActionPreference = "Stop"

$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
$pythonPath = if ($pythonCommand) { $pythonCommand.Path } else { $null }

if (-not $pythonPath) {
  $bundledPython = "C:\Users\GHOST_AKU\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
  if (Test-Path -LiteralPath $bundledPython) {
    $pythonPath = $bundledPython
  }
}

if (-not $pythonPath) {
  throw "找不到 Python。请安装 Python 3，或使用任意本地静态 HTTP 服务器打开 index.html。"
}

Set-Location -LiteralPath $PSScriptRoot
Write-Host "单轴跟踪演示: http://localhost:$Port"
Write-Host "按 Ctrl+C 停止服务器。"
& $pythonPath -m http.server $Port --bind 127.0.0.1

