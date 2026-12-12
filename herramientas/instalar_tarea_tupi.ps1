# Crea (o actualiza) la tarea de Windows "Chetek - precios Tupi": corre herramientas/tupi_pc.py
# lunes y jueves a las 20:00 (la noche antes de las recolecciones de martes y viernes 00:01).
# Si a esa hora la PC está apagada o suspendida, Windows la corre apenas se prende.
# Para sacarla:  Unregister-ScheduledTask -TaskName "Chetek - precios Tupi" -Confirm:$false
$repo = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repo ".venv\Scripts\python.exe"
$script = Join-Path $repo "herramientas\tupi_pc.py"
if (-not (Test-Path $python)) { throw "No encuentro $python" }

$accion = New-ScheduledTaskAction -Execute $python -Argument "`"$script`"" -WorkingDirectory $repo
$cuando = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday, Thursday -At 8pm
$ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 2) `
    -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskName "Chetek - precios Tupi" -Action $accion -Trigger $cuando -Settings $ajustes `
    -Description "Lee los precios de Tupi y los sube a GitHub (rama datos) para la recolección de Chetek." -Force |
    Select-Object TaskName, State
