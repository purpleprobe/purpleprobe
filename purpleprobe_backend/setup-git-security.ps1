# ============================================================================
# Git Security Setup Script
# ============================================================================
# This script configures git security settings and installs hooks
# to prevent committing secrets and sensitive data.
#
# Usage: .\setup-git-security.ps1
# ============================================================================

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "🔐 PurpleProbe Backend - Git Security Setup" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# ============================================================================
# 1. Check if git repository exists
# ============================================================================
Write-Host "📁 Checking git repository..." -ForegroundColor Yellow

if (-not (Test-Path ".git")) {
    Write-Host "⚠️  Git repository not found. Initializing..." -ForegroundColor Yellow
    git init
    Write-Host "✅ Git repository initialized" -ForegroundColor Green
} else {
    Write-Host "✅ Git repository found" -ForegroundColor Green
}

Write-Host ""

# ============================================================================
# 2. Configure git hooks path
# ============================================================================
Write-Host "🪝 Configuring git hooks..." -ForegroundColor Yellow

# Set custom hooks path
git config core.hooksPath .git-hooks

Write-Host "✅ Git hooks path set to .git-hooks" -ForegroundColor Green
Write-Host ""

# ============================================================================
# 3. Make hooks executable (if on Unix-like system)
# ============================================================================
if ($IsLinux -or $IsMacOS) {
    Write-Host "🔧 Making hooks executable..." -ForegroundColor Yellow
    if (Test-Path ".git-hooks/pre-commit") {
        chmod +x .git-hooks/pre-commit
        Write-Host "✅ pre-commit hook is now executable" -ForegroundColor Green
    }
}

# ============================================================================
# 4. Configure git to prevent accidental pushes
# ============================================================================
Write-Host "⚙️  Configuring git settings..." -ForegroundColor Yellow

# Prevent pushing to main/master directly (optional but recommended)
# git config branch.main.pushRemote no_push
# git config branch.master.pushRemote no_push

# Configure git attributes for proper line endings
if (-not (Test-Path ".gitattributes")) {
    @"
# Auto detect text files and normalize line endings to LF
* text=auto eol=lf

# Explicitly declare text files
*.py text
*.md text
*.txt text
*.json text
*.yml text
*.yaml text
*.ini text
*.cfg text
*.conf text
*.sh text eol=lf

# Explicitly declare binary files
*.db binary
*.sqlite binary
*.png binary
*.jpg binary
*.jpeg binary
*.gif binary
*.ico binary
*.pdf binary
*.zip binary
*.tar.gz binary
"@ | Out-File -FilePath ".gitattributes" -Encoding utf8 -NoNewline

    Write-Host "✅ Created .gitattributes" -ForegroundColor Green
}

Write-Host "✅ Git configuration complete" -ForegroundColor Green
Write-Host ""

# ============================================================================
# 5. Check for existing secrets in repository
# ============================================================================
Write-Host "🔍 Scanning for existing secrets in repository..." -ForegroundColor Yellow

$foundSecrets = $false

# Check if .env is tracked
$trackedFiles = git ls-files

if ($trackedFiles -match '\.env$' -and $trackedFiles -notmatch '\.env\.example$') {
    Write-Host "❌ WARNING: .env file is currently tracked by git!" -ForegroundColor Red
    Write-Host "   This should NOT be in version control." -ForegroundColor Red
    Write-Host ""
    Write-Host "   To remove from git but keep the file:" -ForegroundColor Yellow
    Write-Host "   git rm --cached .env" -ForegroundColor Cyan
    Write-Host ""
    $foundSecrets = $true
}

# Check for tracked database files
$dbFiles = $trackedFiles | Where-Object { $_ -match '\.(db|sqlite|sql)$' }
if ($dbFiles) {
    Write-Host "⚠️  WARNING: Database files are tracked:" -ForegroundColor Yellow
    $dbFiles | ForEach-Object { Write-Host "   - $_" -ForegroundColor Yellow }
    Write-Host ""
    Write-Host "   To remove from git:" -ForegroundColor Yellow
    Write-Host "   git rm --cached <file>" -ForegroundColor Cyan
    Write-Host ""
    $foundSecrets = $true
}

# Check for tracked key files
$keyFiles = $trackedFiles | Where-Object { $_ -match '\.(pem|key|crt|cer|p12|pfx)$' }
if ($keyFiles) {
    Write-Host "❌ CRITICAL: Private key files are tracked!" -ForegroundColor Red
    $keyFiles | ForEach-Object { Write-Host "   - $_" -ForegroundColor Red }
    Write-Host ""
    Write-Host "   IMMEDIATE ACTION REQUIRED:" -ForegroundColor Red
    Write-Host "   1. Rotate ALL certificates/keys immediately" -ForegroundColor Yellow
    Write-Host "   2. Remove from git: git rm --cached <file>" -ForegroundColor Yellow
    Write-Host "   3. Consider the keys compromised" -ForegroundColor Yellow
    Write-Host ""
    $foundSecrets = $true
}

if (-not $foundSecrets) {
    Write-Host "✅ No obvious secrets found in tracked files" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "⚠️  Secrets detected in repository!" -ForegroundColor Red
    Write-Host "   Review and remove sensitive files before committing." -ForegroundColor Yellow
}

Write-Host ""

# ============================================================================
# 6. Verify .gitignore is working
# ============================================================================
Write-Host "✅ Verifying .gitignore configuration..." -ForegroundColor Yellow

$testResults = @{
    ".env" = git check-ignore .env 2>$null
    "*.db" = git check-ignore test.db 2>$null
    "*.key" = git check-ignore test.key 2>$null
}

$allPassing = $true
foreach ($key in $testResults.Keys) {
    if ($testResults[$key]) {
        Write-Host "   ✅ $key is ignored" -ForegroundColor Green
    } else {
        Write-Host "   ❌ $key is NOT ignored!" -ForegroundColor Red
        $allPassing = $false
    }
}

if ($allPassing) {
    Write-Host "✅ .gitignore is properly configured" -ForegroundColor Green
} else {
    Write-Host "⚠️  .gitignore may need review" -ForegroundColor Yellow
}

Write-Host ""

# ============================================================================
# 7. Check if .env.example exists
# ============================================================================
Write-Host "📋 Checking template files..." -ForegroundColor Yellow

if (Test-Path ".env.example") {
    Write-Host "✅ .env.example exists" -ForegroundColor Green
} else {
    Write-Host "⚠️  .env.example not found" -ForegroundColor Yellow
    Write-Host "   Consider creating a template for other developers" -ForegroundColor Yellow
}

Write-Host ""

# ============================================================================
# 8. Provide security checklist
# ============================================================================
Write-Host "📝 Security Checklist:" -ForegroundColor Cyan
Write-Host ""
Write-Host "Before committing, ensure:" -ForegroundColor Yellow
Write-Host "  ☐ No .env files are staged" -ForegroundColor White
Write-Host "  ☐ No database files (.db, .sql) are staged" -ForegroundColor White
Write-Host "  ☐ No private keys (.pem, .key) are staged" -ForegroundColor White
Write-Host "  ☐ No hardcoded passwords or API keys in code" -ForegroundColor White
Write-Host "  ☐ All secrets are in .env or environment variables" -ForegroundColor White
Write-Host "  ☐ .env.example has placeholder values only" -ForegroundColor White
Write-Host "  ☐ Large files (>1MB) are intentional" -ForegroundColor White
Write-Host ""

# ============================================================================
# 9. Recommended tools
# ============================================================================
Write-Host "🛠️  Recommended Security Tools:" -ForegroundColor Cyan
Write-Host ""
Write-Host "Install these for enhanced security:" -ForegroundColor Yellow
Write-Host ""
Write-Host "1. git-secrets (AWS):" -ForegroundColor White
Write-Host "   https://github.com/awslabs/git-secrets" -ForegroundColor Cyan
Write-Host "   Prevents committing passwords and secrets" -ForegroundColor Gray
Write-Host ""
Write-Host "2. truffleHog:" -ForegroundColor White
Write-Host "   pip install truffleHog" -ForegroundColor Cyan
Write-Host "   Scans git history for secrets" -ForegroundColor Gray
Write-Host ""
Write-Host "3. git-crypt:" -ForegroundColor White
Write-Host "   https://github.com/AGWA/git-crypt" -ForegroundColor Cyan
Write-Host "   Transparent file encryption in git" -ForegroundColor Gray
Write-Host ""
Write-Host "4. pre-commit framework:" -ForegroundColor White
Write-Host "   pip install pre-commit" -ForegroundColor Cyan
Write-Host "   Multi-language pre-commit hooks" -ForegroundColor Gray
Write-Host ""

# ============================================================================
# 10. Next steps
# ============================================================================
Write-Host "🚀 Next Steps:" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. Review and update .env.example with your variables" -ForegroundColor Yellow
Write-Host "2. Create your .env file: Copy-Item .env.example .env" -ForegroundColor Yellow
Write-Host "3. Fill in real secrets in .env (never commit this!)" -ForegroundColor Yellow
Write-Host "4. Test the pre-commit hook: git commit -m 'test'" -ForegroundColor Yellow
Write-Host "5. If you find secrets in git history:" -ForegroundColor Yellow
Write-Host "   - Rotate ALL affected credentials immediately" -ForegroundColor Red
Write-Host "   - Use BFG Repo-Cleaner to remove from history" -ForegroundColor Red
Write-Host ""

Write-Host "✅ Git security setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "The pre-commit hook will now automatically check for secrets" -ForegroundColor Green
Write-Host "before each commit. Stay secure! 🔐" -ForegroundColor Green
Write-Host ""

# ============================================================================
# 11. Final warnings
# ============================================================================
if ($foundSecrets) {
    Write-Host "⚠️  IMPORTANT: Secrets were found in your repository!" -ForegroundColor Red
    Write-Host "   Please review and remove them before proceeding." -ForegroundColor Red
    Write-Host ""
    exit 1
}

exit 0
