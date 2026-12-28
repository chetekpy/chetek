# Crea (o actualiza) la tarea de Windows "Chetek - precios Tupi": martes y viernes a las 05:00 corre
# tupi-y-pagina.cmd (en la carpeta de arriba del repositorio): lee Tupi con herramientas/tupi_pc.py y, si salió bien,
# pide a GitHub rehacer la página. Si a esa hora la PC está apagada, Windows la corre apenas se prende; no la despierta.
# Para sacarla:  Unregister-ScheduledTask -TaskName "Chetek - precios Tupi" -Confirm:$false
$repo = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repo ".venv\Scripts\python.exe"
$lanzador = Join-Path (Split-Path -Parent $repo) "tupi-y-pagina.cmd"
foreach ($f in $python, $lanzador) { if (-not (Test-Path $f)) { throw "No encuentro $f" } }

$accion = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"`"$lanzador`"`"" -WorkingDirectory $repo
$cuando = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Tuesday, Friday -At 5am
$ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 2) `
    -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 15)
Register-ScheduledTask -TaskName "Chetek - precios Tupi" -Action $accion -Trigger $cuando -Settings $ajustes `
    -Description "Lee los precios de Tupi y los sube a GitHub (rama datos) y rehace la página de Chetek." -Force |
    Select-Object TaskName, State
