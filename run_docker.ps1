#Requires -Version 5.1
#Requires -RunAsAdministrator

<#
.SYNOPSIS
    Installs Docker Desktop (if not present and Winget is available), pulls required Ollama model,
    and starts the Text-to-Draw.io Diagram Assistant application using Docker Compose.

.DESCRIPTION
    This script performs the following actions:
    1. Checks if running as Administrator.
    2. Checks if Docker Desktop is installed.
        - If not, and Winget is available, it attempts to install Docker Desktop using Winget.
        - If Winget is not available or installation fails, it directs the user to install manually.
    3. Checks if Docker service is running. Prompts to start it if not.
    4. Detects Docker Compose command (V1 or V2).
    5. Navigates to the script's directory (assumed to be the project root).
    6. Pulls the Ollama image (ollama/ollama:latest) if not present.
    7. Starts the Ollama service using Docker Compose (if not already running).
    8. Waits for Ollama service to be healthy based on its healthcheck.
    9. Pulls the specified LLM (default: llama3.2:latest) into the Ollama service if not already present.
    10. Builds and starts the diagram generator application using Docker Compose.
    11. Provides the URL to access the application.

.NOTES
    - This script requires PowerShell 5.1 or higher.
    - It MUST be run with Administrator privileges for Docker installation and management.
    - Ensure an active internet connection for downloading Docker Desktop and Docker images.
    - The default LLM model is 'llama3.2:latest'. This can be changed by editing the $OllamaModelToPull variable
      in this script, and also ensure it matches the OLLAMA_MODEL in app/diagram_configs.py.
#>

# --- Configuration ---
$OllamaModelToPull = "llama3.2:latest" # Match this with app/diagram_configs.py if changed there
$OllamaDockerImage = "ollama/ollama:latest"
$OllamaServiceName = "ollama" # As defined in docker-compose.yaml (service name)
$OllamaContainerName = "ollama_service" # As defined in docker-compose.yaml (container_name)
$DiagramAppServiceName = "diagram_app" # As defined in docker-compose.yaml (service name)
$ProjectDir = $PSScriptRoot # Assumes script is in the project root

# --- Helper Functions ---
function Test-CommandExists {
    param (
        [string]$CommandName
    )
    return (Get-Command $CommandName -ErrorAction SilentlyContinue)
}

function Write-HostColored {
    param (
        [string]$Message,
        [string]$Color = "Yellow",
        [bool]$NoNewline = $false
    )
    if ($NoNewline) {
        Write-Host $Message -ForegroundColor $Color -NoNewline
    } else {
        Write-Host $Message -ForegroundColor $Color
    }
}

# --- Main Script ---

# 1. Elevate to Administrator if not already
if (-NOT ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-HostColored "This script needs to run as Administrator to manage Docker." -Color Red
    Write-HostColored "Please re-run this script with Administrator privileges." -Color Red
    Start-Sleep -Seconds 7
    Exit 1
}

Write-HostColored "Starting setup for Text-to-Draw.io Diagram Assistant..." -Color Cyan
Push-Location $ProjectDir # Change to project directory (where docker-compose.yaml is)

# 2. Check for Docker Desktop
Write-HostColored "Checking for Docker Desktop..."
if (-not (Test-CommandExists "docker")) {
    Write-HostColored "Docker command not found. Docker Desktop might not be installed."
    if (Test-CommandExists "winget") {
        Write-HostColored "Attempting to install Docker Desktop using Winget. This may take a while..."
        try {
            winget install Docker.DockerDesktop --accept-package-agreements --accept-source-agreements
            Write-HostColored "Docker Desktop installation initiated via Winget." -Color Green
            Write-HostColored "Please complete any setup steps shown by Docker Desktop and restart your system if prompted." -Color Yellow
            Write-HostColored "After Docker Desktop is fully installed and running, please re-run this script." -Color Yellow
            Pop-Location
            Exit 0
        } catch {
            Write-HostColored "Failed to install Docker Desktop using Winget: $($_.Exception.Message)" -Color Red
            Write-HostColored "Please install Docker Desktop manually from: https://www.docker.com/products/docker-desktop" -Color Yellow
            Pop-Location
            Exit 1
        }
    } else {
        Write-HostColored "Winget not found. Cannot attempt automatic installation of Docker." -Color Red
        Write-HostColored "Please install Docker Desktop manually from: https://www.docker.com/products/docker-desktop" -Color Yellow
        Write-HostColored "After Docker Desktop is fully installed and running, please re-run this script." -Color Yellow
        Pop-Location
        Exit 1
    }
} else {
    Write-HostColored "Docker command found. Version: $((docker --version).Trim())" -Color Green
}

# 3. Check if Docker service is running
Write-HostColored "Checking if Docker service is running..."
try {
    $DockerInfo = docker info -f "{{.OperatingSystem}}" 2>$null # Use a simple query
    if ($LASTEXITCODE -ne 0 -or -not $DockerInfo.Trim()) {
        Write-HostColored "Docker service is not running or not responding." -Color Red
        Write-HostColored "Please ensure Docker Desktop is started and running, then re-run this script." -Color Yellow
        Pop-Location
        Exit 1
    } else {
        Write-HostColored "Docker service is running. (Docker Host OS: $($DockerInfo.Trim()))" -Color Green
    }
} catch {
    Write-HostColored "Error checking Docker status: $($_.Exception.Message)" -Color Red
    Write-HostColored "Please ensure Docker Desktop is started and running, then re-run this script." -Color Yellow
    Pop-Location
    Exit 1
}


# 4. Check for Docker Compose (V1 'docker-compose' or V2 'docker compose')
Write-HostColored "Checking for Docker Compose..."
$ComposeCommand = ""
if (Test-CommandExists "docker-compose") {
    Write-HostColored "Found docker-compose (V1). Version: $((docker-compose --version).Trim())" -Color Green
    $ComposeCommand = "docker-compose"
} elseif ((docker compose version 2>$null) -and ($LASTEXITCODE -eq 0)) {
    Write-HostColored "Found docker compose (V2). Version: $((docker compose version).Trim())" -Color Green
    $ComposeCommand = "docker compose"
} else {
    Write-HostColored "Docker Compose (neither V1 'docker-compose' nor V2 'docker compose') not found." -Color Red
    Write-HostColored "Docker Desktop usually includes Docker Compose. Ensure Docker Desktop is installed correctly and its CLI tools are in PATH." -Color Yellow
    Pop-Location
    Exit 1
}

# 5. Ensure Ollama Docker image is available
Write-HostColored "Ensuring Ollama Docker image ($OllamaDockerImage) is available..."
$ollamaImageId = docker images -q $OllamaDockerImage
if (-not $ollamaImageId) {
    Write-HostColored "Ollama image '$OllamaDockerImage' not found locally. Pulling..."
    try {
        docker pull $OllamaDockerImage
        Write-HostColored "Ollama image '$OllamaDockerImage' pulled successfully." -Color Green
    } catch {
        Write-HostColored "Failed to pull Ollama image '$OllamaDockerImage': $($_.Exception.Message)" -Color Red
        Pop-Location
        Exit 1
    }
} else {
    Write-HostColored "Ollama image '$OllamaDockerImage' found locally." -Color Green
}

# 6. Start Ollama service via Docker Compose
Write-HostColored "Starting Ollama service ($OllamaServiceName using container $OllamaContainerName) via Docker Compose (if not already running)..."
Invoke-Expression "$ComposeCommand up -d $OllamaServiceName"
if ($LASTEXITCODE -ne 0) {
    Write-HostColored "Failed to start Ollama service '$OllamaServiceName' with Docker Compose." -Color Red
    Pop-Location
    Exit 1
}

# 7. Wait for Ollama service to be healthy
Write-HostColored "Waiting for Ollama service ($OllamaContainerName) to become healthy..."
$OllamaHealthy = $false
$MaxWaitSeconds = 240 # 4 minutes (Ollama can be slow on first start if it initializes things)
$PollIntervalSeconds = 10
$WaitedSeconds = 0
while (-not $OllamaHealthy -and $WaitedSeconds -lt $MaxWaitSeconds) {
    # Check container status, specifically health status
    $OllamaStatus = docker ps --filter "name=$OllamaContainerName" --format "{{.Status}}"
    if ($OllamaStatus -match "\(healthy\)") { # Match literal "(healthy)"
        $OllamaHealthy = $true
        Write-Host "" # Newline after wait messages
        Write-HostColored "Ollama service ($OllamaContainerName) is healthy." -Color Green
    } elseif ($OllamaStatus -match "unhealthy" -or $OllamaStatus -match "Exit" -or -not $OllamaStatus) {
        Write-Host "" # Newline
        Write-HostColored "Ollama service ($OllamaContainerName) is unhealthy, has exited, or is not found. Status: $OllamaStatus" -Color Red
        Write-HostColored "Check Ollama logs: docker logs $OllamaContainerName" -Color Yellow
        Pop-Location
        Exit 1
    } else {
        Write-HostColored ".", Color="Gray", NoNewline=$true
        Start-Sleep -Seconds $PollIntervalSeconds
        $WaitedSeconds += $PollIntervalSeconds
    }
}
if (-not $OllamaHealthy) {
    Write-Host "" # Newline
    Write-HostColored "Ollama service ($OllamaContainerName) did not become healthy within the timeout period ($MaxWaitSeconds seconds)." -Color Red
    Write-HostColored "Current status: $OllamaStatus" -Color Red
    Write-HostColored "Check Ollama logs: docker logs $OllamaContainerName" -Color Yellow
    Pop-Location
    Exit 1
}

# 8. Pull the specified LLM model into the Ollama service
Write-HostColored "Checking/Pulling LLM model '$OllamaModelToPull' into Ollama service ($OllamaContainerName)... This might take a while."
try {
    $modelBaseName = $OllamaModelToPull.Split(':')[0]
    $modelTag = if ($OllamaModelToPull.Contains(':')) { $OllamaModelToPull.Split(':')[1] } else { "latest" }

    # Use ollama show to check if model exists - more reliable than parsing 'list'
    docker exec $OllamaContainerName ollama show $OllamaModelToPull --quiet 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-HostColored "Model '$OllamaModelToPull' is already available in Ollama." -Color Green
    } else {
        Write-HostColored "Model '$OllamaModelToPull' not found. Pulling..."
        docker exec $OllamaContainerName ollama pull $OllamaModelToPull
        if ($LASTEXITCODE -eq 0) {
            Write-HostColored "Model '$OllamaModelToPull' pulled successfully into Ollama." -Color Green
        } else {
            Write-HostColored "Failed to pull model '$OllamaModelToPull' into Ollama. Docker exec exit code: $LASTEXITCODE" -Color Red
            # Continue, but warn the user.
        }
    }
} catch {
    Write-HostColored "An error occurred while trying to pull model '$OllamaModelToPull' into Ollama: $($_.Exception.Message)" -Color Red
    Write-HostColored "Check Ollama logs: docker logs $OllamaContainerName" -Color Yellow
    Write-HostColored "You can also try manually: docker exec -it $OllamaContainerName ollama pull $OllamaModelToPull" -Color Yellow
    # Don't exit here, the app might still work if a compatible model is somehow present or if it defaults gracefully.
}

# 9. Build and Start the diagram generator application with Docker Compose
Write-HostColored "Building (if necessary) and starting the diagram generator application ($DiagramAppServiceName) using Docker Compose..."
Invoke-Expression "$ComposeCommand up -d --build $DiagramAppServiceName" # Only build/start app service, ollama should be up
if ($LASTEXITCODE -ne 0) {
    Write-HostColored "Failed to build or start the application service '$DiagramAppServiceName' with Docker Compose." -Color Red
    Write-HostColored "Check for errors in the output above. You can also try running '$ComposeCommand up --build' manually." -Color Yellow
    Pop-Location
    Exit 1
}

Write-HostColored "----------------------------------------------------------------" -Color Cyan
Write-HostColored "Application setup complete!" -Color Green
Write-HostColored "Access the Text-to-Draw.io Diagram Assistant at: http://localhost:5001" -Color Green
Write-HostColored "The Ollama service ($OllamaContainerName) is also running." -Color Green
Write-HostColored "----------------------------------------------------------------" -Color Cyan
Write-HostColored "To stop all services, navigate to this directory in a terminal and run: $ComposeCommand down" -Color Yellow
Write-HostColored "To view logs for the app: docker logs ${DiagramAppServiceName}_service (or actual container name if different)" -Color Yellow
Write-HostColored "To view logs for Ollama: docker logs $OllamaContainerName" -Color Yellow


Pop-Location # Return to original directory

