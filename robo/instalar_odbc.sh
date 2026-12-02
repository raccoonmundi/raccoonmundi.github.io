#!/usr/bin/env bash
# Instala o Microsoft ODBC Driver 18 for SQL Server no runner Ubuntu, se ainda não estiver lá (mudança 69).
# Vem do repositório apt assinado da Microsoft. Usado pelo job "banco" e pelo "Teste do banco".
set -euo pipefail
if odbcinst -q -d -n "ODBC Driver 18 for SQL Server" >/dev/null 2>&1; then
  echo "ODBC Driver 18 já instalado."
  exit 0
fi
if ! grep -rqs "packages.microsoft.com" /etc/apt/sources.list.d/; then
  . /etc/os-release
  curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | sudo gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg
  curl -fsSL "https://packages.microsoft.com/config/ubuntu/${VERSION_ID}/prod.list" | sudo tee /etc/apt/sources.list.d/mssql-release.list >/dev/null
fi
sudo apt-get update -qq
sudo ACCEPT_EULA=Y apt-get install -y -qq msodbcsql18 unixodbc >/dev/null
odbcinst -q -d -n "ODBC Driver 18 for SQL Server"
