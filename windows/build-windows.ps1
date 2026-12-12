# Constrói o instalador Windows da Freya.
# Requer: Python 3.11+, Rust, Node.js e WebView2.
$ErrorActionPreference = "Stop"

Write-Host "1/4 Instalando dependências do Core..."
python -m pip install -r ..\requirements.txt pyinstaller

Write-Host "2/4 Empacotando o Freya Core..."
python -m PyInstaller --onefile --name freya-core-x86_64-pc-windows-msvc `
  --add-data "..\core\freya\static;freya\static" `
  --paths ..\core ..\core\run.py
New-Item -ItemType Directory -Force src-tauri\binaries | Out-Null
Copy-Item dist\freya-core-x86_64-pc-windows-msvc.exe src-tauri\binaries\

Write-Host "3/4 Instalando dependências do aplicativo..."
npm install

Write-Host "4/4 Gerando instalador NSIS..."
npm run build

Write-Host "Pronto. Instalador em src-tauri\target\release\bundle\nsis\"
