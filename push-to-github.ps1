# Farm Intel - Push to GitHub Script
# Run this script after installing Git

Write-Host "🚀 Pushing Farm Intel to GitHub..." -ForegroundColor Green

# Navigate to project directory
Set-Location $PSScriptRoot

# Check if git is available
try {
    $gitVersion = git --version
    Write-Host "✓ Git found: $gitVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Git is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Git from: https://git-scm.com/download/win" -ForegroundColor Yellow
    exit 1
}

# Initialize git if needed
if (-not (Test-Path .git)) {
    Write-Host "`nInitializing git repository..." -ForegroundColor Cyan
    git init
}

# Add all files
Write-Host "`nAdding files..." -ForegroundColor Cyan
git add .

# Check if there are changes to commit
$status = git status --porcelain
if ($status) {
    Write-Host "`nCommitting changes..." -ForegroundColor Cyan
    git commit -m "Initial commit: Farm Intel - Farming assistance web app

- Full-stack Flask backend with REST APIs
- MySQL database with normalized schema
- Responsive Bootstrap frontend
- Farmer and Admin dashboards
- CRUD operations for crops, fertilizers, schemes, prices, agro services
- Admin logs with queue/stack data structures"
} else {
    Write-Host "`nNo changes to commit." -ForegroundColor Yellow
}

# Set branch to main
Write-Host "`nSetting branch to main..." -ForegroundColor Cyan
git branch -M main

# Add remote (will update if exists)
Write-Host "`nConfiguring remote..." -ForegroundColor Cyan
$remoteExists = git remote get-url origin 2>$null
if ($remoteExists) {
    Write-Host "Remote 'origin' already exists, updating..." -ForegroundColor Yellow
    git remote set-url origin https://github.com/shingalatarun194-bit/Tarun.git
} else {
    git remote add origin https://github.com/shingalatarun194-bit/Tarun.git
}

# Push to GitHub
Write-Host "`nPushing to GitHub..." -ForegroundColor Cyan
Write-Host "You may be prompted for GitHub credentials." -ForegroundColor Yellow
Write-Host "Username: shingalatarun194-bit" -ForegroundColor Yellow
Write-Host "Password: Use a Personal Access Token (not your GitHub password)" -ForegroundColor Yellow
Write-Host "Create token at: https://github.com/settings/tokens" -ForegroundColor Yellow
Write-Host ""

try {
    git push -u origin main
    Write-Host "`n✅ Successfully pushed to GitHub!" -ForegroundColor Green
    Write-Host "Repository: https://github.com/shingalatarun194-bit/Tarun" -ForegroundColor Cyan
} catch {
    Write-Host "`n⚠ Push failed. Common issues:" -ForegroundColor Red
    Write-Host "1. Authentication required - use Personal Access Token" -ForegroundColor Yellow
    Write-Host "2. Repository doesn't exist - create it on GitHub first" -ForegroundColor Yellow
    Write-Host "3. Unrelated histories - run: git pull origin main --allow-unrelated-histories" -ForegroundColor Yellow
}
