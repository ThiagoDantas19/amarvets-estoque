<p align="center">
  <img src="docs/banner-v2.svg" alt="Sistema de Inventário e Estoque" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Flask-3.1-000000?style=flat-square&logo=flask&logoColor=white" alt="Flask 3.1">
  <img src="https://img.shields.io/badge/Peewee-4.0-4B8BBE?style=flat-square" alt="Peewee 4.0">
  <img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/Bootstrap-5.3-7952B3?style=flat-square&logo=bootstrap&logoColor=white" alt="Bootstrap 5.3">
  <img src="https://img.shields.io/badge/status-ativo-2ea44f?style=flat-square" alt="Status ativo">
</p>

<p align="center">
  Sistema web para <strong>controle de inventário e estoque</strong>, com contagem cega, importação de Excel, relatórios e identidade visual personalizável.
</p>

<p align="center">
  <a href="#sobre-o-projeto">Sobre</a> •
  <a href="#funcionalidades">Funcionalidades</a> •
  <a href="#personalização-da-empresa">Logo da empresa</a> •
  <a href="#capturas-de-tela">Capturas</a> •
  <a href="#como-executar">Como executar</a> •
  <a href="#modelo-de-dados">Modelo de dados</a>
</p>

---

## Sobre o projeto

O **Sistema de Inventário e Estoque** centraliza o catálogo de produtos, o saldo de cada setor e todo o ciclo de inventário em uma única aplicação web. A contagem é **cega** (o operador não vê a quantidade do sistema), feita em **duas etapas** e revisada por destaques visuais de divergência.

No fim do processo, administradores e visualizadores consultam relatórios com sobras, faltas e valores financeiros. A identidade visual do sistema é configurável: o administrador pode informar o nome da empresa e enviar a logo que aparece na navbar e na tela de login.

### O que o sistema resolve

- Substitui planilhas soltas por uma base única e rastreável.
- Reduz o viés da contagem ao esconder o saldo do sistema do operador.
- Permite conferência dupla e registro de observações por item.
- Mostra o impacto financeiro das divergências por setor e por inventário.
- Mantém histórico de importações, inventários e responsáveis por cada lançamento.
- Adapta a interface à empresa, sem precisar alterar o código.

## Funcionalidades

### Acesso e administração

- Autenticação com sessão e três perfis: `admin`, `operador` e `visualizador`.
- Rotas protegidas por perfil e por setor.
- CRUD de setores e associação de cada usuário a um ou mais setores.
- Ativação e desativação de usuários sem excluir o histórico.
- Registro de importações com arquivo, data, totais e responsável.
- Tela **Empresa** para alterar o nome e a logo da organização.

### Estoque e inventário

- Importação de planilha Excel **por setor**, criando ou atualizando produtos.
- Catálogo com código, nome, grupo/categoria, unidade de estoque, unidade de consumo, valor de custo e status.
- Inventário com referência padronizada no formato `Setor - AAAA-MM`.
- Fluxo de status: `aberto` → `em andamento` → `fechado`.
- Itens com saldo zero também entram na contagem, pois podem existir fisicamente.
- Validação de estoque importado antes de criar o inventário.

### Contagem

- Tela otimizada para contagem em lote, com navegação por `Tab`.
- Campos de **Contagem 1** e **Contagem 2**.
- Quantidade do sistema oculta durante a contagem.
- Destaque visual verde/vermelho conforme a divergência, persistente ao recarregar.
- Busca por nome ou código, filtro por contados/não contados e paginação (25, 30 ou 50 itens).
- Salvamento via AJAX, sem recarregar a página.
- Aviso de itens divergentes antes de finalizar.

### Relatórios e acompanhamento

- Dashboard com cards de progresso dos inventários ativos.
- Cards de itens contados, não contados, sobras e faltas.
- Resumo financeiro das divergências em reais.
- Gráficos de pizza e barras com Chart.js.
- Tabela detalhada com filtros e coluna **Perda/Ganho**.
- Exportação do inventário para Excel.
- Histórico de inventários fechados por setor.

### Experiência de uso

- Interface responsiva com Bootstrap 5 e Bootstrap Icons.
- Navbar adaptada ao perfil do usuário.
- Nome e logo da empresa exibidos em todas as páginas.
- Fonte Inter, gradientes suaves e cards com sombra.
- Feedback por mensagens flash e indicadores de progresso.

## Personalização da empresa

Acesse **Admin → Empresa** para configurar:

- **Nome da empresa** — exibido na navbar, no título das páginas e no login.
- **Logo** — enviada por upload e exibida na navbar e na tela de login.

Detalhes da implementação:

- Formatos aceitos: **PNG, JPG/JPEG e WebP**.
- Tamanho máximo: **2 MB**.
- A imagem é validada pela extensão, pelo tamanho e pela assinatura binária do arquivo.
- A logo fica armazenada no banco de dados, então o backup do `.db` já inclui a identidade visual.
- É possível remover a logo e voltar ao ícone padrão.
- Sem configuração, o sistema usa o nome **Inventário** e um ícone neutro.

## Capturas de tela

> Capturas feitas com **dados fictícios de demonstração**. Nenhuma informação real é exibida.

<p align="center">
  <img src="docs/screenshots/v2/02-dashboard.png" alt="Dashboard do administrador com progresso dos inventários" width="100%">
</p>

| Contagem cega | Itens do inventário |
|:---:|:---:|
| ![Tela de contagem](docs/screenshots/v2/03-contagem.png) | ![Itens do inventário](docs/screenshots/v2/05-itens-inventario.png) |

| Relatórios gerais | Relatório detalhado |
|:---:|:---:|
| ![Relatórios gerais](docs/screenshots/v2/07-relatorios.png) | ![Relatório detalhado](docs/screenshots/v2/08-relatorio-detalhe.png) |

<details>
<summary><strong>Configuração da empresa e catálogo de produtos</strong></summary>
<p align="center">
  <img src="docs/screenshots/v2/10-configuracoes.png" alt="Tela de configuração do nome e da logo da empresa" width="49%">
  <img src="docs/screenshots/v2/06-produtos.png" alt="Catálogo de produtos" width="49%">
</p>
</details>

<details>
<summary><strong>Inventários e versão mobile</strong></summary>
<p align="center">
  <img src="docs/screenshots/v2/04-inventarios.png" alt="Lista de inventários" width="49%">
  <img src="docs/screenshots/v2/09-mobile.png" alt="Tela de contagem em dispositivo móvel" width="220">
</p>
</details>

## Fluxo de contagem

```mermaid
flowchart LR
    A[Admin importa planilha Excel] --> B[Estoque do setor atualizado]
    B --> C[Admin cria inventário]
    C --> D[Admin abre para contagem]
    D --> E[Operador faz Contagem 1 e 2]
    E --> F{Divergência?}
    F -- Sim --> G[Destaque e observação]
    F -- Não --> H[Finaliza contagem]
    G --> H
    H --> I[Admin fecha inventário]
    I --> J[Relatórios e exportação Excel]
```

1. O admin importa a planilha do setor.
2. O admin cria o inventário do mês e o abre para contagem.
3. O operador conta os itens dos setores aos quais está vinculado.
4. O admin acompanha o progresso e fecha o inventário.
5. Admin e visualizadores consultam relatórios e exportam os dados.

## Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.10+ |
| Framework web | Flask 3.1 |
| ORM | Peewee 4 |
| Banco de dados | SQLite (modo WAL) |
| Autenticação | Flask-Login + Werkzeug |
| Templates | Jinja2 |
| Interface | Bootstrap 5.3, Bootstrap Icons e fonte Inter |
| Interatividade | JavaScript puro + AJAX |
| Gráficos | Chart.js |
| Planilhas | openpyxl |
| Servidor de produção | Waitress |

## Estrutura do projeto

```text
sistema-inventario-estoque/
├── app.py                       # factory do Flask, blueprints e configuração da empresa
├── wsgi.py                      # entrada de produção com Waitress
├── database.py                  # conexão SQLite e resolução do caminho do banco
├── models.py                    # modelos Peewee, incluindo Configuracao
├── estoque_service.py           # consultas de estoque por setor
├── seed.py                      # setores, usuários iniciais e configuração padrão
├── requirements.txt
├── .env.example
├── projeto                      # documento funcional/técnico
├── blueprints/
│   ├── auth.py                  # login e logout
│   ├── dashboard.py             # dashboard e progresso
│   ├── admin.py                 # usuários, setores, produtos, inventários e importação
│   ├── contagem.py              # contagem e lançamentos AJAX
│   ├── relatorios.py            # relatórios e exportação Excel
│   └── configuracoes.py         # nome e logo da empresa
├── templates/
│   ├── base.html
│   ├── auth/
│   ├── dashboard/
│   ├── admin/
│   │   └── configuracoes.html   # tela Admin → Empresa
│   ├── contagem/
│   └── relatorios/
├── static/
│   ├── cru.js
│   └── style.css
└── docs/
    ├── banner-v2.svg
    └── screenshots/
        └── v2/
```

## Como executar

### Pré-requisitos

- Python **3.10 ou superior**
- Git
- Navegador moderno

### Instalação

```bash
git clone https://github.com/ThiagoDantas19/sistema-inventario-estoque.git
cd sistema-inventario-estoque

python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### Variáveis de ambiente

O projeto **não carrega `.env` automaticamente**. Configure as variáveis no sistema operacional ou no serviço que executa a aplicação. O arquivo [`.env.example`](.env.example) serve apenas como referência.

| Variável | Obrigatória | Descrição |
|---|:---:|---|
| `SECRET_KEY` | Recomendada | Chave de assinatura das sessões. Se ausente, o app gera e persiste uma chave local em `instance/secret_key`. |
| `ADMIN_PASSWORD` | Recomendada | Senha do usuário `admin` criado pelo `seed.py`. |
| `OPERATOR_PASSWORD` | Opcional | Senha do usuário `operador1` criado pelo `seed.py`. |
| `DATABASE_PATH` | Opcional | Caminho do banco SQLite. Padrão: `inventario_estoque.db`. |

> **Importante:** não existem mais senhas padrão no código. Se `ADMIN_PASSWORD` ou `OPERATOR_PASSWORD` não forem definidas, o `seed.py` gera uma senha aleatória e a exibe **uma única vez** no terminal.

### Banco e dados iniciais

```bash
python seed.py
```

O `seed.py` é idempotente: cria os setores de exemplo, a configuração inicial da empresa e os usuários que ainda não existem. O banco é criado automaticamente e não vai para o Git.

### Desenvolvimento

```bash
python app.py
```

Acesse **http://localhost:5000**. O servidor de desenvolvimento roda com `debug=True`.

### Produção (rede interna)

Defina a `SECRET_KEY` e as senhas antes de subir o servidor:

```powershell
# Windows PowerShell
$env:SECRET_KEY = "troque-por-uma-chave-longa-e-aleatoria"
$env:ADMIN_PASSWORD = "troque-por-uma-senha-forte"
python wsgi.py
```

```bash
# Linux / macOS
export SECRET_KEY="troque-por-uma-chave-longa-e-aleatoria"
export ADMIN_PASSWORD="troque-por-uma-senha-forte"
python wsgi.py
```

O Waitress sobe em **http://0.0.0.0:8000**, permitindo acesso de outros dispositivos da rede interna.

## Segurança e credenciais

- Não versione `.env`, chaves, senhas ou bancos de dados — eles já estão no `.gitignore`.
- Troque qualquer senha que já tenha sido publicada ou compartilhada.
- Use uma `SECRET_KEY` longa e exclusiva por ambiente.
- Em acesso externo, use HTTPS e um proxy reverso.
- Faça backup do arquivo `.db`; ele contém os dados e a logo da empresa.
- O `seed.py` não redefine senhas de usuários existentes; ele apenas cria usuários ausentes.

## Importação de planilha

A importação é feita **por setor** e usa a primeira aba do arquivo. A primeira linha é tratada como cabeçalho e ignorada.

| Coluna | Índice | Campo no sistema | Observação |
|:---:|:---:|---|---|
| C | 2 | `codigo_externo` | Obrigatório; identifica o produto |
| D | 3 | `nome` | Nome do produto |
| F | 5 | `status` | `AP` vira **ativo**; os demais valores viram **pendente** |
| I | 8 | `categoria` | Exibido como **Grupo** na interface |
| K | 10 | `unidade` | Unidade de estoque; padrão `UN` |
| L | 11 | `unidade_consumo` | Unidade de consumo (opcional) |
| R | 17 | `valor_custo` | Usado nos relatórios financeiros |
| AA | 26 | `quantidade` | Saldo do produto no setor importado |

- Use preferencialmente arquivos **`.xlsx`** (o `openpyxl` não lê o formato antigo `.xls`).
- Cada importação atualiza o catálogo global de produtos e o estoque **do setor selecionado**.
- O histórico fica registrado na tela **Logs**, com arquivo, data, linhas processadas e responsável.

## Perfis e permissões

| Perfil | Pode fazer | Restrições |
|---|---|---|
| **Admin** | Gerenciar usuários, setores, produtos e inventários; importar planilhas; abrir/fechar inventários; acessar relatórios, logs e configurações da empresa | — |
| **Operador** | Visualizar e contar inventários `em andamento` dos seus setores; lançar contagem 1 e 2 | Não acessa administração, relatórios nem configurações |
| **Visualizador** | Consultar relatórios de inventários fechados e exportar Excel | Não conta, não importa e não administra |

## Modelo de dados

```mermaid
erDiagram
    USUARIO ||--o{ USUARIO_SETOR : possui
    SETOR ||--o{ USUARIO_SETOR : recebe
    SETOR ||--o{ ESTOQUE_SETOR : possui
    PRODUTO ||--o{ ESTOQUE_SETOR : compoe
    SETOR ||--o{ INVENTARIO : realiza
    USUARIO ||--o{ INVENTARIO : cria
    INVENTARIO ||--o{ INVENTARIO_ITEM : contem
    PRODUTO ||--o{ INVENTARIO_ITEM : participa
    USUARIO ||--o{ INVENTARIO_ITEM : lanca
    USUARIO ||--o{ IMPORTACAO : executa
```

- `usuario_setor`: associação muitos-para-muitos entre usuários e setores.
- `estoque_setor`: saldo atual de cada produto em cada setor (único por produto/setor).
- `inventario_item`: snapshot do saldo do sistema no momento da criação, mais as duas contagens, divergência e observação.
- `configuracoes`: nome da empresa e logo (armazenada como binário no banco).

## Decisões técnicas

- **Contagem cega:** o operador não recebe `qtd_sistema` na tela, reduzindo a tendência de "copiar" o saldo do sistema.
- **SQLite em modo WAL:** leve, sem servidor dedicado e adequado ao uso em rede interna por uma equipe pequena.
- **Renderização no servidor + AJAX pontual:** menos complexidade que uma SPA, mantendo o lançamento de itens fluido.
- **Logo no banco:** simplifica backup e evita depender de permissões de escrita em pastas estáticas.
- **Seed idempotente:** pode ser executado mais de uma vez sem duplicar setores ou usuários.
- **Dados fora do Git:** banco SQLite, planilhas, `.env` e chaves locais estão no `.gitignore`.

## Limitações e próximos passos

- [ ] Testes automatizados com `pytest` para regras de contagem e permissões.
- [ ] Migrações de schema versionadas.
- [ ] Docker e `docker-compose` para padronizar a execução.
- [ ] Rotina de backup automático do SQLite.
- [ ] Política de senhas fortes e fluxo de redefinição.
- [ ] Trilha de auditoria detalhada por item.
- [ ] Deploy com HTTPS e proxy reverso para acesso externo.

## Contribuindo

1. Faça um fork do projeto.
2. Crie uma branch descritiva: `git checkout -b feat/minha-melhoria`.
3. Commit com mensagens claras: `git commit -m "feat: adiciona filtro por categoria"`.
4. Envie para o seu fork e abra um Pull Request.

Sugestões, correções e relatos de bugs são bem-vindos na aba [Issues](https://github.com/ThiagoDantas19/sistema-inventario-estoque/issues).

## Licença

Este projeto não possui uma licença de código aberto definida. O código está público para consulta e aprendizado; para reutilização, entre em contato com o autor.

---

<p align="center">
  Sistema de inventário e estoque — feito com Flask, SQLite e Bootstrap.
</p>
