# Projeto Final — EmpreendAIoT | Módulo 4

**Aluno:** aluno-9696  
**Projeto:** Arquitetura Cloud, API REST, Pipeline IoT e Inteligência Artificial

## 1. Objetivo

Implementar uma solução integrada para ingestão, processamento, persistência e disponibilização de dados simulados de dispositivos IoT, aplicando conceitos de arquitetura em nuvem, APIs REST, mensageria, conteinerização, versionamento, integração contínua e inteligência artificial.

A solução contempla o tratamento de eventos duplicados e inválidos, garantindo a integridade dos registros válidos e permitindo a consulta dos indicadores consolidados por meio de uma API REST.

## 2. Arquitetura da solução

A arquitetura foi organizada em componentes com responsabilidades distintas:

- Simulador IoT: geração de eventos de temperatura e umidade.
- RabbitMQ: recebimento e distribuição assíncrona das mensagens.
- Consumidor IoT: validação, processamento e controle de duplicidade.
- SQLite: persistência dos eventos válidos e das ocorrências.
- API REST: disponibilização dos indicadores consolidados.
- Isolation Forest: detecção de anomalias em eventos IoT válidos.
- GitHub Actions: testes automatizados, validação e publicação da imagem Docker.
- GitHub Container Registry (GHCR): armazenamento das imagens versionadas.
- Render: disponibilização pública da API com uma base demonstrativa dos dados processados.

### Diagrama da arquitetura

```mermaid
flowchart TD
    A[Simulador IoT - sensor-9696] --> B[RabbitMQ - iot.eventos]
    B --> C[Consumidor IoT]
    C --> D{Evento valido?}
    D -->|Nao| E[Fila iot.eventos.invalidos]
    D -->|Sim| F{Evento duplicado?}
    F -->|Nao| G[Persistencia de eventos]
    F -->|Sim| H[Registro de duplicidade]
    E --> I[Registro de ocorrencias]
    H --> I
    G --> J[(SQLite)]
    I --> J
    J --> K[API REST local]
    K --> L[Consulta de indicadores]
    K --> R[Isolation Forest - inferencia sob demanda]
    R --> S[Classificacao e score]
    J -->|Snapshot validado| M[(SQLite demonstrativo)]
    M --> N[API REST - Render]
    N --> T[Isolation Forest - Render]
    T --> U[Consulta de anomalias]
    O[GitHub] --> P[GitHub Actions]
    P --> Q[GHCR - Imagem versionada]
    O -->|Codigo e snapshot| N
```

## 3. Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| Python 3.11 | Desenvolvimento da aplicação |
| Flask 3.1.3 | Implementação da API REST |
| RabbitMQ 4 | Mensageria assíncrona |
| Pika 1.3.2 | Integração Python com RabbitMQ |
| SQLite | Persistência relacional |
| scikit-learn 1.6.1 | Detecção de anomalias |
| NumPy 2.2.6 | Operações numéricas e dados sintéticos |
| SciPy 1.15.3 | Suporte computacional científico |
| Docker | Conteinerização |
| Docker Compose | Orquestração local |
| Pytest | Testes automatizados |
| Git e GitHub | Controle de versão |
| GitHub Actions | Integração contínua |
| GHCR | Registro de imagens Docker |
| Render | Publicação da API |

## 4. Estrutura do repositório

```text
.
├── .github/
│   └── workflows/
│       └── ci.yml
├── deploy/
│   └── iot_seed_9696.sqlite
├── .dockerignore
├── .gitignore
├── Dockerfile
├── Dockerfile.render
├── docker-compose.yml
├── app.py
├── analise_ia.py
├── consumidor_iot.py
├── persistencia.py
├── simulador_iot.py
├── requirements.txt
├── requirements-dev.txt
├── test_app.py
├── test_iot.py
├── test_analise_ia.py
└── README.md
```

## 5. Configuração e execução local

### Pré-requisitos

- Git
- Python 3.11 ou ambiente compatível
- Docker
- Docker Compose

### Clonagem do repositório

```bash
git clone https://github.com/toyamaale/empreendeaiot-cloud-modulo4-2-lab1-9696.git
cd empreendeaiot-cloud-modulo4-2-lab1-9696
```

### Configuração das credenciais

Criar um arquivo `.env` local com as variáveis:

```dotenv
RABBITMQ_USER=<usuario_local>
RABBITMQ_PASSWORD=<senha_local>
```

Substituir os valores por credenciais próprias. O arquivo `.env` não deve ser versionado.

### Construção e inicialização dos serviços

```bash
docker compose config --quiet
docker compose build api
docker compose up -d rabbitmq api consumidor
docker compose ps
```

### Execução do simulador

```bash
docker compose --profile simulacao run --rm simulador
```

O simulador publica sete mensagens: cinco eventos válidos, uma repetição de evento anteriormente publicado e um evento inválido.

### Acompanhamento do processamento

```bash
docker compose logs consumidor
```

### Consulta das filas

```bash
docker exec rabbitmq-9696 rabbitmqctl list_queues name messages_ready messages_unacknowledged consumers
```

## 6. API REST

A API foi implementada sem dependência de sessões mantidas em memória. As informações que precisam ser preservadas são armazenadas no banco de dados.

### Endpoints

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | `/health` | Verificação da disponibilidade da API |
| PUT | `/itens/{item_id}` | Inclusão ou atualização de item |
| GET | `/resumo` | Consulta dos indicadores IoT |
| GET | `/anomalias` | Classificação dos eventos válidos por IA |

### Health check

```bash
curl -v http://localhost:8080/health
```

Resposta HTTP 200:

```json
{
  "status": "ok",
  "aluno_id": "aluno-9696"
}
```

### Inclusão ou atualização de item

```bash
curl -v -X PUT http://localhost:8080/itens/item-9696 \
  -H "Content-Type: application/json" \
  -d '{"nome":"Item demonstrativo 9696"}'
```

A operação utiliza o identificador do item como chave para inclusão ou atualização, evitando a criação de registros duplicados em chamadas repetidas.

### Validação de entrada

```bash
curl -v -X PUT http://localhost:8080/itens/item-9696 \
  -H "Content-Type: application/json" \
  -d '{}'
```

Resposta HTTP 400:

```json
{
  "erro": "campo 'nome' obrigatorio"
}
```

Também são tratados corpos inválidos, estruturas JSON incompatíveis e valores vazios ou de tipo incorreto.

### Consulta dos indicadores

```bash
curl -v http://localhost:8080/resumo
```

### Consulta de anomalias

```bash
curl -v http://localhost:8080/anomalias
```

A análise classifica os eventos válidos sem alterar os dados persistidos.

## 7. Pipeline de processamento IoT

Cada evento gerado pelo simulador contém:

- `event_id`: identificador único do evento.
- `device_id`: identificador do dispositivo.
- `timestamp`: instante da medição em UTC.
- `temperatura_c`: temperatura em graus Celsius.
- `umidade_pct`: umidade relativa em percentual.

### Idempotência

O identificador `event_id` é utilizado como chave primária na tabela de eventos.

Caso uma mensagem seja recebida novamente com o mesmo identificador, o consumidor registra a ocorrência de duplicidade sem inserir um novo evento válido.

### Tratamento de eventos inválidos

O consumidor verifica os campos obrigatórios, os tipos de dados, o timestamp e os limites definidos para temperatura e umidade.

Eventos inválidos são encaminhados para a fila `iot.eventos.invalidos`, acompanhados do motivo da rejeição.

Essa fila funciona como uma Dead Letter Queue (DLQ) implementada pela aplicação.

### Confirmação das mensagens

O consumidor utiliza confirmação manual de recebimento (ACK), realizada após o processamento e a persistência das informações correspondentes.

Em caso de falha durante o processamento, a mensagem pode retornar à fila para uma nova tentativa.

A estratégia protege os registros válidos contra duplicidade, sem pressupor uma garantia de entrega exatamente uma vez.

## 8. Persistência e armazenamento

O SQLite foi adotado por sua simplicidade operacional e adequação ao volume de dados do protótipo.

O banco contém três tabelas principais:

| Tabela | Finalidade |
|---|---|
| `itens` | Registros manipulados pela API REST |
| `eventos` | Eventos IoT válidos |
| `ocorrencias` | Registros de duplicidade e invalidação |

No ambiente local, a API e o consumidor compartilham um volume Docker para acesso aos dados persistidos.

Para publicação no Render, foi gerado um snapshot consistente do banco utilizando o mecanismo de backup do SQLite.

O snapshot foi submetido à verificação de integridade, revisão dos registros e comparação de hashes antes de sua inclusão no repositório.

## 9. Conteinerização

A imagem utiliza Python 3.11 Slim como base, instalação de dependências sem cache e remoção dos arquivos temporários do gerenciador de pacotes.

A aplicação é executada pelo usuário não privilegiado `appuser`.

As dependências de produção foram separadas das dependências de desenvolvimento e testes.

### Verificação do usuário

```bash
docker exec api-9696 whoami
docker exec consumidor-9696 whoami
```

### Histórico da imagem

```bash
docker history minha-app-cloud:9696-v3
```

As imagens utilizam tags identificáveis, sem depender da tag `latest`.

## 10. Testes automatizados

Para execução dos testes fora dos containers:

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

Foram executados localmente 33 testes automatizados, todos aprovados em 3,62 segundos: 21 testes de API REST, 5 de pipeline IoT e 7 de inteligência artificial.

Os testes contemplam:

- Disponibilidade da API.
- Validação das requisições REST.
- Inclusão e atualização de registros.
- Idempotência.
- Persistência.
- Processamento de eventos válidos.
- Tratamento de duplicidade.
- Tratamento de eventos inválidos.
- Consolidação dos indicadores.
- Reprodutibilidade do modelo de IA.
- Classificação de eventos normais e anômalos.
- Análise com banco vazio ou preenchido.
- Exclusão de eventos duplicados e inválidos da análise.
- Preservação dos dados após a inferência.

## 11. Integração contínua e publicação de imagens

O workflow do GitHub Actions executa:

1. Instalação e validação das dependências.
2. Verificação de sintaxe dos arquivos Python.
3. Execução dos testes automatizados.
4. Construção da imagem Docker.
5. Validação da execução com usuário não root.
6. Verificação da disponibilidade da API no container.
7. Verificação da disponibilidade do endpoint de IA no container.
8. Inspeção do histórico da imagem.
9. Publicação no GHCR após push na branch `main`.

A imagem está configurada para publicação no seguinte endereço:

```text
ghcr.io/toyamaale/empreendeaiot-cloud-9696:9696-<commit-sha>
```

Durante a implementação, foi identificada uma falha no health check do container durante a inicialização. O workflow foi ajustado para aguardar a disponibilidade da aplicação por meio de tentativas controladas.

Evidências do GitHub Actions:

- [Execução com falha](https://github.com/toyamaale/empreendeaiot-cloud-modulo4-2-lab1-9696/actions/runs/53043913235)
- [Execução após a correção](https://github.com/toyamaale/empreendeaiot-cloud-modulo4-2-lab1-9696/actions/runs/53044518712)

### Publicação efetiva no GHCR

O Pull Request #1 foi incorporado à main em 01/01/2027. A publicação no GHCR foi concluída com sucesso após a reexecução do workflow, sem alterações no código ou nas permissões.

- Commit publicado: `5a71b2b`
- GitHub Actions: https://github.com/toyamaale/empreendeaiot-cloud-modulo4-2-lab1-9696/actions/runs/53086094775
- Pacote público: https://github.com/users/toyamaale/packages/container/package/empreendeaiot-cloud-9696

Imagem publicada: `ghcr.io/toyamaale/empreendeaiot-cloud-9696:9696-5a71b2bd62476448988275dae3e2fb4bea757378`

## 12. Publicação em nuvem

O Render foi utilizado como plataforma de publicação da API REST, seguindo o modelo de serviço PaaS.

A configuração utiliza um Dockerfile específico, denominado `Dockerfile.render`, e uma base SQLite demonstrativa contendo os resultados do processamento IoT.

A publicação disponibiliza os dados processados para consulta externa, sem exigir acesso ao ambiente local.

O pipeline de mensageria e processamento é executado no ambiente local. A API publicada utiliza um snapshot dos dados, não uma integração contínua com o RabbitMQ.

**Endpoints públicos:**

- Health check: https://empreendeaiot-lab4-9696.onrender.com/health
- Resumo do processamento IoT: https://empreendeaiot-lab4-9696.onrender.com/resumo

- Detecção de anomalias: https://empreendeaiot-lab4-9696.onrender.com/anomalias

A versão com inteligência artificial foi publicada no Render em 01/01/2027, a partir do commit `5a71b2b`. Os três endpoints foram validados publicamente com HTTP 200. O resumo corresponde ao snapshot final e a análise de IA classificou cinco eventos válidos, sendo quatro anomalias e um normal.

O Render constrói sua imagem a partir do código e do snapshot do repositório, independentemente da imagem publicada no GHCR.

## 13. Resultados obtidos

A execução final do simulador, realizada em 31/12/2026, apresentou os seguintes resultados:

| Indicador | Resultado |
|---|---:|
| Eventos recebidos | 7 |
| Eventos processados | 5 |
| Eventos duplicados | 1 |
| Eventos inválidos | 1 |
| Temperatura média | 29,18 °C |
| Temperatura mínima | 20,91 °C |
| Temperatura máxima | 40,68 °C |
| Umidade média | 60,14% |

Resposta JSON da API local:

```json
{
  "aluno_id": "aluno-9696",
  "temperatura_maxima_c": 40.68,
  "temperatura_media_c": 29.18,
  "temperatura_minima_c": 20.91,
  "total_duplicados": 1,
  "total_invalidos": 1,
  "total_processados": 5,
  "total_recebidos": 7,
  "umidade_media_pct": 60.14
}
```

Ao final do processamento, a fila principal não apresentava mensagens pendentes ou aguardando confirmação. A fila de eventos inválidos continha uma mensagem.

### 13.1. Inteligência artificial aplicada ao IoT

O Isolation Forest identifica comportamentos atípicos nas
medições de temperatura e umidade por aprendizado não supervisionado.

| Parâmetro | Valor |
|---|---|
| Algoritmo | Isolation Forest |
| Biblioteca | scikit-learn 1.6.1 |
| Treinamento | Dados sintéticos |
| Amostras | 1.000 |
| Número de árvores | 100 |
| Contaminação | 5% |
| Semente aleatória | 9696 |
| Variáveis | Temperatura e umidade |

O treinamento utiliza distribuições centradas em 25 °C e 55%
de umidade, com desvios-padrão de 3 °C e 10 pontos percentuais.

O modelo é treinado na primeira consulta com eventos válidos
e reutilizado em memória por meio de lru_cache.

### Resultados da classificação

| Temperatura | Umidade | Score | Classificação |
|---:|---:|---:|---|
| 40,68 °C | 54,4% | -0,095118 | ANOMALIA |
| 25,23 °C | 81,3% | -0,019113 | ANOMALIA |
| 22,69 °C | 30,3% | -0,017815 | ANOMALIA |
| 36,40 °C | 66,4% | -0,114523 | ANOMALIA |
| 20,91 °C | 68,3% | 0,069888 | NORMAL |

Dos cinco eventos analisados, quatro foram classificados
como anomalias e um como normal.

Scores negativos indicam anomalias segundo o limiar do modelo,
não probabilidades de falha.

A contaminação de 5% refere-se à definição do limiar com base
no treinamento, não à proporção de anomalias em novos dados.

Eventos anômalos permanecem no banco. Eventos inválidos são
rejeitados pelo consumidor e encaminhados à DLQ.

O modelo é demonstrativo e não foi validado em equipamentos reais.

### 13.2. Validação da imagem destinada ao Render

O container foi executado localmente com limite de 512 MiB
de memória e sem swap adicional.

| Indicador | Primeira consulta | Segunda consulta |
|---|---:|---:|
| Tempo total observado | 1,569 s | 0,094 s |
| Memória após consulta | 82,57 MiB | 83,06 MiB |
| Utilização da memória | 16,13% | 16,22% |
| Eventos analisados | 5 | 5 |
| Anomalias | 4 | 4 |
| Eventos normais | 1 | 1 |

A segunda consulta apresentou redução aproximada de 94%
no tempo observado, compatível com a reutilização do modelo.

O container permaneceu em execução, com OOMKilled=false
e usuário não root appuser.

Os resultados foram reproduzidos em Python 3.12.3 e 3.11.18.

Os tempos incluem a consulta HTTP e o processamento da resposta
no terminal. A memória foi medida após a inferência, não no pico.
Não foi realizado teste de carga.

### 13.3. Comparação das imagens Docker

| Imagem | Tamanho em disco | Content size |
|---|---:|---:|
| Pipeline sem IA - 9696-v2 | 232 MB | 56,9 MB |
| Pipeline com IA - 9696-v3 | 613 MB | 144 MB |
| Render com IA - 9696-v3 | 595 MB | 139 MB |

O aumento decorre principalmente das bibliotecas científicas.
A imagem Render contém os componentes necessários à API,
persistência, inferência e snapshot demonstrativo.

## 14. Decisões arquiteturais

| Decisão | Justificativa |
|---|---|
| API REST stateless | Independência de sessões e facilidade de evolução |
| Mensageria assíncrona | Desacoplamento entre ingestão e processamento |
| Processamento orientado a eventos | Tratamento das mensagens conforme seu recebimento |
| SQLite | Simplicidade e baixo custo operacional para o protótipo |
| Docker Compose | Reprodutibilidade do ambiente local |
| PaaS | Redução da complexidade de administração da infraestrutura |
| Imagens versionadas | Rastreabilidade das versões publicadas |
| CI automatizado | Identificação antecipada de falhas |
| Isolation Forest | Detecção de anomalias sem dados rotulados |
| Treinamento sintético | Reprodutibilidade do modelo |
| Inferência sob demanda | Separação entre ingestão e análise |
| Cache do modelo | Redução de treinamentos repetidos |
| Snapshot SQLite | Publicação sem dependência do broker local |

**Streaming:** ingestão e processamento assíncrono dos eventos IoT conforme seu recebimento pelo RabbitMQ.

**Batch:** a inferência sob demanda analisa um conjunto delimitado de eventos válidos persistidos no SQLite. Não existe um job Batch agendado nesta implementação. Consolidações periódicas e reprocessamento histórico representam possibilidades de evolução.

## 15. Segurança

Foram adotadas as seguintes medidas:

- Credenciais fornecidas por variáveis de ambiente.
- Exclusão de arquivos sensíveis do versionamento.
- Execução dos containers com usuário não root.
- Utilização de dados simulados.
- Separação das dependências de produção e desenvolvimento.
- Utilização do token disponibilizado pelo GitHub Actions para autenticação no registro de imagens.
- Revisão dos registros da base demonstrativa antes da publicação.

## 16. Custos e limitações

A arquitetura foi dimensionada para um cenário acadêmico e demonstrativo, priorizando simplicidade, reprodutibilidade e baixo custo operacional.

O ambiente local utiliza recursos computacionais disponíveis no Cloud Shell. A publicação utiliza uma plataforma gerenciada, reduzindo a necessidade de administração de servidores.

### Estimativa mensal de custos do protótipo

| Recurso | Serviço utilizado | Custo mensal estimado |
|---|---|---:|
| Desenvolvimento e execução | Google Cloud Shell | US$ 0,00 |
| Versionamento | GitHub público | US$ 0,00 |
| Integração contínua | GitHub Actions | US$ 0,00 |
| Registro de imagens | GHCR público | US$ 0,00 |
| Mensageria | RabbitMQ em container | US$ 0,00 adicional |
| Persistência | SQLite | US$ 0,00 adicional |
| Publicação da API | Render, modalidade gratuita | US$ 0,00 |
| **Total estimado** | **Protótipo acadêmico** | **US$ 0,00** |

A estimativa considera a utilização dentro dos limites gratuitos
dos serviços e não representa uma infraestrutura dedicada de produção.

A API é publicada no Render, na região Oregon (US West), utilizando
a branch main e o arquivo Dockerfile.render. O deploy é realizado
manualmente após a validação da integração contínua.

Os custos efetivos dependem dos planos contratados, do volume de
mensagens, da retenção de dados e dos recursos utilizados.

Para um ambiente de produção, recomenda-se avaliar:

- Banco de dados gerenciado e persistente.
- Broker de mensagens disponível em nuvem.
- Integração contínua entre ingestão, processamento e API publicada.
- Autenticação e autorização da API.
- Servidor WSGI apropriado para produção.
- Monitoramento e observabilidade.
- Políticas de backup e recuperação.
- Escalabilidade e disponibilidade.
- Treinamento e validação do modelo com dados reais representativos.
- Monitoramento da qualidade do modelo.
- Paginação dos eventos analisados.
- Testes de carga e concorrência.

A implementação atual combina validação de eventos, análise descritiva e detecção de anomalias por aprendizado não supervisionado. O modelo utiliza dados sintéticos e não foi validado em equipamentos reais.

## 17. Conclusão

O projeto consolidou os conceitos de desenvolvimento de APIs REST, mensageria, persistência, conteinerização, integração contínua e publicação em nuvem.

Os testes realizados demonstraram o funcionamento do pipeline IoT, incluindo a identificação de duplicidades, o isolamento de eventos inválidos e a disponibilização dos indicadores consolidados.

A arquitetura desenvolvida constitui uma base para evolução em cenários de monitoramento IoT com maior volume de dados, integração em tempo real e serviços gerenciados em nuvem.

A incorporação do Isolation Forest ampliou a capacidade analítica
da solução, permitindo identificar comportamentos atípicos nas
medições simuladas sem alterar os dados persistidos.

A integração entre o pipeline IoT, a API REST e o modelo de IA
foi validada localmente, com 33 testes automatizados aprovados
e execução em container não root.
