# Git Security Guide

This guide explains how to safely use Git with the PurpleProbe backend to prevent accidentally committing secrets and sensitive data.

## Table of Contents

- [Quick Start](#quick-start)
- [What's Being Ignored](#whats-being-ignored)
- [Common Mistakes](#common-mistakes)
- [Pre-Commit Hooks](#pre-commit-hooks)
- [What To Do If Secrets Are Committed](#what-to-do-if-secrets-are-committed)
- [Best Practices](#best-practices)

## Quick Start

### Initial Setup

```powershell
# 1. Run the security setup script
.\setup-git-security.ps1

# 2. Create your .env file from the template
Copy-Item .env.example .env

# 3. Fill in real secrets (this file is ignored by git)
notepad .env

# 4. Verify .env is ignored
git status  # Should NOT show .env

# 5. Test the pre-commit hook
git add .
git commit -m "test"  # Hook will scan for secrets
```

### Before Every Commit

```bash
# Always check what you're about to commit
git status
git diff --cached

# The pre-commit hook will automatically check for:
# ✓ .env files
# ✓ Secret patterns (passwords, API keys, tokens)
# ✓ Sensitive filenames (.pem, .key, etc.)
# ✓ Large files
# ✓ Common security issues
```

## What's Being Ignored

### 🔴 CRITICAL - Never Commit These

```
.env                    # Environment variables with secrets
.env.local             # Local environment overrides
.env.production        # Production secrets
*.pem                  # SSL certificates
*.key                  # Private keys
*.crt                  # Certificates
id_rsa                 # SSH private keys
credentials.json       # Service account credentials
secrets.json           # Secret files
*.db                   # Database files
*.sql                  # Database dumps
```

### 🟡 WARNING - Usually Don't Commit

```
*.log                  # Log files (may contain sensitive data)
dump.rdb              # Redis dumps (may contain session data)
docker-compose.override.yml  # May contain secrets
local_settings.py     # Local configuration
*.backup              # Backup files
```

### 🟢 OK TO COMMIT

```
.env.example          # Template with placeholder values
.gitignore            # Git ignore rules
requirements.txt      # Python dependencies
Dockerfile            # Container definitions
*.py                  # Source code (without hardcoded secrets)
```

## Common Mistakes

### ❌ Mistake 1: Committing .env Files

```bash
# WRONG - This will commit your secrets!
git add .
git commit -m "update config"  # .env gets committed

# RIGHT - Explicitly exclude .env
git add app/
git add requirements.txt
git commit -m "update config"
```

**Prevention**: The pre-commit hook will catch this automatically.

### ❌ Mistake 2: Hardcoding Secrets in Code

```python
# WRONG - Secret in code
API_KEY = "sk_live_abc123def456"
DATABASE_URL = "postgresql://user:password@localhost/db"

# RIGHT - Use environment variables
import os
API_KEY = os.getenv("API_KEY")
DATABASE_URL = os.getenv("DATABASE_URL")
```

**Prevention**: The pre-commit hook scans for these patterns.

### ❌ Mistake 3: Committing Database Files

```bash
# WRONG - Committing database with real data
git add dev.db
git commit -m "add database"

# RIGHT - Use migrations, not database files
git add alembic/versions/001_initial.py
git commit -m "add initial migration"
```

**Prevention**: `.gitignore` excludes all `*.db` files.

### ❌ Mistake 4: Using Weak Secrets in .env.example

```bash
# WRONG - Real secrets in template
JWT_SECRET=my_actual_secret_key_12345

# RIGHT - Placeholder values only
JWT_SECRET=GENERATE_A_SECURE_RANDOM_SECRET_HERE
```

**Check**: `.env.example` should have NO real secrets.

### ❌ Mistake 5: Committing Docker Override Files

```yaml
# docker-compose.override.yml - Should NOT be committed
services:
  api:
    environment:
      DATABASE_URL: postgresql://admin:RealPassword123@localhost/prod
```

**Prevention**: `.gitignore` excludes `docker-compose.override.yml`.

## Pre-Commit Hooks

### How They Work

Pre-commit hooks run automatically before each commit:

```
You: git commit -m "my changes"
  ↓
Hook: Scans staged files for secrets
  ↓
Hook: Checks for sensitive filenames
  ↓
Hook: Validates code patterns
  ↓
If problems found: ❌ COMMIT BLOCKED
If all clear: ✅ COMMIT PROCEEDS
```

### What The Hooks Check

1. **Environment Files**
   - Blocks commits of `.env`, `.env.local`, etc.
   - Allows `.env.example`

2. **Secret Patterns**
   - `password = "..."`
   - `api_key = "..."`
   - `JWT_SECRET = "weak-secret"`
   - `postgresql://user:pass@host`
   - AWS keys, GitHub tokens, Stripe keys
   - Private key headers

3. **Sensitive Filenames**
   - Private keys (`.pem`, `.key`)
   - Certificates (`.crt`, `.cer`)
   - Keystores (`.jks`, `.p12`)
   - Database dumps (`.sql`, `.dump`)
   - Redis dumps (`dump.rdb`)

4. **Code Security**
   - `eval()` usage (dangerous)
   - `pickle.load()` (can execute code)
   - `subprocess(..., shell=True)` (injection risk)

5. **Large Files**
   - Files > 1MB (may be database dumps)

### Bypassing The Hook (Use Sparingly!)

```bash
# ONLY if you're absolutely sure it's safe
git commit --no-verify -m "my message"
```

**⚠️ Warning**: Only bypass the hook when you're certain no secrets are being committed. If in doubt, ask for review.

## What To Do If Secrets Are Committed

### 🚨 IMMEDIATE ACTIONS

If you've committed secrets to git (even locally):

#### 1. STOP - Don't Push!

```bash
# Check if already pushed
git log origin/main..HEAD

# If commits are only local - good!
# If already pushed - follow "Already Pushed" section
```

#### 2. Rotate ALL Compromised Secrets

**Act as if the secrets are already compromised:**

```bash
# Generate new secrets
python -c "import secrets; print(secrets.token_urlsafe(32))"

# Update .env with new secrets
# Update production environment variables
# Restart services
```

**What to rotate:**
- JWT_SECRET → Invalidates all sessions
- ENCRYPTION_KEY → Re-encrypt all sensitive data
- DATABASE_PASSWORD → Update in both app and database
- API_KEYS → Regenerate in provider dashboards
- SSL_CERTIFICATES → Regenerate and redeploy

#### 3. Remove from Git History

**If NOT yet pushed:**

```bash
# Option A: Amend last commit
git reset HEAD~1
git add <files-without-secrets>
git commit -m "original message"

# Option B: Interactive rebase
git rebase -i HEAD~3  # For last 3 commits
# Mark commits with secrets as 'drop' or 'edit'
```

**If already pushed:**

```bash
# Use BFG Repo-Cleaner (recommended)
# Download from: https://reps.io/bfg

# Remove .env from entire history
bfg --delete-files .env

# Clean up
git reflog expire --expire=now --all
git gc --prune=now --aggressive

# Force push (coordinate with team!)
git push --force origin main
```

**⚠️ Critical**: After force push, all team members must:

```bash
git fetch origin
git reset --hard origin/main
```

#### 4. Verify Removal

```bash
# Search entire history for secrets
git log -p | grep -i "password\|secret\|key"

# Use truffleHog to scan
pip install truffleHog
truffleHog --regex --entropy=False .
```

#### 5. Document & Learn

- Document what happened (incident report)
- Update team on new credentials
- Review why it happened
- Update processes to prevent recurrence

### Already Pushed to Public Repository?

**🚨 This is a CRITICAL security incident!**

1. **Assume complete compromise**
   - Rotate every secret in the entire system
   - Check logs for unauthorized access
   - Consider the breach active until proven otherwise

2. **Notify stakeholders**
   - Security team
   - Management
   - Affected users (if personal data exposed)

3. **Follow incident response plan**
   - See `SECURITY.md` for procedures

4. **Legal/compliance**
   - May need to report breach (GDPR, etc.)
   - Consult legal team

## Best Practices

### ✅ DO

1. **Use Environment Variables**
   ```python
   import os
   SECRET = os.getenv("SECRET_KEY")
   ```

2. **Keep .env.example Updated**
   ```bash
   # When adding new env var
   echo "NEW_VAR=placeholder_value" >> .env.example
   git add .env.example
   ```

3. **Review Before Committing**
   ```bash
   git diff --cached  # Review exactly what's being committed
   ```

4. **Use Descriptive Commit Messages**
   ```bash
   git commit -m "Add rate limiting to auth endpoints"
   # Not: git commit -m "updates"
   ```

5. **Keep .gitignore Updated**
   ```bash
   # Add new patterns as needed
   echo "new-sensitive-file-pattern" >> .gitignore
   ```

6. **Test Hooks Work**
   ```bash
   # Try to commit a fake secret
   echo "password=test123" > test.py
   git add test.py
   git commit -m "test"  # Should be blocked!
   rm test.py
   ```

7. **Use Git Attributes**
   ```bash
   # .gitattributes ensures consistent line endings
   * text=auto eol=lf
   ```

### ❌ DON'T

1. **Don't Commit Binary Database Files**
   - Use migrations instead
   - Use seed scripts for test data

2. **Don't Commit Log Files**
   - They grow infinitely
   - May contain sensitive data
   - Configure logging to external service

3. **Don't Commit IDE Config**
   - `.vscode/`, `.idea/` are personal
   - Use `.editorconfig` for shared settings

4. **Don't Commit Compiled Files**
   - `__pycache__/`, `*.pyc` are generated
   - Can be rebuilt anytime

5. **Don't Use `git add .` Blindly**
   - Review what's being staged
   - Use `git add -p` for interactive staging

6. **Don't Bypass Hooks Without Review**
   - `--no-verify` skips security checks
   - Only use when absolutely necessary

7. **Don't Store Secrets in Code Comments**
   ```python
   # TODO: Remove this before commit
   # API_KEY = "sk_live_abc123"  # <- Still visible in git!
   ```

## Secret Management Hierarchy

**Security Level** → **Where to Store**

🔴 **Production Secrets** → Secrets Manager (AWS, Vault, Azure Key Vault)
- Never in git
- Never in environment variables on shared systems
- Rotated regularly
- Audited access

🟡 **Development Secrets** → `.env` file (local only)
- In `.gitignore`
- Different from production
- OK if compromised (don't use real API keys)
- Document in `.env.example`

🟢 **Non-Secrets** → Code or config files
- Public API endpoints
- Feature flags
- Non-sensitive settings
- Can be committed

## Verification Checklist

Before every commit, verify:

```bash
☐ Run git status - anything unexpected?
☐ Run git diff --cached - review all changes
☐ Check for hardcoded passwords/keys
☐ Ensure .env is not staged
☐ Ensure no .db/.sql files are staged
☐ Large files are intentional
☐ Pre-commit hook passes
☐ Commit message is descriptive
```

Before every push, verify:

```bash
☐ All tests pass
☐ No secrets in recent commits
☐ Code review completed (if required)
☐ Pushing to correct branch
☐ Not force-pushing to protected branches
```

## Tools & Commands

### Check What's Ignored

```bash
# Check if specific file is ignored
git check-ignore -v .env

# List all ignored files
git status --ignored

# See what would be committed
git status
git diff --cached
```

### Search for Secrets

```bash
# Search staged files
git diff --cached | grep -i "password\|secret\|key"

# Search entire repository
git grep -i "password" $(git rev-list --all)

# Search with regex
git log -p | grep -E "(password|secret|key)\s*=\s*['\"]"
```

### Clean Working Directory

```bash
# Remove untracked files (careful!)
git clean -fd

# Remove ignored files too
git clean -fdx

# Preview what would be removed
git clean -fdn
```

### Undo Mistakes

```bash
# Unstage file (keep changes)
git reset HEAD file.py

# Discard local changes
git checkout -- file.py

# Undo last commit (keep changes)
git reset --soft HEAD~1

# Undo last commit (discard changes)
git reset --hard HEAD~1
```

## Additional Resources

### Documentation

- [Git Official Documentation](https://git-scm.com/doc)
- [GitHub Secret Scanning](https://docs.github.com/en/code-security/secret-scanning)
- [GitLab Secret Detection](https://docs.gitlab.com/ee/user/application_security/secret_detection/)

### Security Tools

1. **git-secrets** (AWS)
   - https://github.com/awslabs/git-secrets
   - Prevents committing secrets

2. **truffleHog**
   - https://github.com/trufflesecurity/trufflehog
   - Scans for secrets in git history

3. **git-crypt**
   - https://github.com/AGWA/git-crypt
   - Transparent encryption in git

4. **pre-commit**
   - https://pre-commit.com/
   - Multi-language pre-commit hooks

5. **detect-secrets**
   - https://github.com/Yelp/detect-secrets
   - Detects secrets in code

### Our Security Documents

- `SECURITY.md` - Full security guide
- `.gitignore` - What's being ignored
- `setup-git-security.ps1` - Setup script
- `.git-hooks/pre-commit` - Pre-commit hook (Linux/Mac)
- `.git-hooks/pre-commit.ps1` - Pre-commit hook (Windows)

## Getting Help

### Something Went Wrong?

1. **Don't panic** - Most git operations are reversible
2. **Don't push** - If you're unsure, don't push yet
3. **Ask for help** - Better to ask than to compromise security
4. **Document** - What you did, what happened, what you tried

### Support Channels

- **Security Team**: security@yourcompany.com
- **Internal**: #security Slack channel
- **Git Help**: `git --help` or `git <command> --help`

---

**Remember**: It's better to be overly cautious than to accidentally commit secrets. When in doubt, ask!

🔐 **Stay Secure!**
