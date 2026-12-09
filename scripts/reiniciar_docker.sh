#!/usr/bin/env bash
# Reinicia Docker Desktop limpiando los sockets "fantasma" que le impiden arrancar
# (error: "The file cannot be accessed by the system" en AppData\Local\Docker\run).
WIN_USER_DIR="/mnt/c/Users/Josue Torres/AppData/Local"
cd /mnt/c || exit 1
taskkill.exe /F /IM "Docker Desktop.exe" >/dev/null 2>&1
taskkill.exe /F /IM com.docker.backend.exe >/dev/null 2>&1
sleep 4
rm -f "$WIN_USER_DIR"/Docker/run/* "$WIN_USER_DIR"/docker-secrets-engine/*.sock* 2>/dev/null
powershell.exe -NoProfile -Command "Start-Process -FilePath '$(wslpath -w "$WIN_USER_DIR")\Programs\DockerDesktop\Docker Desktop.exe'" >/dev/null 2>&1 &
echo "Esperando a Docker..."
for i in $(seq 1 40); do
  timeout 8 docker.exe info >/dev/null 2>&1 && { echo "Docker listo"; exit 0; }
  sleep 5
done
echo "Docker no arrancó: revisar AppData\\Local\\Docker\\log\\host\\com.docker.backend.exe.log"; exit 1
