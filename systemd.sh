#!/usr/bin/env bash
set -euo pipefail

# === Configurable defaults ===
SERVICE_NAME="$(basename "$(pwd)")"
REPO_DIR="$(pwd)"
VENV_DIR="$REPO_DIR/venv"
DOTENV_LOCAL="$REPO_DIR/.env"
SYSTEM_ENV_DIR="/etc/$SERVICE_NAME"
SYSTEM_ENV_FILE="$SYSTEM_ENV_DIR/.env"
SYSTEMD_UNIT_PATH="/etc/systemd/system/$SERVICE_NAME.service"

# Which user should run the service (change if you want)
SERVICE_USER="${SERVICE_USER:-ankes}"

# Detect invoking user for installing packages into venv (if script run via sudo)
INVOKER="${SUDO_USER:-$USER}"

echo "📦 Menyiapkan service: $SERVICE_NAME"
echo "📁 Repo dir: $REPO_DIR"
echo "🐍 Virtualenv dir: $VENV_DIR"
echo "👤 Service will run as: $SERVICE_USER"
echo

# 1) Create service user if not exists (system user, no login)
if ! id -u "$SERVICE_USER" >/dev/null 2>&1; then
    echo "🔐 Membuat system user '$SERVICE_USER'..."
    sudo useradd --system --create-home --shell /usr/sbin/nologin "$SERVICE_USER"
else
    echo "ℹ️ User '$SERVICE_USER' sudah ada."
fi

# 2) Ensure project ownership for service user
echo "🔁 Menetapkan kepemilikan proyek ke $SERVICE_USER..."
sudo mkdir -p "$REPO_DIR"
sudo chown -R "$SERVICE_USER":"$SERVICE_USER" "$REPO_DIR"

# 3) Create virtualenv if missing
if [ ! -d "$VENV_DIR" ]; then
    echo "🐍 Membuat virtualenv di $VENV_DIR..."
    python3 -m venv "$VENV_DIR"
    echo "✅ Virtualenv dibuat."
else
    echo "ℹ️ Virtualenv sudah ada."
fi

# 4) Install requirements into venv using invoker user (safer)
PIP_BIN="$VENV_DIR/bin/pip"
PY_BIN="$VENV_DIR/bin/python"
if [ -f "$REPO_DIR/requirements.txt" ]; then
    echo "📥 Menginstall requirements (dengan $INVOKER)..."
    # Run pip as SERVICE_USER to avoid root-owned files in env (if SUDO)
    sudo -u "$INVOKER" "$PIP_BIN" install --upgrade pip
    sudo -u "$INVOKER" "$PIP_BIN" install -r "$REPO_DIR/requirements.txt"
else
    echo "⚠️ requirements.txt tidak ditemukan, lewati instalasi paket."
fi

# 5) Handle .env: copy to /etc/<service> and set permissions
if [ -f "$DOTENV_LOCAL" ]; then
    echo "🔐 Menyalin .env ke $SYSTEM_ENV_FILE"
    sudo mkdir -p "$SYSTEM_ENV_DIR"
    sudo cp "$DOTENV_LOCAL" "$SYSTEM_ENV_FILE"
    sudo chown root:"$SERVICE_USER" "$SYSTEM_ENV_FILE"
    sudo chmod 640 "$SYSTEM_ENV_FILE"
    echo "✅ .env dipindahkan ke $SYSTEM_ENV_FILE (owner=root,group=$SERVICE_USER,mode=0640)."
else
    echo "⚠️ .env lokal tidak ditemukan di $DOTENV_LOCAL — service akan dibuat tanpa EnvironmentFile."
fi

# 6) Determine ExecStart target (prefer start.sh then main.py)
if [ -x "$REPO_DIR/start.sh" ]; then
    # Use a wrapper to run start.sh via bash and use venv python inside it
    EXEC_CMD="$REPO_DIR/start.sh"
    # Ensure it is owned by service user
    sudo chown "$SERVICE_USER":"$SERVICE_USER" "$REPO_DIR/start.sh"
    sudo chmod +x "$REPO_DIR/start.sh"
    EXEC_START="/bin/bash -c 'cd $REPO_DIR && exec $EXEC_CMD'"
elif [ -f "$REPO_DIR/main.py" ]; then
    EXEC_START="$PY_BIN -u $REPO_DIR/main.py"
else
    echo "❌ Tidak menemukan start.sh yang executable atau main.py di repo. Silakan sediakan salah satunya."
    exit 1
fi

# 7) Create systemd unit file
echo "⚙️ Menulis unit file systemd ke $SYSTEMD_UNIT_PATH..."

# Choose EnvironmentFile line only if system env file exists
ENV_LINE=""
if [ -f "$SYSTEM_ENV_FILE" ]; then
    ENV_LINE="EnvironmentFile=$SYSTEM_ENV_FILE"
fi

sudo tee "$SYSTEMD_UNIT_PATH" > /dev/null <<EOF
[Unit]
Description=Service $SERVICE_NAME
After=network.target
Wants=network-online.target

[Service]
Type=simple
User=$SERVICE_USER
Group=$SERVICE_USER
WorkingDirectory=$REPO_DIR
$ENV_LINE
ExecStart=$EXEC_START
Restart=always
RestartSec=5
Environment=PYTHONUNBUFFERED=1
LimitNOFILE=4096

# Logs will go to journal by default
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

sudo chmod 644 "$SYSTEMD_UNIT_PATH"
echo "✅ Unit file dibuat."

# 8) Reload systemd, enable & start service
echo "🔄 Meng-Reload systemd dan (re)start service..."
sudo systemctl daemon-reload
sudo systemctl enable "$SERVICE_NAME"
sudo systemctl restart "$SERVICE_NAME" || {
    echo "⚠️ Gagal start; menampilkan status & log singkat..."
    sudo systemctl status "$SERVICE_NAME" --no-pager || true
    sudo journalctl -u "$SERVICE_NAME" --no-hostname --no-pager -n 200 || true
    exit 1
}

echo "✅ Service '$SERVICE_NAME' berhasil dibuat dan dijalankan!"
echo "📄 Lihat status: sudo systemctl status $SERVICE_NAME"
echo "🖨️ Lihat log realtime: sudo journalctl -u $SERVICE_NAME -f"
