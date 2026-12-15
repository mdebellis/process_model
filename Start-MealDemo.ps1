# Run the local AllegroGraph replay with an existing project environment.
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'Project Python missing. See meal_order_matching/docs/Interactive_Demo.md.'
}
if ($env:AGRAPH_HOST -and $env:AGRAPH_HOST -notin @('127.0.0.1', 'localhost')) {
    throw 'This launcher is for local HTTP only. Use the manual instructions for other hosts.'
}
$reader = Get-Credential -UserName 'meal_demo_reader' -Message 'AllegroGraph reader password'
if (-not $reader) { return }

# Keep the reader credentials and replay settings in the child process only.
$start = New-Object System.Diagnostics.ProcessStartInfo
$start.FileName = $python
$start.WorkingDirectory = $PSScriptRoot
$start.Arguments = '-m meal_order_matching.ui --agraph'
$start.UseShellExecute = $false
$start.EnvironmentVariables['AGRAPH_REPOSITORY'] = 'meal_order_matching'
$start.EnvironmentVariables['AGRAPH_PROTOCOL'] = 'http'
$start.EnvironmentVariables['GRAPH_TALKER_USER'] = $reader.UserName
$start.EnvironmentVariables['GRAPH_TALKER_PASSWORD'] = $reader.GetNetworkCredential().Password
$server = [System.Diagnostics.Process]::Start($start)
try {
    $server.WaitForExit()
    if ($server.ExitCode -ne 0) { throw "Demo exited with code $($server.ExitCode)." }
} finally {
    $server.Dispose()
}
