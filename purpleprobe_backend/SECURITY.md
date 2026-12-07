# Security Guide

This document outlines the security features, best practices, and configuration requirements for PurpleProbe Backend.

## Table of Contents

- [Security Features](#security-features)
- [Configuration Requirements](#configuration-requirements)
- [Deployment Security](#deployment-security)
- [Security Checklist](#security-checklist)
- [Reporting Security Issues](#reporting-security-issues)

## Security Features

### Authentication & Authorization

- **JWT-based authentication** with configurable expiration times
- **Role-based access control** (Owner, Admin, Operator)
- **Multi-tenant isolation** - All data is scoped to organizations
- **Rate limiting** on authentication endpoints to prevent brute force attacks
- **Constant-time password verification** to prevent timing attacks
- **Strong password policy** enforcement (12+ chars, complexity requirements)

### Data Protection

- **Separate encryption keys** for data at rest (independent from JWT secrets)
- **Fernet symmetric encryption** for sensitive data (API keys)
- **Bcrypt password hashing** with automatic salt generation
- **Encrypted database connections** support (PostgreSQL SSL)

### Input Validation

- **Strict input validation** for all user inputs
- **Command injection prevention** for sandbox targets
- **SQL injection protection** via SQLAlchemy ORM with parameter validation
- **ReDoS prevention** using regex module with timeout
- **Allowlist validation** for enumeration parameters

### Network Security

- **CORS restrictions** with explicit origins and methods
- **Security headers** (X-Frame-Options, X-Content-Type-Options, HSTS)
- **TLS/HTTPS recommended** for production deployments
- **Rate limiting** on all public endpoints

### Container Security

- **Sandboxed tool execution** with resource limits
- **Network isolation** for sandbox containers
- **Docker socket proxy** support to limit daemon access
- **Read-only container filesystems** where possible

### Logging & Monitoring

- **Security event logging** for authentication events
- **Failed login attempt tracking** with IP addresses
- **Audit trail** for administrative actions
- **Structured logging** for security events

## Configuration Requirements

### Critical Secrets (REQUIRED for Production)

#### 1. JWT Secret

The JWT secret must be a cryptographically strong random string of at least 32 characters.

```bash
# Generate a secure JWT secret
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Add to `.env`:
```bash
JWT_SECRET=<your-generated-secret-here>
```

**Warning**: Never use the default value in production. The application will refuse to start with weak secrets in production mode.

#### 2. Encryption Key

The encryption key must be a valid Fernet key (separate from JWT secret).

```bash
# Generate a secure encryption key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Add to `.env`:
```bash
ENCRYPTION_KEY=<your-generated-key-here>
```

#### 3. Database Credentials

Never use default database credentials in production.

```bash
POSTGRES_USER=your_db_user
POSTGRES_PASSWORD=<strong-random-password>
POSTGRES_DB=purpleprobe
```

Generate a strong database password:
```bash
python -c "import secrets; print(secrets.token_urlsafe(24))"
```

### Environment-Specific Settings

#### Development

```bash
ENVIRONMENT=development
DEBUG=true  # Can be true for development
DATABASE_URL=sqlite+aiosqlite:///./dev.db  # SQLite is OK for dev
```

#### Production

```bash
ENVIRONMENT=production
DEBUG=false  # Must be false in production
DATABASE_URL=postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
```

### CORS Configuration

Restrict CORS origins to your frontend domains only:

```bash
CORS_ORIGINS=["https://yourdomain.com", "https://app.yourdomain.com"]
```

Never use `["*"]` in production.

## Deployment Security

### Docker Deployment

#### Basic Deployment

```bash
# Generate secrets first
export JWT_SECRET=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
export ENCRYPTION_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
export POSTGRES_PASSWORD=$(python -c "import secrets; print(secrets.token_urlsafe(24))")

# Start services
docker-compose up -d
```

#### Secure Deployment (Recommended)

Use the Docker socket proxy to restrict worker permissions:

```bash
docker-compose -f docker-compose.yml -f docker-compose.secure.yml up -d
```

This configuration:
- Limits Docker daemon access through a proxy
- Prevents privilege escalation
- Reduces attack surface

### TLS/HTTPS

Always use TLS in production. Configure your reverse proxy (nginx, Traefik, etc.) to terminate TLS:

```nginx
server {
    listen 443 ssl http2;
    server_name api.yourdomain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    location / {
        proxy_pass http://localhost:8787;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Database Security

#### PostgreSQL Configuration

1. **Network isolation**: Don't expose PostgreSQL port to the internet
2. **Strong authentication**: Use strong passwords and restrict host-based authentication
3. **Encrypted connections**: Enable SSL/TLS for database connections
4. **Regular backups**: Implement automated backup strategy
5. **Principle of least privilege**: Create dedicated user with minimal permissions

#### Connection Security

For SSL connections, update `DATABASE_URL`:

```bash
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db?ssl=require
```

### Redis Security

1. **Bind to localhost** or private network only
2. **Enable authentication**: Set `requirepass` in redis.conf
3. **Disable dangerous commands**: Use `rename-command` to disable FLUSHALL, etc.

```bash
# In redis.conf
bind 127.0.0.1 ::1
requirepass <strong-random-password>
rename-command FLUSHALL ""
rename-command FLUSHDB ""
rename-command CONFIG ""
```

## Security Checklist

### Pre-Deployment Checklist

- [ ] Generate and set strong JWT_SECRET (32+ characters)
- [ ] Generate and set separate ENCRYPTION_KEY
- [ ] Change all default passwords (database, Redis)
- [ ] Set ENVIRONMENT=production
- [ ] Set DEBUG=false
- [ ] Configure proper CORS_ORIGINS (no wildcards)
- [ ] Enable TLS/HTTPS
- [ ] Configure secure database connections (SSL)
- [ ] Set up Docker socket proxy (recommended)
- [ ] Configure rate limiting backend (Redis recommended)
- [ ] Set up monitoring and alerting
- [ ] Review and configure guardrails/intercept rules
- [ ] Enable security event logging
- [ ] Set up regular database backups
- [ ] Configure log aggregation/SIEM

### Post-Deployment Checklist

- [ ] Verify authentication is working
- [ ] Test rate limiting on auth endpoints
- [ ] Verify CORS restrictions
- [ ] Check security headers are present
- [ ] Test sandbox isolation
- [ ] Verify database encryption at rest (if applicable)
- [ ] Test password policy enforcement
- [ ] Verify audit logs are being generated
- [ ] Run security scan (OWASP ZAP, etc.)
- [ ] Review exposed ports and services
- [ ] Test backup and restore procedures

### Ongoing Security Maintenance

- [ ] Regular dependency updates (`pip-audit`, Dependabot)
- [ ] Security patch monitoring
- [ ] Regular security audits
- [ ] Log monitoring and analysis
- [ ] Incident response plan review
- [ ] Secret rotation strategy
- [ ] Access review (users and permissions)
- [ ] Backup verification
- [ ] Penetration testing (annual or after major changes)

## Security Best Practices

### Secret Management

**DO:**
- ✅ Use environment variables for all secrets
- ✅ Use a dedicated secrets manager (AWS Secrets Manager, HashiCorp Vault) in production
- ✅ Rotate secrets regularly (at least annually)
- ✅ Use separate secrets for different environments
- ✅ Store secrets encrypted at rest
- ✅ Audit secret access

**DON'T:**
- ❌ Commit secrets to version control
- ❌ Use default secrets in production
- ❌ Share secrets via email or chat
- ❌ Reuse secrets across environments
- ❌ Store secrets in plain text
- ❌ Use weak or guessable secrets

### Password Policy

**Requirements enforced by the system:**
- Minimum 12 characters
- At least one uppercase letter
- At least one lowercase letter
- At least one number
- At least one special character
- Not in common password list

**Recommendations:**
- Use a password manager
- Enable MFA when available (future feature)
- Rotate passwords periodically
- Use unique passwords per account

### API Security

**Rate Limits:**
- Authentication endpoints: 5 requests/minute
- Token refresh: 10 requests/minute
- General API: 100 requests/minute, 2000 requests/hour

**Best Practices:**
- Always use HTTPS in production
- Include API version in URLs
- Validate all inputs
- Use least privilege principle
- Implement request signing for sensitive operations
- Monitor for anomalous patterns

### Container Security

**Sandbox Configuration:**
- Network isolation (default: none)
- Resource limits (CPU, memory)
- Read-only root filesystem
- No privileged mode
- Timeout enforcement

**Best Practices:**
- Keep base images updated
- Use minimal base images
- Scan images for vulnerabilities
- Don't run as root
- Use Docker socket proxy
- Implement network segmentation

## Security Monitoring

### Key Metrics to Monitor

1. **Authentication Events**
   - Failed login attempts (threshold: 5+/minute from single IP)
   - Account lockouts
   - Password reset requests
   - Successful logins from new IPs

2. **API Usage**
   - Rate limit violations
   - 401/403 errors (threshold: 10+/minute)
   - Unusual request patterns
   - Large response payloads

3. **System Health**
   - Resource exhaustion
   - Database connection errors
   - Container failures
   - Unexpected restarts

4. **Security Events**
   - Sandbox escapes (should never happen)
   - Guardrail violations
   - Approval requests
   - Administrative actions

### Log Aggregation

Recommended setup:
- **Local**: ELK Stack (Elasticsearch, Logstash, Kibana)
- **Cloud**: CloudWatch, Datadog, Splunk

Example logging configuration:

```python
LOGGING = {
    'version': 1,
    'handlers': {
        'security': {
            'class': 'logging.handlers.SysLogHandler',
            'address': ('localhost', 514),
            'facility': 'auth',
        },
    },
    'loggers': {
        'security': {
            'handlers': ['security'],
            'level': 'INFO',
        },
    },
}
```

## Incident Response

### Security Incident Procedure

1. **Detection**: Identify and verify the incident
2. **Containment**: Isolate affected systems
3. **Eradication**: Remove the threat
4. **Recovery**: Restore normal operations
5. **Lessons Learned**: Document and improve

### Emergency Contacts

Maintain an updated list of:
- Security team contacts
- On-call rotation
- Escalation procedures
- External security consultants
- Cloud provider support

### Security Incident Categories

1. **Critical**: Active breach, data exfiltration
   - Response time: Immediate
   - Notify: Security team, management, legal

2. **High**: Attempted breach, vulnerability exploitation
   - Response time: < 1 hour
   - Notify: Security team, DevOps

3. **Medium**: Policy violations, suspicious activity
   - Response time: < 4 hours
   - Notify: Security team

4. **Low**: Minor configuration issues
   - Response time: < 24 hours
   - Notify: DevOps team

## Compliance Considerations

### GDPR

- Right to erasure (data deletion)
- Right to data portability (export)
- Privacy by design
- Data breach notification (< 72 hours)
- Data processing agreements

### SOC 2

- Access controls and logging
- Encryption at rest and in transit
- Change management
- Incident response
- Vendor management

### PCI DSS

(If handling payment data)
- Network segmentation
- Encryption requirements
- Access control
- Regular security testing

## Reporting Security Issues

**DO NOT** open public GitHub issues for security vulnerabilities.

Instead, please email security@yourcompany.com with:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

We aim to respond within 24 hours and provide a fix within 7 days for critical issues.

### Responsible Disclosure

We follow a responsible disclosure policy:
1. Report received and acknowledged
2. Vulnerability verified
3. Fix developed and tested
4. Security advisory published
5. Public disclosure (90 days after fix or by mutual agreement)

## Security Resources

### Tools

- **SAST**: Bandit, Semgrep
- **Dependency Scanning**: Safety, pip-audit
- **Container Scanning**: Trivy, Clair
- **DAST**: OWASP ZAP, Burp Suite
- **Secrets Scanning**: git-secrets, trufflehog

### References

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [OWASP API Security](https://owasp.org/www-project-api-security/)
- [CWE Top 25](https://cwe.mitre.org/top25/)
- [NIST Cybersecurity Framework](https://www.nist.gov/cyberframework)

### Training

- OWASP Secure Coding Practices
- Python Security Best Practices
- Docker Security
- Cloud Security Fundamentals

## Version History

- **v1.1.0** (2026-12-07): Added comprehensive security fixes
  - Separate encryption key management
  - Rate limiting on auth endpoints
  - Input validation for injection prevention
  - ReDoS protection
  - Security headers
  - Docker socket proxy support
  - Enhanced logging
  - Strong password policy

- **v1.0.0**: Initial release

## Support

For security questions or concerns, contact:
- Email: security@yourcompany.com
- Internal: #security Slack channel

---

**Last Updated**: 2026-12-07  
**Next Review**: 2027-03-07 (Quarterly)
