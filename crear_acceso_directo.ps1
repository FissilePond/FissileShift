# Crea un acceso directo en el Escritorio hacia iniciar_fissileshift.bat
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$bat = Join-Path $root "iniciar_fissileshift.bat"
$desktop = [Environment]::GetFolderPath("Desktop")
$lnkPath = Join-Path $desktop "FissileShift.lnk"

$w = New-Object -ComObject WScript.Shell
$lnk = $w.CreateShortcut($lnkPath)
$lnk.TargetPath = $bat
$lnk.WorkingDirectory = $root
$lnk.WindowStyle = 7
$lnk.Description = "Abrir FissileShift (horario de la sucursal)"
$lnk.Save()

Write-Host "Acceso directo creado en: $lnkPath"
