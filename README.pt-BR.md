<div align="center">

<img src="icon.png" alt="Komeco Connect LAN" width="128" />

# Komeco Connect LAN (`komeco-connect-lan`)

**Add-on e Integração para Home Assistant 100% em modo LAN (rede local) para dispositivos Wi-Fi Komeco — sem nuvem e sem depender de internet.**

[🇺🇸 English](README.md) | 🇧🇷 **Português (Brasil)**

[![Release](https://img.shields.io/github/v/release/rubensflinco/komeco-connect-lan?style=flat-square&color=orange)](https://github.com/rubensflinco/komeco-connect-lan/releases)
[![Licença: MIT](https://img.shields.io/badge/license-MIT-green?style=flat-square)](LICENSE)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.8%2B-41BDF5?style=flat-square&logo=home-assistant)](https://www.home-assistant.io/)
[![IoT Class: Local Polling](https://img.shields.io/badge/IoT%20class-local__polling-2ea44f?style=flat-square)](custom_components/komeco_connect/manifest.json)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange?style=flat-square)](https://hacs.xyz/)
[![Validate](https://github.com/rubensflinco/komeco-connect-lan/actions/workflows/validate.yml/badge.svg)](https://github.com/rubensflinco/komeco-connect-lan/actions/workflows/validate.yml)

<br />

[![Abrir sua instância do Home Assistant e adicionar o repositório de Add-ons.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Frubensflinco%2Fkomeco-connect-lan)
[![Abrir sua instância do Home Assistant e configurar a integração.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=komeco_connect)

</div>

**Palavras-chave / busca:** Home Assistant · Komeco · Aquecedor a gás · Modo LAN · Rede Local · Add-on · HACS · Engenharia Reversa · Open Source

---

## Sobre o Projeto

O **Komeco Connect LAN** (`komeco-connect-lan`) é um projeto open source (Add-on + Integração Local para Home Assistant) criado para controlar e monitorar dispositivos Wi-Fi da Komeco **100% na rede local (LAN)** — **sem depender da nuvem do fabricante ou de acesso à internet**.

- **Foco Atual:** **Aquecedor a Gás Komeco** (`device_type = 4`), com controle de liga/desliga, temperatura alvo (`35°C+`), presets de temperatura, modo zero água fria (conforme modelo) e telemetria/diagnóstico.
- **Arquitetura Aberta para a Comunidade:** Estruturado com um registro modular de dispositivos (`custom_components/komeco_connect/const.py` e `komeco_connect_lan/app/main.py`) para que qualquer pessoa da comunidade possa mapear e adicionar novos equipamentos Komeco em modo LAN (bombas de calor, aquecedores solares, pressurizadores, ar-condicionado, piscina, etc.).
- **Contexto Contínuo para IA e Devs (`.agents/`):** O repositório inclui regras (`rules`), habilidades (`skills`) de engenharia reversa LAN e uma base de aprendizados em `.agents/learnings/` para registrar toda descoberta de pacotes, portas e protocolos.
- **Código Cloud Legado Arquivado:** Todo código antigo dependente de AWS Cognito / API Gateway / AWS IoT foi **desativado** e movido para [`docs/legacy_cloud_reference/`](docs/legacy_cloud_reference/README.md) apenas como referência histórica de consulta.

---

## Estrutura do Repositório

| Caminho | Função |
| --- | --- |
| [`komeco_connect_lan/`](komeco_connect_lan/DOCS.md) | Add-on do Home Assistant (`config.yaml`, `Dockerfile`, `run.sh`, `app/main.py`) |
| [`repository.yaml`](repository.yaml) | Metadados do repositório de Add-ons do Home Assistant |
| [`custom_components/komeco_connect/`](custom_components/komeco_connect/manifest.json) | Integração local do Home Assistant (`iot_class: local_polling`) |
| [`tools/lan_mapper.py`](tools/lan_mapper.py) | Script sem dependências externas para descoberta na LAN (Hi-Flying UDP `48899`, Tuya UDP `6666`/`6667`, scan TCP) |
| [`.agents/`](.agents/learnings/README.md) | Regras, skills (`lan-reverse-engineering`, `ha-addon-development`) e aprendizados `.md` |
| [`docs/legacy_cloud_reference/`](docs/legacy_cloud_reference/README.md) | Código cloud antigo desativado (apenas referência histórica) |
| [`tests/`](tests/) | Testes unitários do cliente LAN, presets de temperatura e agregação de consumo |

---

## Instalação

### Opção 1: Add-on do Home Assistant (Recomendado)

1. Clique no botão **Adicionar Repositório de Add-ons** acima, ou no Home Assistant acesse **Configurações → Add-ons → Loja de Add-ons → ⋮ → Repositórios** e adicione:
   ```text
   https://github.com/rubensflinco/komeco-connect-lan
   ```
2. Instale o **Komeco Connect LAN**, configure `lan_host` / `lan_port` (ou deixe `lan_host` vazio com `discovery_on_start: true`) e inicie o add-on.

### Opção 2: Integração Customizada via HACS

1. No **HACS → Integrações → ⋮ → Repositórios personalizados**.
2. Adicione `https://github.com/rubensflinco/komeco-connect-lan` com a categoria **Integration**.
3. Instale **Komeco Connect LAN** e reinicie o Home Assistant.
4. Vá em **Configurações → Dispositivos e Serviços → Adicionar Integração → Komeco Connect LAN** e informe o IP e a porta local do dispositivo.

---

## Descoberta e Engenharia Reversa na LAN

Para mapear um dispositivo Komeco na sua própria rede local, execute na raiz do projeto:

```bash
python tools/lan_mapper.py --subnet auto
```

O script verifica automaticamente:
- **Hi-Flying UDP `48899`** (broadcast `HF-A11ASSISTHREAD`, usado por módulos `HF-LPT130B`)
- **Tuya UDP `6666` / `6667`** (escuta passiva de beacons locais)
- **Portas TCP comuns de IoT** (`80`, `443`, `1883`, `6668`, `8000`, `8080`, `8883`, `8899`, `10001`)

Para captura de pacotes (`tcpdump` / Wireshark), inspeção de APK (`jadx`) e reprodução local de protocolo, siga a skill [`.agents/skills/lan-reverse-engineering/SKILL.md`](.agents/skills/lan-reverse-engineering/SKILL.md).

> [!IMPORTANT]
> Realize capturas de rede, testes de protocolo e engenharia reversa apenas em dispositivos que você possui e redes locais em que tem autorização.

---

## Como Contribuir

A participação da comunidade é essencial para evoluir o **Komeco Connect LAN**! Seja ajudando a mapear o protocolo local do aquecedor a gás ou adicionando novos aparelhos da Komeco, siga este passo a passo:

### 1. Faça um Fork e Prepare o Ambiente

```bash
git clone https://github.com/rubensflinco/komeco-connect-lan.git
cd komeco-connect-lan
python -m unittest discover -s tests -v
```

### 2. Mapeie seu Dispositivo Komeco na Rede Local

1. Execute `python tools/lan_mapper.py --subnet auto` em uma máquina na mesma rede Wi-Fi do aparelho.
2. Siga o fluxo documentado em [`.agents/skills/lan-reverse-engineering/SKILL.md`](.agents/skills/lan-reverse-engineering/SKILL.md).
3. **Salve todos os novos aprendizados** (OUI do MAC sanitizado, portas abertas, payloads UDP/TCP, resumo de PCAP, módulo Wi-Fi) em [`.agents/learnings/`](.agents/learnings/README.md) — por exemplo em [`komeco-gas-heater-lan.md`](.agents/learnings/komeco-gas-heater-lan.md) ou em um novo arquivo `<nome-do-dispositivo>.md`.

### 3. Adicione um Novo Tipo de Dispositivo Komeco

1. Registre o novo dispositivo em [`custom_components/komeco_connect/const.py`](custom_components/komeco_connect/const.py) (`SUPPORTED_DEVICE_TYPES`) e em [`komeco_connect_lan/app/main.py`](komeco_connect_lan/app/main.py) (`DEVICE_REGISTRY`).
2. Mantenha o funcionamento **100% LAN** — nunca adicione chamadas para nuvem ou internet (veja [`.agents/rules/00-lan-only-architecture.md`](.agents/rules/00-lan-only-architecture.md)).
3. Crie testes unitários em `tests/` usando mocks locais e valide tudo com:
   ```bash
   python -m unittest discover -s tests -v
   ```
4. Abra um Pull Request para a branch `main` descrevendo o modelo testado, os resultados dos testes e as atualizações em `.agents/learnings/`.

---

## Aviso Legal e Licença

- Projeto open source **não oficial**, mantido pela comunidade e **sem vínculo com a Komeco**.
- Licenciado sob a [Licença MIT](LICENSE). Consulte o [CHANGELOG.md](CHANGELOG.md) para ver o histórico de versões.
