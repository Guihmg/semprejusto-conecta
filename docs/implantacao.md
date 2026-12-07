# Implantação: Render e PostgreSQL

O navegador acessa o domínio público HTTPS do Render. O proxy gerenciado termina TLS e encaminha ao Gunicorn/Django. WhiteNoise serve CSS, JavaScript e arquivos do admin, com compressão e nomes com hash. O PostgreSQL externo é acessado por TLS. O desenvolvimento local pode continuar com SQLite.

## Banco e serviço

No Neon, crie um projeto gratuito e copie a conexão PostgreSQL com pooling, mantendo `sslmode=require` e, quando fornecido, `channel_binding=require`. Não publique credenciais no Git. A aplicação usa conexões curtas (`CONN_MAX_AGE=0`) e timeout de conexão de 10 segundos. A suspensão do compute por inatividade não apaga os dados.

No Render, crie um Web Service a partir do repositório público, branch `main`, runtime Python, plano **Free**, uma instância. `render.yaml` também descreve uma implantação por Blueprint.

| Campo | Valor |
| --- | --- |
| Build Command | `bash build.sh` |
| Start Command | `bash start.sh` |
| Health Check Path | `/healthz/` |
| Python | `3.12.16` |

| Variável | Configuração |
| --- | --- |
| `DJANGO_DEBUG` | `0` |
| `DJANGO_SECRET_KEY` | Segredo exclusivo com ao menos 50 caracteres; por exemplo, 48 bytes aleatórios em hexadecimal. |
| `DATABASE_URL` | Conexão PostgreSQL privada com TLS. Obrigatória no Render em produção. |
| `PYTHON_VERSION` | `3.12.16` |
| `DJANGO_ALLOWED_HOSTS` | No Render, o hostname exato da plataforma é usado automaticamente. Preencher ao adicionar domínio próprio. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | No Render, a origem HTTPS gerenciada é configurada automaticamente. Preencher ao adicionar domínio próprio. |

Não reutilize o segredo ilustrativo do CI. O projeto não carrega `.env` automaticamente. O Blueprint pede os dois segredos. O disco gratuito é efêmero e nunca armazena o banco de produção. Não há upload de mídia de usuários no MVP.

## Build e segurança

O build instala dependências, executa `collectstatic --noinput` e `check --deploy --fail-level WARNING`. O início do serviço executa `migrate --noinput`; se falhar, Gunicorn não inicia. No plano gratuito, isso substitui o comando de pré-deploy indisponível. A configuração usa um processo com duas threads e pressupõe uma única instância; para escalar, separar migrações e controlar sua concorrência.

DEBUG fica desabilitado, cookies são seguros e HttpOnly, e HTTPS, HSTS, CSRF e CSP permanecem ativos. A confiança em `X-Forwarded-Proto` é restrita ao Render. A limitação de login considera o último endereço acrescentado pelo ingress do Render ao `X-Forwarded-For`; fora dele, ignora esse cabeçalho.

Apenas `/healthz/` aceita a sondagem HTTP interna sem redirecionamento. O monitor externo usa HTTPS e valida o certificado. A rota não revela dados pessoais, credenciais ou detalhes de exceções.

Crie o administrador uma única vez com `createsuperuser`, usando a configuração privada do banco. O cadastro público cria somente voluntários. Não execute `seed_demo` em produção nem importe o SQLite fictício como base real.

## Aceitação e manutenção

Após publicar, verificar HTTPS, cadastro/login, permissões, arquivos estáticos, resposta 200 de `/healthz/` e persistência após novo deploy. Registrar commit, horário, URL e capturas reais do navegador. Ativar o monitor externo e observar o primeiro resultado antes de afirmar disponibilidade.

Antes de mudanças no banco, gerar backup protegido com `pg_dump` e testar restauração em base separada. O plano gratuito do Neon tem retenção e cotas limitadas; não substitui backups próprios. Restaurar uma versão do código não desfaz migrações nem restaura dados.

O Render gratuito pode suspender por inatividade e apresentar demora no primeiro acesso, tem cotas mensais e não oferece disco persistente. O PostgreSQL gratuito do próprio Render expira em 30 dias, motivo para preferir o Neon. O Neon também tem cotas de compute, armazenamento e tráfego. A configuração atende à publicação acadêmica de pequeno uso; não há SLA ou alta disponibilidade contratada. Não habilitar planos pagos automaticamente.

## Referências

- [Deploy Django no Render](https://render.com/docs/deploy-django)
- [Limitações do Render gratuito](https://render.com/docs/free)
- [Planos e cotas do Neon](https://neon.com/docs/introduction/plans)
- [WhiteNoise com Django](https://whitenoise.readthedocs.io/en/stable/django.html)
- [Cabeçalhos de proxy no Render](https://render.com/articles/how-to-proxy-analytics-through-your-own-domain)
