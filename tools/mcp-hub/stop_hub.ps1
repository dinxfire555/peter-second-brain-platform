$lockPath = "hub.lock"
if (Test-Path $lockPath) {
    try {
        $lock = Get-Content $lockPath | ConvertFrom-Json
        $proc = Get-Process -Id $lock.pid -ErrorAction SilentlyContinue
        
        # Double validation: ProcessName must be "node" and StartTime must match (within 10s)
        if ($proc -and $proc.ProcessName -match "node" -and [Math]::Abs(($proc.StartTime - [DateTime]$lock.startedAt).TotalSeconds) -lt 10) {
            Write-Host "[Hub] Stopping Hub process (PID: $($lock.pid))..."
            Stop-Process -Id $lock.pid -Force
            Remove-Item $lockPath -Force
            Write-Host "[Hub] Hub stopped and lock file removed."
        } else {
            Write-Host "[Hub] Stale lock file detected (Process mismatch or PID reused). Cleaning up lock file..."
            Remove-Item $lockPath -Force
        }
    } catch {
        Write-Host "[Hub] Error reading lock file. Cleaning up..."
        Remove-Item $lockPath -Force
    }
} else {
    Write-Host "[Hub] No hub.lock found. Hub is likely not running."
}
