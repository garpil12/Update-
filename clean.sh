#!/bin/bash

get_emoji_for_file() {
    local file=$1
    case "$file" in
        *.jpg|*.png|*.raw) echo "🖼️" ;;
        *.mp3|*.mp4) echo "🎵" ;;
        *.zip) echo "📦" ;;
        *session*) echo "🔑" ;;
        *log*) echo "📜" ;;
        *tmp*|*unknown*|*errors*) echo "🗑️" ;;
        font-module) echo "🔤" ;;
        *pycache*|main/*pycache*) echo "🐍" ;;
        .process.pid) echo "ℹ️" ;;
        downloads/*|output/*) echo "📥" ;;
        *session*|main/*session*) echo "⚙️" ;;
        *) echo "📄" ;;
    esac
}

if [ -f /etc/os-release ]; then
    source /etc/os-release
    OS_NAME=$NAME
    OS_VERSION=$VERSION_ID
else
    OS_NAME="Unknown"
    OS_VERSION="Unknown"
fi

echo "[INFO] 🖥️ Sistem Operasi: $OS_NAME $OS_VERSION"

if [[ "$OS_NAME" == "Debian GNU/Linux" ]] || [[ "$OS_NAME" == "Ubuntu" ]]; then
    echo "[INFO] 🔍 Mengeksekusi pembersihan  ..."

    before_cleanup=$(mktemp)
    find . -type f | sort > "$before_cleanup"

    rm -rf *.pid font-module *.jpg *.png *.raw *.log *pycache* *tmp* downloads/* *mp3 *mp4 *unknown* *errors* output/* tmp/* *.zip main/*pycache* .process.pid main/*session* *session*

    after_cleanup=$(mktemp)
    find . -type f | sort > "$after_cleanup"

    deleted_files=$(comm -23 "$before_cleanup" "$after_cleanup")

    if [ -z "$deleted_files" ]; then
        echo "[INFO] ✅ Tidak ada file yang dihapus."
    else
        deleted_count=$(echo "$deleted_files" | wc -l)
        echo "[INFO] 🗑️ Terdapat $deleted_count File yang telah dibersihkan:"
        echo "--------------------------------------"

        while read -r file; do
            emoji=$(get_emoji_for_file "$file")
            echo "$emoji $file"
        done <<< "$deleted_files"
    fi

    rm -f "$before_cleanup" "$after_cleanup"

    echo "[INFO] ✅ Pembersihan selesai."
else
    echo "[ERROR] ❌ OS tidak dikenali atau tidak didukung!"
    exit 1
fi
