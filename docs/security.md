# NOVA Agent - Security Guide

## Security Architecture

### Authentication

#### JWT Tokens
- Tokens expire after 24 hours
- Tokens include user ID, email, role, and JWT ID
- Tokens can be revoked via session management
- Secret key must be changed in production

#### API Keys
- Keys are hashed with SHA-256 before storage
- Only key prefix is displayed to users
- Keys can be scoped to specific permissions
- Keys can be revoked at any time

#### Password Security
- Passwords are hashed using PBKDF2 with SHA-256
- Random salt is generated for each password
- 100,000 iterations for key derivation

### Authorization

#### Role-Based Access Control (RBAC)
- **User**: Standard user permissions
- **Admin**: Administrative permissions
- **Super Admin**: Full system access

#### Resource Ownership
- Users can only access their own resources
- Project isolation prevents cross-project access
- Server-side ownership checks on all endpoints

### Security Controls

#### Rate Limiting
- Login: 5 attempts per minute
- Registration: 3 attempts per 5 minutes
- Chat: 30 requests per minute
- Default: 100 requests per minute

#### Input Validation
- All inputs validated server-side
- Pydantic schemas for request validation
- SQL injection prevention via ORM
- XSS prevention via output encoding

#### File Security
- File type validation
- File size limits
- MIME type verification
- Secure storage paths
- Path traversal prevention

#### Code Execution Security
- AST-based static analysis
- Dangerous module blocking
- Resource limits (CPU, memory, timeout)
- Filesystem isolation
- Network restrictions

#### SSRF Protection
- Block localhost access
- Block private IP ranges
- Block cloud metadata endpoints
- Validate allowed domains

### Audit Logging

All security events are logged:
- Login attempts (success/failure)
- Logout events
- API key creation/revocation
- Permission changes
- Resource access

### Data Protection

#### Secrets Management
- Never commit .env files
- Mask secrets in logs
- Use environment variables
- Rotate secrets regularly

#### User Data Isolation
- Database-level user isolation
- Project-level data isolation
- Conversation-level isolation
- Memory-level isolation

### Deployment Security

#### Production Checklist
1. Change JWT_SECRET
2. Change default database password
3. Enable HTTPS
4. Configure CORS properly
5. Set up rate limiting
6. Enable audit logging
7. Configure backup strategy
8. Set up monitoring

#### Docker Security
- Use non-root containers
- Use minimal base images
- Pin dependency versions
- Health checks configured
- No secrets in images

### Security Testing

Regular security testing should include:
- Authentication bypass attempts
- Authorization bypass attempts
- IDOR testing
- SQL injection testing
- XSS testing
- SSRF testing
- File upload abuse testing
- Rate limit bypass testing

### Incident Response

If a security incident is detected:
1. Log the event
2. Notify administrators
3. Block malicious IPs
4. Revoke compromised credentials
5. Review audit logs
6. Update security controls
