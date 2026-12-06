# SempreJusto Conecta

Aplicação web para organizar as disponibilidades, atividades comunitárias e escalas de voluntários do Instituto SempreJusto. O coordenador consulta quem pode participar, recebe uma sugestão de equipe, revisa as atribuições e publica a escala. Cada voluntário consulta suas próprias participações e responsabilidades.

MVP acadêmico desenvolvido a partir das Experiências Práticas 1 e 2. A contribuição ao ODS 10, especialmente à meta 10.2, é indireta: facilitar a participação voluntária e a continuidade das ações comunitárias.

## Fluxo implementado

1. Cadastro com nome, e-mail único, senha e autodeclaração de ser maior de 16 anos. Cadastros públicos recebem o perfil de voluntário.
2. Login individual e registro, edição ou exclusão de disponibilidades, sem invalidar atribuições existentes.
3. Cadastro de atividades pela coordenação, com data, horário, local e quantidade necessária de participantes.
4. Consulta de voluntários elegíveis, sugestão automática de equipe e ajustes manuais pela coordenação.
5. Publicação após a verificação de cobertura, disponibilidade, conflitos e duplicidades.
6. Consulta individual das escalas publicadas e das responsabilidades da equipe.

Cada encontro exige pelo menos **três voluntários ativos e elegíveis**, respeitando o limite de vagas da atividade. Se houver mais vagas solicitadas, o sistema avisa sobre o saldo sem cobertura, mas permite à coordenação publicar após atingir o mínimo de três. A sugestão automática é um rascunho: a decisão de publicar pertence ao coordenador.

## Tecnologias

- Python 3.12 ou superior e Django 5.2 LTS.
- Django ORM, SQLite 3 para desenvolvimento e PostgreSQL para hospedagem.
- Templates Django, HTML5, CSS3 e Bootstrap 5.3.
- Argon2id para hashes de senha, com `argon2-cffi`.
- Testes Django e GitHub Actions em Windows e Linux com Python 3.12.
- Gunicorn e WhiteNoise para servir a aplicação e os estáticos em produção.

A Experiência 1 previa Flask; a Experiência 2 refinou a arquitetura para Django. A implementação segue a decisão mais recente e preserva as funcionalidades essenciais da proposta inicial. Veja [as decisões e a arquitetura](docs/arquitetura.md).

## Executar localmente

Instale o Python 3.12 ou superior e abra um terminal na pasta do projeto.

```text
python -m venv .venv
```

Ative o ambiente no Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Ou no Linux/macOS:

```bash
source .venv/bin/activate
```

Instale as dependências e prepare o banco:

```text
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
```

O superusuário permite acessar `/admin/` e conceder o perfil de coordenador a uma conta autorizada. O formulário público não concede esse perfil.

Para iniciar em modo de desenvolvimento no PowerShell:

```powershell
$env:DJANGO_DEBUG = "1"
python manage.py runserver
```

No Linux/macOS:

```bash
export DJANGO_DEBUG=1
python manage.py runserver
```

Abra [http://127.0.0.1:8000/](http://127.0.0.1:8000/). As opções de configuração estão em [.env.example](.env.example); use-as como referência para definir variáveis no terminal ou na hospedagem. Não publique o arquivo de banco nem segredos.

### Demonstração com dados fictícios

O comando `seed_demo` é destinado ao ambiente local com `DJANGO_DEBUG=1`. Defina uma senha de demonstração com no mínimo 12 caracteres e depois execute:

```powershell
$env:DJANGO_DEBUG = "1"
$env:DEMO_PASSWORD = "escolha-uma-senha-local-forte"
python manage.py seed_demo
python manage.py runserver
```

No Linux/macOS, use `export DJANGO_DEBUG=1` e `export DEMO_PASSWORD='escolha-uma-senha-local-forte'` antes dos comandos Python. Substitua o exemplo por uma senha escolhida para sua demonstração.

| Conta fictícia | Perfil |
| --- | --- |
| `coordenacao@example.test` | Coordenador |
| `gabriel@example.test` | Voluntário |
| `lucas@example.test` | Voluntário |
| `ana@example.test` | Voluntário |

As contas usam a senha informada em `DEMO_PASSWORD`. O cenário é criado para um domingo futuro, das 09:00 às 12:00. Os nomes são fictícios; o comando não importa registros reais da instituição. Confira o [roteiro de demonstração e validação](docs/validacao.md).

## Verificar o projeto

```text
python manage.py test
python manage.py check
python manage.py makemigrations --check --dry-run
```

O workflow [tests.yml](.github/workflows/tests.yml) executa esses comandos em Windows e Linux. A existência do workflow não comprova uma execução aprovada: consulte o resultado da execução em Actions.

Antes de uma implantação, configure as variáveis de produção e execute também:

```text
python manage.py check --deploy
```

Veja [as instruções de implantação](docs/implantacao.md). O servidor `runserver` serve à execução local; a disponibilização remota requer servidor WSGI, HTTPS e armazenamento persistente.

## Organização e acompanhamento

- [Requisitos e critérios de aceitação](docs/requisitos.md): RF01 a RF09 e RNF01 a RNF04.
- [Arquitetura e decisões](docs/arquitetura.md): camadas, dados e reconciliação das experiências anteriores.
- [Validação](docs/validacao.md): testes técnicos, usabilidade, desempenho e modelos de evidência.
- [Experiência 3](docs/experiencia3.md): repositório público, commits semânticos, Pull Request, autorrevisão e captura de tela.
- [Verificação inicial](docs/verificacao-inicial.md): testes executados, fluxo conferido no navegador e pendências de validação.

O repositório público é [Guihmg/semprejusto-conecta](https://github.com/Guihmg/semprejusto-conecta). O desenvolvimento deve manter commits que descrevam mudanças reais e revisão por Pull Request.

## Publicação e monitoramento

A configuração de produção utiliza um Web Service gratuito do Render e PostgreSQL externo com TLS. `render.yaml` registra a infraestrutura; `bash build.sh` instala dependências, coleta e comprime os arquivos estáticos e verifica a segurança. `bash start.sh` aplica migrações e inicia Gunicorn. A chave do Django e a conexão do banco ficam nas variáveis privadas da hospedagem.

`/healthz/` responde HTTP 200 com `status=up` quando a aplicação alcança o banco e a tabela de usuários; falhas de banco retornam HTTP 503 sem detalhes internos. O script `scripts/check_availability.py` faz a sondagem HTTPS externa e o workflow `availability.yml` permite monitoramento independente a cada 15 minutos, com relatório UP/DOWN em Actions. Configure a variável pública `APP_URL` no repositório antes de habilitar o monitor.

Estado desta revisão: configuração validada localmente com 62 testes e `check --deploy` sem ocorrências. A URL pública e as evidências devem ser registradas após a conclusão do deploy, conforme [o roteiro da Experiência IV](docs/experiencia4.md).

## Limites do MVP

Não contempla gestão financeira, doações, estoque, reembolsos, cadastro de crianças e famílias, controle de presença, relatórios de participação, aplicativos nativos ou integração automática com WhatsApp, formulários externos e serviços de notificações.

Os testes automatizados verificam comportamentos do software. A validação com representante externo, a medição de desempenho móvel e a avaliação de acessibilidade precisam de evidências próprias; não são apresentados como já realizados.
