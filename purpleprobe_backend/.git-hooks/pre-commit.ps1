# ============================================================================
# Pre-commit hook for Windows (PowerShell)
# ============================================================================
# Installation:
# 1. Run: git config core.hooksPath .git-hooks
# 2. Or manually: Copy-Item .git-hooks\pre-commit.ps1 .git\hooks\pre-commit
# ============================================================================

$ErrorActionPreference = "Stop"

Write-Host "🔍 Running pre-commit security checks..." -ForegroundColor Cyan

$issues = 0

# ============================================================================
# 1. Check for .env files
# ============================================================================
Write-Host "📋 Checking for environment files..." -ForegroundColor Yellow

$stagedFiles = git diff --cached --name-only
$envFiles = $stagedFiles | Where-Object { $_ -match '\.env$' -and $_ -notmatch '\.env\.example$' }

if ($envFiles) {
    Write-Host "❌ ERROR: Attempting to commit .env file(s)!" -ForegroundColor Red
    Write-Host "   .env files should NEVER be committed to version control." -ForegroundColor Red
    Write-Host ""
    Write-Host "   Files found:" -ForegroundColor Yellow
    $envFiles | ForEach-Object { Write-Host "   - $_" -ForegroundColor Yellow }
    Write-Host ""
    Write-Host "   To fix:" -ForegroundColor Cyan
    Write-Host "   1. Remove from staging: git reset HEAD .env" -ForegroundColor Cyan
    Write-Host "   2. Ensure .env is in .gitignore" -ForegroundColor Cyan
    $issues++
}

# ============================================================================
# 2. Check for common secret patterns
# ============================================================================
Write-Host "🔑 Scanning for secret patterns..." -ForegroundColor Yellow

$secretPatterns = @(
    'password\s*=\s*["''][^"'']{3,}',
    'api[_-]?key\s*=\s*["''][^"'']{10,}',
    'secret[_-]?key\s*=\s*["''][^"'']{10,}',
    'JWT_SECRET\s*=\s*["'']?(dev-secret|change-me|secret|password|test)',
    'ENCRYPTION_KEY\s*=\s*["'']?(dev-|change-|test-)',
    'POSTGRES_PASSWORD\s*=\s*[^$]',
    'aws[_-]?access[_-]?key',
    'aws[_-]?secret[_-]?key',
    'private[_-]?key',
    'DATABASE_URL.*://.*:.*@',
    'postgresql://.*:.*@',
    'bearer\s+[a-zA-Z0-9\-_\.]{20,}',
    'sk_live_[a-zA-Z0-9]{24,}',
    'AKIA[0-9A-Z]{16}',
    'ghp_[0-9a-zA-Z]{36}',
    '-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----'
)

$stagedContent = git diff --cached

foreach ($pattern in $secretPatterns) {
    if ($stagedContent | Select-String -Pattern $pattern -Quiet) {
        Write-Host "❌ WARNING: Potential secret pattern detected: $pattern" -ForegroundColor Red
        Write-Host "   Review the staged changes carefully!" -ForegroundColor Yellow
        # Show matching lines
        $stagedContent | Select-String -Pattern $pattern | ForEach-Object {
            Write-Host "   $_" -ForegroundColor DarkYellow
        }
        $issues++
    }
}

# ============================================================================
# 3. Check for sensitive filenames
# ============================================================================
Write-Host "📂 Checking for sensitive filenames..." -ForegroundColor Yellow

$sensitivePatterns = @(
    'id_rsa$',
    'id_dsa$',
    '\.pem$',
    '\.key$',
    '\.p12$',
    '\.pfx$',
    'credentials\.json$',
    'secrets\.json$',
    '\.keystore$',
    '\.jks$',
    'dump\.rdb$',
    '\.sql$',
    '\.dump$',
    'dev\.db$',
    'local\.db$'
)

foreach ($pattern in $sensitivePatterns) {
    $matches = $stagedFiles | Where-Object { $_ -match $pattern }
    if ($matches) {
        Write-Host "❌ ERROR: Attempting to commit sensitive file: $pattern" -ForegroundColor Red
        $matches | ForEach-Object { Write-Host "   - $_" -ForegroundColor Yellow }
        $issues++
    }
}

# ============================================================================
# 4. Check for large files
# ============================================================================
Write-Host "📦 Checking for large files..." -ForegroundColor Yellow

$largeFiles = $stagedFiles | Where-Object {
    if (Test-Path $_) {
        $size = (Get-Item $_).Length
        $size -gt 1MB
    }
} | ForEach-Object {
    $size = (Get-Item $_).Length
    "$_ ($([math]::Round($size / 1MB, 2)) MB)"
}

if ($largeFiles) {
    Write-Host "⚠️  WARNING: Large files detected (>1MB):" -ForegroundColor Yellow
    $largeFiles | ForEach-Object { Write-Host "   $_" -ForegroundColor Yellow }
    Write-Host "   Make sure this is intentional and doesn't contain sensitive data." -ForegroundColor Yellow
}

# ============================================================================
# 5. Check Python files for security issues
# ============================================================================
Write-Host "🐍 Running basic Python security checks..." -ForegroundColor Yellow

$pythonFiles = $stagedFiles | Where-Object { $_ -match '\.py$' }

if ($pythonFiles) {
    $pythonDiff = git diff --cached -- $pythonFiles

    # Check for eval()
    if ($pythonDiff | Select-String -Pattern '^\+.*\beval\(' -Quiet) {
        Write-Host "⚠️  WARNING: eval() usage detected" -ForegroundColor Yellow
        Write-Host "   eval() can be dangerous with user input." -ForegroundColor Yellow
    }

    # Check for pickle
    if ($pythonDiff | Select-String -Pattern '^\+.*\bpickle\.loads?\(' -Quiet) {
        Write-Host "⚠️  WARNING: pickle usage detected" -ForegroundColor Yellow
        Write-Host "   pickle.load() can execute arbitrary code. Use with trusted data only." -ForegroundColor Yellow
    }

    # Check for shell=True
    if ($pythonDiff | Select-String -Pattern '^\+.*subprocess.*shell=True' -Quiet) {
        Write-Host "⚠️  WARNING: subprocess with shell=True detected" -ForegroundColor Yellow
        Write-Host "   This can lead to shell injection vulnerabilities." -ForegroundColor Yellow
    }
}

# ============================================================================
# Final result
# ============================================================================
Write-Host ""

if ($issues -gt 0) {
    Write-Host "❌ Pre-commit check FAILED with $issues issue(s)!" -ForegroundColor Red
    Write-Host ""
    Write-Host "To bypass this check (NOT RECOMMENDED):" -ForegroundColor Yellow
    Write-Host "  git commit --no-verify" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "To fix the issues:" -ForegroundColor Cyan
    Write-Host "  1. Remove sensitive files from staging" -ForegroundColor Cyan
    Write-Host "  2. Review and remove any secrets from code" -ForegroundColor Cyan
    Write-Host "  3. Use environment variables for secrets" -ForegroundColor Cyan
    Write-Host "  4. Ensure .gitignore is properly configured" -ForegroundColor Cyan
    Write-Host ""
    exit 1
} else {
    Write-Host "✅ Pre-commit security checks passed!" -ForegroundColor Green
    Write-Host ""
    exit 0
}
