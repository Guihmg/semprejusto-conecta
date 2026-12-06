# Configuração e implantação

O ambiente local usa SQLite e o servidor de desenvolvimento do Django. Para acesso remoto, escolha uma hospedagem Python com HTTPS, servidor WSGI e armazenamento persistente privado para o banco. A contratação e a publicação remota são etapas separadas da execução local.

## Variáveis de ambiente

O arquivo `.env.example` é somente referência. A aplicação não carrega `.env` automaticamente: configure as variáveis no terminal, no gerenciador do serviço ou na hospedagem.

| Variável | Uso |
| --- | --- |
| `DJANGO_DEBUG` | `1` para desenvolvimento; `0` para produção. |
| `DJANGO_SECRET_KEY` | Chave privada de pelo menos 50 caracteres em produção; não registrar no Git. |
| `DJANGO_ALLOWED_HOSTS` | Lista de nomes de hosts autorizados, separados por vírgula. Em produção deve ser explícita, por exemplo `conecta.example.org`. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Origens HTTPS confiáveis, separadas por vírgula, quando necessárias; incluir esquema, por exemplo `https://conecta.example.org`. |
| `DJANGO_DB_PATH` | Caminho privado e persistente do SQLite. O padrão é `data/db.sqlite3` na pasta do projeto. |
| `DJANGO_SECURE_SSL_REDIRECT` | Redirecionamento HTTPS habilitado por padrão em produção. Ajustar somente conforme a terminação HTTPS e a configuração do proxy. |
| `DEMO_PASSWORD` | Senha exigida pelo cenário fictício `seed_demo`, disponível somente em desenvolvimento. |

Para gerar uma chave, use `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` e guarde o resultado como segredo na hospedagem.

Exemplo de preparação da configuração no PowerShell, substituindo os valores pelos do ambiente real:

```powershell
$env:DJANGO_DEBUG = "0"
$env:DJANGO_SECRET_KEY = "chave-privada-gerada-com-no-minimo-cinquenta-caracteres"
$env:DJANGO_ALLOWED_HOSTS = "conecta.example.org"
$env:DJANGO_CSRF_TRUSTED_ORIGINS = "https://conecta.example.org"
$env:DJANGO_DB_PATH = "C:\dados-privados\semprejusto\db.sqlite3"
python manage.py check --deploy
```

O exemplo não configura HTTPS nem cria a pasta persistente. Crie o diretório e conceda acesso somente à conta do serviço. Em Linux, use `export VARIAVEL='valor'` e um caminho equivalente, como `/var/lib/semprejusto/db.sqlite3`.

## Preparar e servir

No ambiente de destino, com as variáveis configuradas:

```text
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
waitress-serve --listen=127.0.0.1:8000 config.wsgi:application
```

Waitress está incluído nas dependências e pode servir a aplicação em Windows e Linux. Configure o serviço para reiniciar conforme a política da hospedagem. O proxy reverso deve fornecer HTTPS, encaminhar requisições para o servidor WSGI e servir os arquivos gerados em `staticfiles/`, sem expor o banco ou os arquivos internos do projeto.

Se o HTTPS terminar em um proxy, o Django precisa reconhecer corretamente o esquema da requisição para evitar redirecionamentos repetidos e garantir os controles de segurança. A aplicação não confia automaticamente em cabeçalhos de proxy. Configure a integração do ambiente somente quando o proxy controlado sobrescrever os cabeçalhos relevantes; registre essa decisão na configuração da implantação. Não desative o redirecionamento apenas para ocultar um erro de configuração.

O comando `check --deploy` verifica a configuração do Django. Ele não comprova o certificado HTTPS, a configuração do proxy, a privacidade do sistema de arquivos ou o sucesso de uma implantação externa.

## Persistência e cópias de segurança

Mantenha o SQLite em volume que sobreviva a reinicializações e novas versões. Não armazene o banco em diretório servido pela web. Faça backups com o mecanismo de backup do SQLite ou com gravações suspensas para preservar consistência; mantenha cópias protegidas e teste a restauração em ambiente separado.

Não execute `seed_demo` em uma base real. Antes de atualizar, registre a versão, faça backup consistente e execute migrações. Se a concorrência de gravações crescer, planeje a migração para PostgreSQL e teste os dados migrados.

## Aceitação da implantação

Confirme login e logout, permissões de ambos os perfis, persistência após reinício, arquivo SQLite inacessível pelo navegador, cookies seguros e as três tarefas do [roteiro](validacao.md). Registre as evidências do ambiente real e quaisquer pendências. A hospedagem e o domínio usados nos exemplos são ilustrativos.
