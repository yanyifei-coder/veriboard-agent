# VeriBoard EDA CLI 会话助手（Windows PowerShell）
# 供宿主 Agent 按需调用：封装 lceda-pro.exe 的可靠调用模式。
# 已验证教训（热身 + VeriBoard 实战沉淀）：
#   1. CLI stdout 必须用文件重定向（管道/直接捕获会挂起或为空）
#   2. lceda-pro.exe 是启动器：父进程秒退，真实 CLI 子进程可能 15~30s 后才写 JSON
#   3. 同一时刻只应有一个编辑器实例在引导，否则日志文件锁冲突（EPERM 弹窗）

param(
    [Parameter(Mandatory = $true)][string]$Command,   # Raw | Open | Doctor | ModeQuery | SessionList
    [string]$Exe = 'D:\Program Files\lceda-pro\lceda-pro.exe',
    [string]$Arguments = '',
    [string]$ProjectPath = '',
    [int]$TimeoutSec = 120,
    [int]$SettleSec = 45,
    [string]$OutFile = ''
)

$ErrorActionPreference = 'Stop'

function Invoke-LcedaRaw {
    param([string[]]$CliArgs, [int]$Timeout = 120, [double]$Settle = 45.0)
    $td = Join-Path $env:TEMP ("vb-cli-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
    New-Item -ItemType Directory -Force -Path $td | Out-Null
    $outPath = Join-Path $td 'out.txt'
    $errPath = Join-Path $td 'err.txt'
    $p = Start-Process -FilePath $Exe -ArgumentList $CliArgs -PassThru -WindowStyle Hidden `
        -RedirectStandardOutput $outPath -RedirectStandardError $errPath
    if (-not $p.WaitForExit($Timeout * 1000)) {
        try { $p.Kill() } catch { }
        throw "CLI_TIMEOUT: $($CliArgs -join ' ') 超时 ${Timeout}s"
    }
    # 等待输出落定：launcher 父进程秒退，子进程可能延迟写 JSON
    $deadline = (Get-Date).AddSeconds($Settle)
    $last = ''
    while ((Get-Date) -lt $deadline) {
        try {
            $data = [IO.File]::ReadAllText($outPath)
            if ($data.Trim()) {
                try { $null = $data.Trim() | ConvertFrom-Json; break } catch { }
                if ($data -eq $last) { break }   # 稳定的非 JSON 输出
                $last = $data
            }
        } catch { }
        Start-Sleep -Milliseconds 300
    }
    $out = [IO.File]::ReadAllText($outPath)
    Remove-Item $td -Recurse -Force -ErrorAction SilentlyContinue
    return $out
}

switch ($Command) {
    'Raw' {
        if (-not $Arguments) { throw 'Raw 需要 -Arguments' }
        $args2 = $Arguments -split ' '
        Invoke-LcedaRaw -CliArgs $args2 -Timeout $TimeoutSec -Settle $SettleSec
    }
    'Doctor' { Invoke-LcedaRaw -CliArgs @('doctor') -Timeout $TimeoutSec -Settle 45 }
    'ModeQuery' { Invoke-LcedaRaw -CliArgs @('mode', 'query') -Timeout $TimeoutSec -Settle 45 }
    'SessionList' { Invoke-LcedaRaw -CliArgs @('session', 'list') -Timeout $TimeoutSec -Settle 45 }
    'Open' {
        if (-not $ProjectPath) { throw 'Open 需要 -ProjectPath' }
        Invoke-LcedaRaw -CliArgs @('open', '--path', $ProjectPath) -Timeout ([Math]::Max($TimeoutSec, 180)) -Settle 45
    }
    default { throw "未知命令: $Command" }
}
