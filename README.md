<div align="center">
  <img src="assets/ara-63-logo.png" alt="ARA 63" width="210" />
  <h1>ARA 63 · Lead Intelligence</h1>
  <p><strong>Encontre sinais de compra. Qualifique com contexto. Mantenha o controle humano.</strong></p>
  <p>
    <img src="https://img.shields.io/badge/status-prot%C3%B3tipo%20funcional-e7483e?style=flat-square" alt="Status" />
    <img src="https://img.shields.io/badge/API-FastAPI-05998b?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
    <img src="https://img.shields.io/badge/UI-React%20%2B%20Vite-667eea?style=flat-square&logo=react&logoColor=white" alt="React" />
    <img src="https://img.shields.io/badge/guardrails-consentimento%20%2B%20revis%C3%A3o-55a879?style=flat-square" alt="Guardrails" />
  </p>
</div>

## Visão geral

ARA 63 é a base de um sistema omnichannel para triagem de oportunidades comerciais. O protótipo reúne sinais relevantes, calcula um score explicável e deixa a aprovação nas mãos de uma pessoa. Foi pensado para operar com fontes públicas acessadas conforme as regras e APIs oficiais de cada serviço.

![Prévia do painel ARA 63](assets/dashboard-preview.svg)

<p align="center"><img src="assets/ara63-pulse.gif" alt="Animação da identidade ARA 63" width="210" /></p>

## O que já funciona

- Painel responsivo de oportunidades, fontes, score, estados de revisão e resumo de inteligência.
- Cadastro de oportunidade com pesos visíveis: aderência (40%), intenção (40%) e recência (20%).
- API FastAPI com persistência SQLite, validação de entrada e dados iniciais demonstrativos.
- Bloqueio de aprovação de contato até que o consentimento verificável esteja registrado.
- Conectividade demonstrativa com leitura da API e aviso quando o painel está em modo de demonstração.
- Docker Compose para iniciar painel e API em conjunto.

## Arquitetura

```mermaid
flowchart LR
  A[Fontes autorizadas] --> B[Adaptadores por canal]
  B --> C[Normalização e deduplicação]
  C --> D[Scoring explicável]
  D --> E[Revisão humana]
  E --> F[Consentimento verificado]
  F --> G[Fila com limites e auditoria]
```

Cada rede deve ter um adaptador isolado. A camada central normaliza sinais e preserva a URL e o contexto de origem. Os conectores de publicação ficam desativados neste protótipo; o endpoint de aprovação apenas demonstra validação e não envia mensagens.

## Scoring inicial

| Sinal | Peso | Interpretação |
| --- | ---: | --- |
| Aderência ao público | 40% | Compatibilidade com o perfil de cliente definido |
| Intenção | 40% | Evidência textual de necessidade ou busca ativa |
| Recência | 20% | Quão recente é o sinal público |

O score atual é determinístico e auditável. Os valores são entradas explícitas, não uma conclusão automática de compra. Uma futura camada de IA deve explicar seus sinais, permitir correção e evitar inferir atributos sensíveis.

## Canais e limites de integração

| Canal | Caminho de integração planejado | Condição |
| --- | --- | --- |
| X | API oficial e acesso contratado | Consultar permissões, limites e termos atuais |
| Reddit | API oficial/OAuth | Respeitar políticas de coleta e uso dos dados |
| LinkedIn | APIs aprovadas | Produto e permissões dependem de aprovação da plataforma |
| WhatsApp | WhatsApp Business Platform/Cloud API | Opt-in, modelos aprovados e janela de atendimento aplicável |
| DMs e grupos | Adaptadores autorizados pelo serviço | Sem raspagem de áreas privadas ou automação de contas pessoais |

Não há rotação de contas, evasão de rate limits, disparo frio nem atrasos projetados para ocultar automação. A fila de produção deve aplicar limites publicados pelo provedor, deduplicação, janela de envio, opt-out imediato e trilha de auditoria. Intervalos de envio servem para respeitar capacidade e preferência, não para evitar detecção.

## Executar localmente

**Requisitos:** Docker com Compose.

```bash
docker compose up --build
```

Abra `http://localhost:5173` para o painel e `http://localhost:8000/docs` para a documentação interativa da API. Sem a API, o dashboard abre com dados de demonstração. O banco de dados fica em um volume Docker local.

## Endpoints disponíveis

| Método | Rota | Uso |
| --- | --- | --- |
| `GET` | `/api/health` | Estado da API |
| `GET` | `/api/leads` | Listar oportunidades |
| `POST` | `/api/leads` | Registrar oportunidade e score |
| `PATCH` | `/api/leads/{id}/consent` | Atualizar estado de consentimento verificável |
| `POST` | `/api/leads/{id}/approve` | Validar consentimento antes da aprovação |

## Estrutura do projeto

```text
backend/        API FastAPI, scoring e persistência SQLite
frontend/       Dashboard React + Vite
assets/         Logo, prévia estática e animação para documentação
docker-compose.yml
```

## Próximas etapas

1. Criar contratos e adaptadores de leitura separados por provedor.
2. Persistir a proveniência, permissões da fonte e evidência do opt-in.
3. Integrar autenticação, papéis de usuário e trilha de auditoria.
4. Conectar fila assíncrona com limites do provedor, tentativas controladas e cancelamento.
5. Adicionar testes de integração e validação de políticas antes de habilitar conectores reais.

## Privacidade e segurança

Use apenas dados necessários e obtidos de forma autorizada. Forneça retenção configurável, remoção de dados e opt-out. Credenciais de plataformas devem ficar no servidor, em armazenamento de segredos; nunca no frontend ou no repositório. O protótipo não é uma ferramenta pronta para campanhas de envio.

---

<div align="center"><sub>ARA 63 · Prospecção responsável, com transparência e revisão humana.</sub></div>
