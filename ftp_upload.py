#!/usr/bin/env python3
"""
FTP Upload Script for camifine website
FFFTPと同様にローカルファイルをFTPサーバーへアップロードします。
"""

import ftplib
import os
import sys
from pathlib import Path


# ==========================================
# FTP接続設定（環境変数または直接入力）
# ==========================================
FTP_HOST = os.environ.get("FTP_HOST", "ftp.example.com")
FTP_USER = os.environ.get("FTP_USER", "your_username")
FTP_PASS = os.environ.get("FTP_PASS", "your_password")
FTP_PORT = int(os.environ.get("FTP_PORT", "21"))

# アップロード元ローカルディレクトリ
LOCAL_DIR = os.environ.get("LOCAL_DIR", "./public")

# アップロード先サーバーのディレクトリ（例: /public_html）
REMOTE_DIR = os.environ.get("REMOTE_DIR", "/public_html")

# アップロード対象の拡張子（空リストの場合はすべてアップロード）
TARGET_EXTENSIONS = [
    ".html", ".htm", ".css", ".js",
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico",
    ".woff", ".woff2", ".ttf", ".eot",
    ".pdf", ".txt", ".xml", ".json",
]


def get_remote_path(local_file: Path, local_base: Path, remote_base: str) -> str:
    """ローカルパスからリモートパスを計算する"""
    relative = local_file.relative_to(local_base)
    remote = remote_base.rstrip("/") + "/" + str(relative).replace("\\", "/")
    return remote


def ensure_remote_dir(ftp: ftplib.FTP, remote_dir: str) -> None:
    """リモートディレクトリが存在しない場合は作成する"""
    parts = remote_dir.replace("\\", "/").split("/")
    current = ""
    for part in parts:
        if not part:
            current = "/"
            continue
        current = current.rstrip("/") + "/" + part
        try:
            ftp.cwd(current)
        except ftplib.error_perm:
            try:
                ftp.mkd(current)
                print(f"  [作成] ディレクトリ: {current}")
            except ftplib.error_perm as e:
                print(f"  [警告] ディレクトリ作成失敗: {current} - {e}")


def upload_file(ftp: ftplib.FTP, local_file: Path, remote_path: str) -> bool:
    """ファイルを1つアップロードする"""
    remote_dir = "/".join(remote_path.split("/")[:-1])
    ensure_remote_dir(ftp, remote_dir)

    try:
        with open(local_file, "rb") as f:
            ftp.storbinary(f"STOR {remote_path}", f)
        print(f"  [OK] {local_file.name} -> {remote_path}")
        return True
    except Exception as e:
        print(f"  [エラー] {local_file.name}: {e}")
        return False


def collect_files(local_dir: Path) -> list[Path]:
    """アップロード対象ファイルを収集する"""
    files = []
    for f in local_dir.rglob("*"):
        if not f.is_file():
            continue
        if TARGET_EXTENSIONS and f.suffix.lower() not in TARGET_EXTENSIONS:
            continue
        files.append(f)
    return sorted(files)


def main() -> None:
    local_base = Path(LOCAL_DIR).resolve()

    if not local_base.exists():
        print(f"エラー: ローカルディレクトリが存在しません: {local_base}")
        sys.exit(1)

    files = collect_files(local_base)
    if not files:
        print("アップロード対象のファイルが見つかりませんでした。")
        sys.exit(0)

    print(f"FTPサーバー: {FTP_HOST}:{FTP_PORT}")
    print(f"ローカル:    {local_base}")
    print(f"リモート:    {REMOTE_DIR}")
    print(f"対象ファイル数: {len(files)}\n")

    success = 0
    failure = 0

    try:
        with ftplib.FTP() as ftp:
            ftp.connect(FTP_HOST, FTP_PORT, timeout=30)
            ftp.login(FTP_USER, FTP_PASS)
            ftp.set_pasv(True)  # パッシブモード（FFFTPのデフォルト）
            print(f"接続成功: {ftp.getwelcome()}\n")

            for local_file in files:
                remote_path = get_remote_path(local_file, local_base, REMOTE_DIR)
                if upload_file(ftp, local_file, remote_path):
                    success += 1
                else:
                    failure += 1

    except ftplib.all_errors as e:
        print(f"\nFTP接続エラー: {e}")
        sys.exit(1)

    print(f"\n完了: 成功 {success} / 失敗 {failure} / 合計 {len(files)}")
    if failure > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
