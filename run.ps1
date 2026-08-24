param(
    [ValidateSet("setup", "web", "text", "cli", "test")]
    [string]$Action = "web"
)

$taskProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$taskDriveLetter = $null

foreach ($taskDriveCode in 90..80) {
    $taskCandidate = [char]$taskDriveCode
    if (-not (Test-Path "$taskCandidate`:\")) {
        $taskDriveLetter = $taskCandidate
        break
    }
}

if (-not $taskDriveLetter) {
    Write-Error "No free drive letter is available between P: and Z:."
    exit 1
}

$taskDrive = "$taskDriveLetter`:"
$taskPreviousPythonUtf8 = $env:PYTHONUTF8
$taskPreviousPythonIoEncoding = $env:PYTHONIOENCODING
subst.exe $taskDrive $taskProjectRoot

if ($LASTEXITCODE -ne 0) {
    Write-Error "Unable to create a temporary short path for the project."
    exit $LASTEXITCODE
}

$taskExitCode = 0

try {
    $env:PYTHONUTF8 = "1"
    $env:PYTHONIOENCODING = "utf-8"
    Push-Location "$taskDrive\"

    if ($Action -eq "setup" -and -not (Test-Path "$taskDrive\.venv\Scripts\python.exe")) {
        py -3.10 -m venv "$taskDrive\.venv"
        if ($LASTEXITCODE -ne 0) {
            throw "Unable to create the Python virtual environment."
        }
    }

    if (-not (Test-Path "$taskDrive\.venv\Scripts\python.exe")) {
        throw "Virtual environment not found. Run: .\run.ps1 setup"
    }

    switch ($Action) {
        "setup" {
            & "$taskDrive\.venv\Scripts\python.exe" -m pip install -r requirements.txt
        }
        "web" {
            & "$taskDrive\.venv\Scripts\python.exe" app.py
        }
        "text" {
            & "$taskDrive\.venv\Scripts\python.exe" -m streamlit run text_enbedder/Enbedder.py --server.headless true --server.port 8501 --browser.gatherUsageStats false
        }
        "cli" {
            & "$taskDrive\.venv\Scripts\python.exe" Image-classification.py
        }
        "test" {
            & "$taskDrive\.venv\Scripts\python.exe" -m unittest discover -s tests -v
        }
    }

    $taskExitCode = $LASTEXITCODE
}
catch {
    Write-Error $_
    $taskExitCode = 1
}
finally {
    Pop-Location
    $env:PYTHONUTF8 = $taskPreviousPythonUtf8
    $env:PYTHONIOENCODING = $taskPreviousPythonIoEncoding
    subst.exe $taskDrive /D
}

exit $taskExitCode
