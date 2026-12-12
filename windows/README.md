# Freya para Windows

Aplicativo desktop (Tauri) que:

- instala e gerencia o Freya Core local;
- fica na bandeja do sistema;
- pode iniciar com o Windows;
- abre a mesma interface web do navegador;
- gera instalador NSIS para o usuário atual, sem exigir administrador.

## Construir o instalador

No Windows, com Python 3.11+, Rust e Node.js instalados:

```powershell
cd windows
.\build-windows.ps1
```

O instalador sai em `src-tauri\target\release\bundle\nsis\`.

## Sem compilar

Quem não quiser compilar pode rodar direto pelo Python:

```powershell
pip install -r requirements.txt
python core\run.py
```

E abrir `http://127.0.0.1:8765` no navegador.
