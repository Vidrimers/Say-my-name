$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$ws = New-Object -ComObject WScript.Shell
# Target is start.vbs itself (not wscript.exe) so "Open file location"
# opens the app folder instead of System32. Windows runs .vbs via the
# standard association, so no explicit wscript.exe is needed.
$target = Join-Path $root 'start.vbs'
$arg = ''
$iconFile = Join-Path $root 'app\app.ico'
$icon = $iconFile + ',0'
$desc = 'SAY MY NAME (Whisper) silent launch'

function Make-Lnk($path) {
    # recreate the link when app.ico is newer than the link itself
    $iconChanged = $false
    if ((Test-Path $path) -and (Test-Path $iconFile)) {
        $iconChanged = (Get-Item $iconFile).LastWriteTime -gt (Get-Item $path).LastWriteTime
    }
    if ((Test-Path $path) -and -not $iconChanged) {
        $old = $ws.CreateShortcut($path)
        if ($old.TargetPath -ieq $target) {
            Write-Output "lnk ok -> $path"
            return $false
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
    return $true
}

$changed = $false
if (Make-Lnk (Join-Path $root 'SAY MY NAME.lnk')) { $changed = $true }

# Desktop (handles OneDrive redirect)
$desktop = [Environment]::GetFolderPath('Desktop')
if ($desktop -and (Test-Path $desktop)) {
    if (Make-Lnk (Join-Path $desktop 'SAY MY NAME.lnk')) { $changed = $true }
} else {
    Write-Output 'desktop not found'
}

# Windows caches shortcut icons by the icon SOURCE path (app\app.ico),
# not by the shortcut file — deleting and recreating the .lnk does not
# help. Clear the cache and tell Explorer to re-extract the icons.
if ($changed) {
    try {
        Start-Process 'ie4uinit.exe' -ArgumentList '-ClearIconCache' -WindowStyle Hidden
        Write-Output 'icon cache cleared'
    } catch {}
    try {
        # SHCNE_ASSOCCHANGED: drop Explorer's in-memory icons for a redraw
        $sig = '[DllImport("shell32.dll")] public static extern void SHChangeNotify(uint wEventId, uint uFlags, IntPtr dwItem1, IntPtr dwItem2);'
        $sh = Add-Type -MemberDefinition $sig -Name ShellNotify -Namespace Win32 -PassThru
        $sh::SHChangeNotify(0x08000000, 0x0000, [IntPtr]::Zero, [IntPtr]::Zero)
    } catch {}
}
