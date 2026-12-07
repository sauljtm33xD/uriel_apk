#!/usr/bin/env bash
# ============================================================
#  URIEL VM BOOTSTRAP v1.3 — 2026-12-06
#  Ejecutar como root en VPS Ubuntu 24.04:  bash uriel_bootstrap_v1.3.sh
#
#  Correcciones v1.3 (vs v1.2):
#   - Heredoc del toolchain CITADO ('EOS') con defaults dentro:
#     las variables ya no se pierden y $HOME es el del usuario uriel.
#   - log() corregido: "$*" en vez de "$_".
#   - Cron corregido: '* * * *' en vez de '_ _ _'.
#   - PATH/JAVA_HOME exportados DENTRO del heredoc antes de sdkmanager.
#  Estado: [NO VERIFICADO] — probar en VPS desechable primero.
# ============================================================
set -euo pipefail

URIEL_USER="uriel"
SSH_PUBKEY=""
GRADLE_VERSION="8.7"
NODE_MAJOR="22"

log() { echo "[URIEL] $(date -u +%Y-%m-%dT%H:%M:%SZ) $*"; }

# --- 1. Base del sistema ---------------------------------------
log "Actualizando sistema e instalando paquetes base..."
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get upgrade -y -qq
apt-get install -y -qq curl wget git jq unzip zip xz-utils build-essential \
  python3 python3-venv python3-pip ca-certificates gnupg tmux htop file \
  ripgrep fonts-liberation xvfb dbus-x11

# --- 2. Swap + sysctl -------------------------------------------
log "Configurando swap 4G..."
if [ ! -f /swapfile ]; then
  fallocate -l 4G /swapfile
  chmod 600 /swapfile
  mkswap /swapfile
  swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi
cat > /etc/sysctl.d/99-uriel.conf <<'EOF'
vm.swappiness=10
vm.vfs_cache_pressure=50
EOF
sysctl --system >/dev/null

# --- 3. Docker ---------------------------------------------------
log "Instalando Docker..."
curl -fsSL https://get.docker.com | sh
systemctl enable --now docker

# --- 4. Usuario dedicado NO-ROOT ---------------------------------
log "Creando usuario '${URIEL_USER}'..."
if ! id -u "${URIEL_USER}" >/dev/null 2>&1; then
  useradd -m -s /bin/bash "${URIEL_USER}"
fi
usermod -aG sudo,docker "${URIEL_USER}"
if [ -n "${SSH_PUBKEY}" ]; then
  install -d -m 700 -o "${URIEL_USER}" -g "${URIEL_USER}" "/home/${URIEL_USER}/.ssh"
  echo "${SSH_PUBKEY}" > "/home/${URIEL_USER}/.ssh/authorized_keys"
  chmod 600 "/home/${URIEL_USER}/.ssh/authorized_keys"
  chown "${URIEL_USER}:${URIEL_USER}" "/home/${URIEL_USER}/.ssh/authorized_keys"
else
  log "AVISO: sin SSH_PUBKEY. Define contraseña: passwd ${URIEL_USER}"
fi
mkdir -p "/home/${URIEL_USER}/workspace"
chown -R "${URIEL_USER}:${URIEL_USER}" "/home/${URIEL_USER}"

# --- 5. Toolchain: JDK 17 + Android SDK + Gradle -----------------
# Heredoc CITADO: $HOME se expande dentro como home de 'uriel'.
# Las variables con valores por defecto se definen dentro (sudo las
# habría descartado si se pasaran por entorno).
log "Instalando JDK 17, Android SDK y Gradle ${GRADLE_VERSION}..."
sudo -u "${URIEL_USER}" bash <<'EOS'
set -euo pipefail
ANDROID_CMDTOOLS_URL="${ANDROID_CMDTOOLS_URL:-https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip}"
GRADLE_VERSION="${GRADLE_VERSION:-8.7}"

mkdir -p ~/tools ~/Android/Sdk/cmdline-tools
cd ~/tools

# JDK 17 (Temurin)
if [ ! -x jdk-17/bin/java ]; then
  curl -fsSL "https://api.adoptium.net/v3/binary/latest/17/ga/linux/x64/jdk/hotspot/normal/eclipse" -o jdk17.tar.gz
  mkdir -p jdk-17 && tar -xzf jdk17.tar.gz -C jdk-17 --strip-components=1 && rm jdk17.tar.gz
fi
export JAVA_HOME="$HOME/tools/jdk-17"
export PATH="$JAVA_HOME/bin:$PATH"

# Android cmdline-tools (verifica la URL si esta versión da 404)
if [ ! -x "$HOME/Android/Sdk/cmdline-tools/latest/bin/sdkmanager" ]; then
  curl -fsSL "$ANDROID_CMDTOOLS_URL" -o /tmp/cmdtools.zip
  unzip -q /tmp/cmdtools.zip -d /tmp/cmdtools
  mv /tmp/cmdtools/cmdline-tools "$HOME/Android/Sdk/cmdline-tools/latest"
fi

yes | "$HOME/Android/Sdk/cmdline-tools/latest/bin/sdkmanager" --licenses >/dev/null || true
"$HOME/Android/Sdk/cmdline-tools/latest/bin/sdkmanager" \
  "platform-tools" "platforms;android-34" "build-tools;34.0.0" >/dev/null

# Gradle
if [ ! -d "$HOME/gradle-$GRADLE_VERSION" ]; then
  curl -fsSL "https://services.gradle.org/distributions/gradle-$GRADLE_VERSION-bin.zip" -o /tmp/gradle.zip
  unzip -q /tmp/gradle.zip -d "$HOME/"
fi

# Perfil del shell (heredoc citado: se escribe literal)
if ! grep -q "JAVA_HOME" ~/.profile; then
cat >> ~/.profile <<'PROF'
export JAVA_HOME=$HOME/tools/jdk-17
export ANDROID_HOME=$HOME/Android/Sdk
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$HOME/gradle-8.7/bin:$HOME/.local/bin:$PATH"
export GRADLE_OPTS="-Dorg.gradle.daemon=false -Dorg.gradle.workers.max=2 -Xmx2g"
PROF
fi
EOS

# --- 6. Node LTS + servidores MCP oficiales ----------------------
log "Instalando Node ${NODE_MAJOR}.x y servidores MCP..."
curl -fsSL "https://deb.nodesource.com/setup_${NODE_MAJOR}.x" -o /tmp/node_setup.sh
bash /tmp/node_setup.sh
apt-get install -y -qq nodejs
npm install -g --silent \
  @modelcontextprotocol/server-memory \
  @modelcontextprotocol/server-filesystem \
  @modelcontextprotocol/server-github \
  mcp-server-fetch \
  mcp-server-git

# --- 7. Cron base de U.R.I.E.L. (corregido: '*' no '_') ----------
log "Registrando cron base (heartbeat diario 07:00 UTC)..."
CRON_FILE="/var/spool/cron/crontabs/${URIEL_USER}"
touch "${CRON_FILE}"
if ! grep -q "uriel-heartbeat" "${CRON_FILE}"; then
cat >> "${CRON_FILE}" <<'CRON'
# uriel-heartbeat: verificación diaria del workspace
0 7 * * * cd /home/uriel/workspace && ls -la > /home/uriel/workspace/.heartbeat.log 2>&1
CRON
fi
chown "${URIEL_USER}:crontab" "${CRON_FILE}" 2>/dev/null || chown "${URIEL_USER}" "${CRON_FILE}"

# --- 8. Verificación y resumen -----------------------------------
log "Verificando instalación..."
su - "${URIEL_USER}" -c 'java -version 2>&1 | head -1; node -v; ls ~/Android/Sdk' \
  || log "AVISO: revisa la salida anterior"

IP=$(curl -fsSL https://api.ipify.org 2>/dev/null || echo "<ip-de-tu-vps>")
cat <<RESUMEN

==========================================================
 URIEL BOOTSTRAP v1.3 COMPLETADO — $(date -u +%FT%TZ)
 SSH:        ssh ${URIEL_USER}@${IP}
 Workspace:  /home/${URIEL_USER}/workspace
 Pendientes manuales:
   1) OpenSandbox:   uvx opensandbox-server init-config ~/.sandbox.toml --example docker
   2) REA:           npx rea-agents setup  (solo software propio/autorizado)
   3) PAT de GitHub: en variable de entorno del usuario, NUNCA en el chat
 Estado: [NO VERIFICADO] hasta primera ejecución real.
==========================================================
RESUMEN
log "Fin."
