#!/usr/bin/env bash
# Shared bootstrap for deployment tools. Source this file, then call
# luz_load_config <tool>. Non-secret parameters have one source in config/.
luz_load_config() {
    local tool=${1:?tool name required} source_file generated_file
    [[ "$tool" =~ ^[a-z][a-z0-9_-]*$ ]] || { echo "invalid config tool name" >&2; return 2; }
    export LUZ_CONFIG_ROOT=${LUZ_CONFIG_ROOT:-/opt/luz/config}
    source_file=$LUZ_CONFIG_ROOT/tools/$tool.env
    generated_file=$LUZ_CONFIG_ROOT/generated/logging.env
    [ -f "$source_file" ] && [ -f "$generated_file" ] || {
        echo "missing tool config or generated/logging.env; run config_bundle.py check/render" >&2
        return 2
    }
    # Reviewed literals only; config_bundle.py checks the shell/dotenv subset.
    # shellcheck disable=SC1090
    . "$source_file"
    if [ "$tool" = backup ] && [ -n "${BACKUP_SECRETS_FILE:-}" ] && [ -f "$BACKUP_SECRETS_FILE" ]; then
        # shellcheck disable=SC1090
        . "$BACKUP_SECRETS_FILE"
    fi
    # Override stale inherited environment values before invoking Compose.
    # shellcheck disable=SC1090
    . "$generated_file"
    export LUZ_LOG_MAX_SIZE_MB LUZ_LOG_MAX_FILES LUZ_NGINX_LOG_MAX_SIZE_MB LUZ_NGINX_LOG_MAX_FILES
    export LUZ_TEXTFILE_DIR LUZ_WAL_DIR
    COMPOSE_FILE=$LUZ_CONFIG_ROOT/deploy/docker-compose.prod.yml
    TEXTFILE_DIR=${LUZ_TEXTFILE_DIR:?missing generated textfile directory}
    WAL_DIR=${LUZ_WAL_DIR:?missing generated WAL directory}
}
