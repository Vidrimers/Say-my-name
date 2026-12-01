$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$ws = New-Object -ComObject WScript.Shell
# Target is start.vbs itself (not wscript.exe) so "Open file location"
# opens the app folder instead of System32. Windows runs .vbs via the
# standard association, so no explicit wscript.exe is needed.
$target = Join-Path $root 'start.vbs'
$arg = ''
$icon = (Join-Path $root 'app\app.ico') + ',0'
$desc = 'SAY MY NAME (Whisper) silent launch'

function Make-Lnk($path) {
    # keep an up-to-date link untouched (preserves user customizations)
    if (Test-Path $path) {
        $old = $ws.CreateShortcut($path)
        if ($old.TargetPath -ieq $target) {
            Write-Output "lnk ok -> $path"
            return
        }
    }
    $lnk = $ws.CreateShortcut($path)
    $lnk.TargetPath = $target
    $lnk.Arguments = $arg
    $lnk.WorkingDirectory = $root
    $lnk.IconLocation = $icon
    $lnk.Description = $desc
    $lnk.Save()
    Write-Output "lnk -> $path"
}

Make-Lnk (Join-Path $root 'SAY MY NAME.lnk')

# Desktop (handles OneDrive redirect)
$desktop = [Environment]::GetFolderPath('Desktop')
if ($desktop -and (Test-Path $desktop)) {
    Make-Lnk (Join-Path $desktop 'SAY MY NAME.lnk')
} else {
    Write-Output 'desktop not found'
}
