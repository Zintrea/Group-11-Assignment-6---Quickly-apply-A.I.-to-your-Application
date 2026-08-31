[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("image", "text")]
    [string]$App
)

$ErrorActionPreference = "Stop"
$taskProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$taskRunScript = Join-Path $taskProjectRoot "run.ps1"
$taskPythonPath = Join-Path $taskProjectRoot ".venv\Scripts\python.exe"
$taskOriginalLocation = Get-Location
$taskBrowserJob = $null

$taskAppConfig = switch ($App) {
    "image" {
        @{
            DisplayName = "Unified Flask AI Lab"
            RunAction = "web"
            BrowserUrl = "http://127.0.0.1:5000"
            HealthUrl = "http://127.0.0.1:5000/health"
            HealthMarker = "universal_sentence_encoder.tflite"
            RequiredPackages = @("flask", "mediapipe", "cv2")
        }
    }
    "text" {
        @{
            DisplayName = "Unified Flask AI Lab"
            RunAction = "web"
            BrowserUrl = "http://127.0.0.1:5000"
            HealthUrl = "http://127.0.0.1:5000/health"
            HealthMarker = "universal_sentence_encoder.tflite"
            RequiredPackages = @("flask", "mediapipe", "cv2")
        }
    }
}

function Test-TaskEndpoint {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Url,

        [Parameter(Mandatory = $true)]
        [string]$ContentMarker
    )

    try {
        $taskResponse = Invoke-WebRequest `
            -UseBasicParsing `
            -Uri $Url `
            -TimeoutSec 1

        return (
            $taskResponse.StatusCode -eq 200 -and
            $taskResponse.Content -match [regex]::Escape($ContentMarker)
        )
    }
    catch {
        return $false
    }
}

function Invoke-TaskRunScript {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Action
    )

    $taskPreviousErrorActionPreference = $ErrorActionPreference

    try {
        # Flask, OpenCV and MediaPipe may write normal startup messages to
        # stderr. Keep those messages visible without treating them as a
        # terminating PowerShell error.
        $ErrorActionPreference = "Continue"
        & powershell.exe `
            -NoProfile `
            -ExecutionPolicy Bypass `
            -File $taskRunScript `
            -Action $Action

        $taskRunExitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $taskPreviousErrorActionPreference
    }

    if ($taskRunExitCode -ne 0) {
        throw "run.ps1 $Action failed with exit code $taskRunExitCode."
    }
}

try {
    Set-Location $taskProjectRoot

    if (
        Test-TaskEndpoint `
            -Url $taskAppConfig.HealthUrl `
            -ContentMarker $taskAppConfig.HealthMarker
    ) {
        Write-Host "$($taskAppConfig.DisplayName) is already running. Opening the browser..."
        Start-Process $taskAppConfig.BrowserUrl
        Start-Sleep -Seconds 2
        exit 0
    }

    $taskSitePackagesPath = Join-Path $taskProjectRoot ".venv\Lib\site-packages"
    $taskNeedsSetup = -not (Test-Path -LiteralPath $taskPythonPath)

    foreach ($taskPackage in $taskAppConfig.RequiredPackages) {
        $taskPackagePath = Join-Path $taskSitePackagesPath $taskPackage
        if (-not (Test-Path -LiteralPath $taskPackagePath)) {
            $taskNeedsSetup = $true
        }
    }

    if ($taskNeedsSetup) {
        Write-Host "Preparing the project for first use. This may take a few minutes..."
        Invoke-TaskRunScript -Action "setup"
    }

    Write-Host "Starting $($taskAppConfig.DisplayName)..."
    Write-Host "The browser will open automatically when the application is ready."
    Write-Host "Keep this window open. Close it to stop the application."
    Write-Host "Keyboard option: press Ctrl+C, then Y when prompted."

    $taskBrowserJob = Start-Job `
        -ArgumentList @(
            $taskAppConfig.HealthUrl,
            $taskAppConfig.HealthMarker,
            $taskAppConfig.BrowserUrl
        ) `
        -ScriptBlock {
            param($HealthUrl, $HealthMarker, $BrowserUrl)

            $taskDeadline = (Get-Date).AddSeconds(60)

            do {
                try {
                    $taskResponse = Invoke-WebRequest `
                        -UseBasicParsing `
                        -Uri $HealthUrl `
                        -TimeoutSec 1

                    if (
                        $taskResponse.StatusCode -eq 200 -and
                        $taskResponse.Content -match [regex]::Escape($HealthMarker)
                    ) {
                        Start-Process $BrowserUrl
                        return
                    }
                }
                catch {
                    # The server is still starting; try again until the deadline.
                }

                Start-Sleep -Milliseconds 500
            } while ((Get-Date) -lt $taskDeadline)
        }

    Invoke-TaskRunScript -Action $taskAppConfig.RunAction
}
catch {
    Write-Host ""
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
finally {
    if ($taskBrowserJob) {
        Stop-Job -Job $taskBrowserJob -ErrorAction SilentlyContinue
        Remove-Job -Job $taskBrowserJob -Force -ErrorAction SilentlyContinue
    }

    Set-Location $taskOriginalLocation
}
