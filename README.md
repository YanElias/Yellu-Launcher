# Yellu Launcher
Projeto: Yellu Launcher — launcher customizado para Minecraft Java.

Sumário
-------
Yellu Launcher é um launcher simples composto por um frontend estático (HTML/JS/CSS) e um backend Python que serve os arquivos e expõe uma API para gerenciar perfis, skins, instalações e lançamento do jogo.

Quickstart
----------
Pré-requisitos mínimos:
- Python 3.8+
- Java Runtime (apenas necessário para executar o jogo localmente)

Rodar localmente:

```bash
python backend/main.py
# abra http://127.0.0.1:8765 no navegador
```

APIs principais
---------------
- `GET /api/state` — estado do launcher (instâncias, seleção, status).
- `GET /api/profile` — retorna `data/profile.json` mesclado com defaults.
- `POST /api/profile` — salva/atualiza o perfil (envie o JSON do perfil).
- `POST /api/upload-skin` — upload de skin PNG; payload JSON `{ "filename": "skin.png", "data": "data:image/png;base64,..." }`.
- `GET /api/versions` — busca versões no manifest Mojang (lista limitada).
- `POST /api/install` — inicia instalação em background: `{ "versionId": "1.20.1", "instanceName": "MeuNome" }`.
- `GET /api/install-status` — polling do progresso da instalação.
- `POST /api/create-instance` — cria instância personalizada sem baixar arquivos: `{ "name":"Minha Instância","version":"1.20.1","loader":"Vanilla","memory":2048 }`.
- `POST /api/launch` — inicia o launcher; o backend executa `backend/launcher.py --validate` antes de abrir o processo real.

Validação e segurança
---------------------
- O lançamento usa um modo `--validate` em `backend/launcher.py` para checar rapidamente se `version.json` e `java` estão disponíveis — a API chama esse modo antes de executar o launcher real.
- Evite manter chaves sensíveis no repositório. A configuração do Mineskin atualmente tem uma chave no código de desenvolvimento — substitua por variável de ambiente ou remova essa integração.

Easter-egg
----------
Existe um easter-egg: `Shift+Click` na logo abre um link (rickroll). Está intencionalmente simples e pode ser removido editando `index.html`.

Variáveis de ambiente úteis
--------------------------
- `YELLU_GAME_DIR` — pasta das instalações do jogo (default `./games`).
- `YELLU_JAVA_BIN` — caminho para `java` a ser usado.
- `YELLU_HOST` / `YELLU_PORT` — host/porta do backend (padrões: `127.0.0.1:8765`).
- `MINESKIN_API_KEY` — (opcional) mover a chave de Mineskin para variável de ambiente é recomendado.

Empacotamento com Tauri (guia detalhado)
--------------------------------------

Resumo
------
Tauri empacota uma aplicação nativa que pode incluir recursos. Fluxo recomendado para este projeto:

- Empacotar o backend Python como um executável único (PyInstaller).
- Colocar o executável em `src-tauri/target/` e referenciá-lo em `src-tauri/tauri.conf.json` em `bundle.resources`.
- Gerar os arquivos estáticos do frontend em `dist/` e apontar `build.distDir`/`devPath` conforme necessário.

Passo a passo (local)
---------------------

1) Preparar frontend

```bash
npm ci
npm run build:frontend
```

2) Gerar executável do backend (script incluído)

```bash
chmod +x ./build-backend.sh
./build-backend.sh
# saída esperada: src-tauri/target/yellu-backend (Linux) ou yellu-backend.exe (Windows)
```

3) Verificar variáveis de ambiente úteis antes de empacotar

- `MINESKIN_API_KEY` (opcional)
- `YELLU_GAME_DIR` (pasta com `version.json`, jars, etc.)
- `YELLU_JAVA_BIN` (se necessário)

4) Rodar em modo dev (abre janela Tauri apontando para o backend)

```bash
# executar backend (opção A: Python direto)
python backend/main.py

# ou (opção B: executável gerado)
./src-tauri/target/yellu-backend

# em outro terminal
npx tauri dev
```

5) Criar o build final

```bash
npm run build:frontend
npx tauri build
```

Observações para cross-platform
-------------------------------
- PyInstaller gera executáveis nativos; para Windows/macOS é recomendado gerar cada artefato na sua plataforma ou usar runners CI que façam builds por plataforma.
- O script `build-backend.sh` cria um virtualenv local e instala PyInstaller se necessário, e move o binário para `src-tauri/target/`.

Integração com CI
-----------------
Há um workflow de exemplo em `.github/workflows/tauri-build.yml` que instala PyInstaller, gera o executável e tenta rodar `npx tauri build` em Ubuntu. Ajuste a imagem/versão do Python conforme necessário para compatibilidade.

Erros comuns e solução
----------------------
- Porta em uso: se ao iniciar o backend houver "porta já em uso", mate processos antigos com:

```bash
pkill -f 'python backend/main.py' || true
# ou veja com: lsof -i :8765
```

- PyInstaller ausente: o `build-backend.sh` tenta criar um venv e instalar automaticamente; em CI prefira instalar `pyinstaller` diretamente.

- `version.json` faltando: defina `YELLU_GAME_DIR` para apontar para o diretório contendo `version.json` ou execute `backend/downloader.py` para instalar uma versão.

Se quiser, posso commitar estas docs e abrir um PR com o CI já configurado.

Próximos passos que posso ajudar a executar
-----------------------------------------
- Gerar um `tauri.conf.json` de exemplo e scripts de build (incluir PyInstaller step).
- Gerar `package.json` e ajustes para pipeline de build.
- Remover hardcoded `MINESKIN_API_KEY` e ler via variável de ambiente.

--
Atualizado: README com instruções e guia de empacotamento.
