# Atena

[![CodeQL](https://github.com/PedroMarineli/atena/actions/workflows/github-code-scanning/codeql/badge.svg)](https://github.com/PedroMarineli/atena/actions/workflows/github-code-scanning/codeql)

**Atena is a lightweight ERP for small businesses**, bringing inventory, sales, and finance together in one Django application. It is built with Django 5.1, PostgreSQL, Tailwind CSS, Alpine.js, and HTMX, and runs with Docker Compose.

**Modules:** Dashboard · Inventory · Sales · Finance · Administration

**Quick start:** copy `.env.example` to `.env`, then run `docker compose up -d --build` (details below, in Portuguese).

Sistema de gestão empresarial (ERP) simplificado, desenvolvido para auxiliar pequenas empresas no controle de estoque, vendas e financeiro.

## 🚀 Tecnologias Utilizadas

- **Backend:** [Django 5.1](https://www.djangoproject.com/) (Python)
- **Banco de Dados:** [PostgreSQL](https://www.postgresql.org/)
- **Frontend:**
  - [Tailwind CSS](https://tailwindcss.com/) (Estilização)
  - [Alpine.js](https://alpinejs.dev/) (Interatividade leve)
  - [HTMX](https://htmx.org/) (Requisições dinâmicas sem Page Reload)
- **Infraestrutura:** [Docker](https://www.docker.com/) & Docker Compose

## 📋 Funcionalidades

O sistema é dividido em módulos principais:

- **Dashboard:** Visão geral do negócio com acesso rápido aos módulos.
- **Inventário (`inventory`):**
  - Cadastro de Produtos e Serviços
  - Categorização de itens
  - Gestão de Fornecedores
  - Controle de Estoque (com alertas de estoque mínimo)
- **Vendas (`sales`):**
  - Gestão de Clientes
  - Realização de Vendas (Produtos e Serviços)
  - Status de pedidos (Pendente, Finalizada, Cancelada)
- **Financeiro (`finance`):**
  - Controle de Receitas e Despesas
  - Contas a Pagar e Receber
- **Administração:** Gestão de usuários e configurações da organização.

## 🛠️ Pré-requisitos

Para rodar o projeto, você precisa ter instalado:

- [Docker](https://docs.docker.com/get-docker/)
- [Docker Compose](https://docs.docker.com/compose/install/)

## ⚙️ Configuração e Execução

1. **Clone o repositório:**

   ```bash
   git clone https://github.com/PedroMarineli/atena.git
   cd atena
   ```

2. **Configure as variáveis de ambiente:**

   Crie um arquivo `.env` na raiz do projeto baseando-se no exemplo:

   ```bash
   cp .env.example .env
   ```

   Edite o arquivo `.env` com suas configurações (ex: credenciais do banco).

3. **Suba os containers com Docker Compose:**

   ```bash
   docker-compose up -d --build
   ```

4. **Acesse a aplicação:**

   O sistema estará disponível em: [http://localhost:8888](http://localhost:8888)
## 🧪 Comandos Úteis

Executar comandos dentro do container (ex: criar superusuário, rodar migrações manuais):

```bash
docker-compose exec web python manage.py createsuperuser
docker-compose exec web python manage.py migrate
```

Parar os containers:

```bash
docker-compose down
```

## 📁 Estrutura do Projeto

- `core/`: Configurações principais do Django (`settings.py`, `urls.py`).
- `dashboard/`: App da página inicial.
- `inventory/`: App de gestão de estoque e produtos.
- `sales/`: App de vendas e clientes.
- `finance/`: App financeiro.
- `templates/`: Templates HTML globais e componentes.
