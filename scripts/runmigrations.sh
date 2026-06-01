#!/bin/bash
set -euo pipefail

log_info() { echo -e "[INFO] $(date -u +"%Y-%m-%dT%H:%M:%SZ") PID=$$ - $1" >&1; }
log_warn() { echo -e "[WARN] $(date -u +"%Y-%m-%dT%H:%M:%SZ") PID=$$ - $1" >&1; }
log_error() { echo -e "[ERROR] $(date -u +"%Y-%m-%dT%H:%M:%SZ") PID=$$ - $1" >&2; }

cleanup() {
    log_info "Shutting down gracefully..."
    jobs -p | xargs -r kill 2>/dev/null || true
    exit 0
}
trap cleanup SIGTERM SIGINT SIGQUIT SIGHUP

security_check() {
    if [[ "$(id -u)" -eq 0 ]]; then
        log_error "Security violation: Container is running as root user!"
        exit 1
    fi
    log_info "Security check passed - running as user: $(whoami)"
}

validate_environment() {
    if [[ -z "${DJANGO_SETTINGS_MODULE:-}" ]]; then
        log_error "DJANGO_SETTINGS_MODULE environment variable is required"
        exit 1
    fi
    if [[ "${DJANGO_SETTINGS_MODULE}" == *"prod"* ]]; then
        for var in SECRET_KEY DATABASE_URL; do
            if [[ -z "${!var:-}" ]]; then
                log_error "Production requires '$var' to be set"
                exit 1
            fi
        done
    fi
    log_info "Environment validation passed"
}

wait_for_db() {
    log_info "Waiting for database..."
    if [[ -z "${DATABASE_URL:-}" ]]; then
        log_error "DATABASE_URL not set. Cannot start."
        exit 1
    fi
    local max_attempts=30 attempt=1 backoff=2
    until pg_isready -d "$DATABASE_URL" >/dev/null 2>&1; do
        if [[ $attempt -ge $max_attempts ]]; then
            log_error "Database not ready after $max_attempts attempts. Exiting."
            exit 1
        fi
        log_warn "Database not ready (attempt $attempt/$max_attempts), waiting ${backoff}s..."
        sleep $backoff
        backoff=$(( backoff < 10 ? backoff * 2 : 10 ))
        ((attempt++))
    done
    log_info "Database is ready"
}

main() {
    log_info "Starting migration script..."
    security_check
    validate_environment
    wait_for_db
    python manage.py migrate --noinput
    log_info "Migrations completed successfully"
}

main "$@"
