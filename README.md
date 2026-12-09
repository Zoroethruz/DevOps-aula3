# Hotel Booking API

Sistema de reserva de quartos de hotel — projeto da disciplina de Integração DevOps.

Projeto feito por: Guilherme Ribeiro, João Guilherme Rangel, Maria Eduarda Diniz, Rafaela Abranches☺️

Documentação do Projeto: 

API REST em **FastAPI** com front-end estático, banco SQLite (local) ou PostgreSQL (Docker), pipeline de CI/CD com verificações de segurança (DevSecOps) e stack de observabilidade (Prometheus, Loki, Alloy e Grafana).

## Sumário

- [Funcionalidades](#funcionalidades)
- [Tecnologias](#tecnologias)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Como rodar localmente](#como-rodar-localmente)
- [Variáveis de ambiente](#variáveis-de-ambiente)
- [Como rodar via Docker](#como-rodar-via-docker)
- [Endpoints da API](#endpoints-da-api)
- [Testes](#testes)
- [CI/CD e DevSecOps](#cicd-e-devsecops)
- [Segurança](#segurança)
- [Observabilidade](#observabilidade)
- [Contribuição](#contribuição)

## Funcionalidades

- Cadastro, listagem, edição e remoção de quartos
- Busca de quartos com filtros combináveis: texto (número ou tipo), tipo, faixa de preço e capacidade mínima
- Remoção inteligente: um quarto com reservas associadas é **desativado** (soft delete), preservando o histórico
- Criação de reservas com validação de datas (`check_out` deve ser posterior a `check_in`) e checagem de conflito de disponibilidade
- Edição de reservas (com nova checagem de disponibilidade) e cancelamento
- Verificação de disponibilidade de um quarto em um período
- Front-end web simples para operar tudo isso pelo navegador
- Endpoint de saúde (`/health`), métricas Prometheus (`/metrics`) e logs JSON estruturados

### Regras de negócio

- Um quarto fica indisponível se existir uma reserva **confirmada** com datas sobrepostas. Reservas canceladas não bloqueiam o período.
- A troca no mesmo dia é permitida: o `check_out` de uma reserva pode coincidir com o `check_in` de outra.
- Não é possível editar uma reserva cancelada.
- Não é possível reservar um quarto inexistente ou inativo.
- O número do quarto é único.

## Tecnologias

| Camada | Tecnologia |
|---|---|
| API | Python 3.12, FastAPI, Starlette, Uvicorn |
| Dados | SQLAlchemy 2, Pydantic 2 (validação de e-mail incluída) |
| Banco | SQLite (padrão local) / PostgreSQL 16 (Docker) |
| Testes | pytest, httpx |
| Segurança | Bandit, pip-audit, Trivy |
| Containers | Docker, Docker Compose |
| CI/CD | GitHub Actions |
| Observabilidade | prometheus-client, Prometheus, Loki, Grafana Alloy, Grafana |

## Estrutura do projeto

```
.
├── app/
│   ├── main.py             # rotas FastAPI
│   ├── crud.py             # regras de acesso a dados e disponibilidade
│   ├── models.py           # modelos SQLAlchemy (Room, Reservation)
│   ├── schemas.py          # schemas Pydantic
│   ├── database.py         # engine e sessão (lê DATABASE_URL)
│   └── observability.py    # métricas, logs JSON e endpoints /chaos/*
├── static/index.html       # front-end
├── tests/                  # testes automatizados (pytest)
├── scripts/generate_traffic.py   # gerador de tráfego para a demo
├── observability/          # configs de Prometheus, Alloy e Grafana (dashboard)
├── .github/workflows/      # ci.yml e devsecops.yml
├── Dockerfile
├── docker-compose.yml                 # app + PostgreSQL
├── docker-compose.observability.yml   # override com a stack de observabilidade
├── requirements.txt / requirements-dev.txt
├── .trivyignore
└── CONTRIBUTING.md
```

## Como rodar localmente

Sem Docker, a aplicação usa SQLite (`hotel.db`) automaticamente.

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt

uvicorn app.main:app --reload
```

Acesse:

- Front-end: http://localhost:8000
- Documentação interativa (Swagger): http://localhost:8000/docs
- Métricas Prometheus: http://localhost:8000/metrics

## Variáveis de ambiente

| Variável | Usada por | Descrição | Padrão |
|---|---|---|---|
| `DATABASE_URL` | app | URL de conexão do banco | `sqlite:///./hotel.db` |
| `POSTGRES_USER` | compose | Usuário do PostgreSQL | **obrigatória** |
| `POSTGRES_PASSWORD` | compose | Senha do PostgreSQL | **obrigatória** |
| `POSTGRES_DB` | compose | Nome do banco | **obrigatória** |
| `APP_PORT` | compose | Porta publicada da API | `8000` |
| `APP_IMAGE` | compose | Tag da imagem da API (no CD, aponta para o registry) | `hotel-booking-api:local` |
| `LOG_LEVEL` | app | Nível de log | `INFO` |
| `ENABLE_CHAOS` | app | Habilita `/chaos/*` (só para demonstração) | `false` |
| `GRAFANA_ADMIN_PASSWORD` | compose (observabilidade) | Senha do admin do Grafana | **obrigatória** |

Crie um arquivo `.env` na raiz (ele é ignorado pelo Git, **nunca o commite**):

```env
POSTGRES_USER=hotel
POSTGRES_PASSWORD=troque-esta-senha
POSTGRES_DB=hotel
GRAFANA_ADMIN_PASSWORD=troque-esta-senha
```

## Como rodar via Docker

Sobe a API integrada ao PostgreSQL (com volume persistente e healthchecks; a API só inicia quando o banco está pronto):

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f app
docker compose down        # para tudo (mantém os dados)
docker compose down -v     # para tudo e APAGA o volume do banco
```

A API fica em http://localhost:8000 (ou na porta definida em `APP_PORT`).

## Endpoints da API

A documentação completa e interativa está em `/docs`.

| Método | Rota | Descrição |
|---|---|---|
| GET | `/health` | Verificação de saúde |
| POST | `/rooms` | Cria quarto (400 se o número já existir) |
| GET | `/rooms` | Lista/busca quartos. Filtros: `q`, `room_type`, `min_price`, `max_price`, `min_capacity`, `only_active` (padrão `true`) |
| GET | `/rooms/{room_id}` | Detalha um quarto |
| PUT | `/rooms/{room_id}` | Atualiza um quarto |
| DELETE | `/rooms/{room_id}` | Exclui o quarto, ou o desativa se houver reservas |
| GET | `/rooms/{room_id}/availability?check_in=AAAA-MM-DD&check_out=AAAA-MM-DD` | Verifica disponibilidade no período |
| POST | `/reservations` | Cria reserva (409 se houver conflito) |
| GET | `/reservations` | Lista reservas |
| PUT | `/reservations/{reservation_id}` | Atualiza datas e dados do hóspede |
| DELETE | `/reservations/{reservation_id}` | Cancela a reserva (status `cancelled`) |
| GET | `/metrics` | Métricas no formato Prometheus |

Códigos de erro comuns: `400` (regra violada, como número de quarto duplicado), `404` (não encontrado), `409` (quarto indisponível no período) e `422` (dados inválidos, como `check_out` anterior ao `check_in`).

Exemplo:

```bash
curl -X POST http://localhost:8000/rooms \
  -H "Content-Type: application/json" \
  -d '{"number": "101", "room_type": "standard", "price_per_night": 150.0, "capacity": 2}'

curl -X POST http://localhost:8000/reservations \
  -H "Content-Type: application/json" \
  -d '{"room_id": 1, "guest_name": "Carlos Lima", "guest_email": "carlos@example.com", "check_in": "2027-01-10", "check_out": "2027-01-15"}'
```

## Testes

Os testes usam SQLite em memória (banco isolado a cada teste) e cobrem health check, criação e listagem de quartos, criação de reserva, conflito de datas e cancelamento.

```bash
pytest tests/ -v
```

## CI/CD e DevSecOps

Dois workflows do GitHub Actions rodam a cada push e Pull Request nas branches `main` e `A3`:

**`CI` (`ci.yml`)**
1. Instala as dependências de desenvolvimento (Python 3.12, com cache do pip)
2. Executa os testes automatizados

**`DevSecOps` (`devsecops.yml`)** — job `Security gate` (também pode ser disparado manualmente)
1. Testes automatizados
2. **SAST** com Bandit (`bandit -r app -ll`)
3. **Auditoria de dependências** com `pip-audit`
4. Bloqueio de arquivos `.env` versionados
5. **Trivy (filesystem)**: vulnerabilidades, segredos e misconfigurações (severidade HIGH/CRITICAL)
6. Build da imagem Docker (`--pull --no-cache`) e teste de importação da aplicação dentro do container
7. **Trivy (imagem)**: vulnerabilidades HIGH/CRITICAL com correção disponível

O Pull Request só deve ser aprovado com os checks verdes (ver [CONTRIBUTING.md](CONTRIBUTING.md)).

## Segurança

- **Container endurecido:** imagem `python:3.12-slim` com pacotes do sistema atualizados, execução como usuário **não-root** e `pip` removido da imagem final.
- **Dependências fixadas** em versão exata no `requirements.txt`.
- **Segredos fora do código:** credenciais vêm de variáveis de ambiente / `.env` (ignorado pelo Git) e, no CI/CD, dos Secrets do GitHub. O compose falha com mensagem clara se uma variável obrigatória estiver ausente.
- **Contexto de build enxuto:** `.dockerignore` exclui `.git`, `.env`, testes, banco local e configs de observabilidade da imagem.
- **Endpoints `/chaos/*`** ficam desligados por padrão e só existem com `ENABLE_CHAOS=true`.

### Análise de riscos

Atualmente **nenhuma CVE foi aceita**: o `.trivyignore` está vazio. Se for necessário aceitar uma CVE sem correção disponível, registre o ID no `.trivyignore` com justificativa e documente-a nesta seção.

Pontos de atenção conhecidos do ambiente de demonstração:

- O Alloy roda como `root` e monta `/var/run/docker.sock` somente leitura para coletar logs dos containers. Use essa stack apenas em ambiente de desenvolvimento/demonstração.
- Prometheus (`9090`) e Grafana (`3000`) são publicados no host sem TLS. A senha do Grafana é obrigatória e o cadastro de novos usuários está desabilitado.

## Observabilidade

A stack é um **override** do compose principal: o `docker-compose.yml` continua subindo só app + banco.

```bash
docker compose -f docker-compose.yml -f docker-compose.observability.yml up --build -d
```

| Serviço | URL |
|---|---|
| API / Swagger | http://localhost:8000 · `/docs` |
| Métricas brutas | http://localhost:8000/metrics |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (usuário `admin`, senha `GRAFANA_ADMIN_PASSWORD`) |

**Como funciona**

- **Métricas:** a API expõe `/metrics`; o Prometheus coleta a cada 5 s e guarda 7 dias. Métricas próprias: `http_requests_total` (método, rota, status), `http_request_duration_seconds` (histograma) e `http_requests_in_progress`, além das métricas padrão de CPU e memória do processo. As rotas usam o template (`/rooms/{room_id}`) para não explodir a cardinalidade.
- **Logs:** cada requisição gera uma linha JSON no stdout com `ts`, `level`, `msg`, `request_id`, `method`, `path`, `route`, `status` e `duration_ms`. O header `x-request-id` é aceito na entrada ou gerado, e devolvido na resposta. O Alloy coleta os logs dos containers com o label `logging=alloy` e envia ao Loki.
- **Dashboard:** o Grafana já sobe provisionado (datasources Prometheus e Loki) com o dashboard **Hotel Booking — Golden Signals**: tráfego (req/s), taxa de erros 5xx, latência p95, status da aplicação, tráfego por rota, latência p50/p95/p99, erros 4xx/5xx, requisições por status, CPU, memória, requisições em andamento e logs da aplicação.

**Demonstração**

```bash
# habilita endpoints de erro e lentidão simulados
ENABLE_CHAOS=true docker compose -f docker-compose.yml -f docker-compose.observability.yml up --build -d

# gera tráfego (60 s por padrão)
python scripts/generate_traffic.py
python scripts/generate_traffic.py --duration 120 --rps 10 --errors --slow
```

`/chaos/error` retorna HTTP 500 e `/chaos/slow?seconds=N` atrasa a resposta (máximo de 5 s). Use apenas em demonstração.

## Contribuição

O projeto adota branching Trunk-Based com proteção da `main`, Pull Requests obrigatórios e Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`). Detalhes em [CONTRIBUTING.md](CONTRIBUTING.md).
