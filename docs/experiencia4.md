# Experiência Prática IV: publicação e monitoramento

Esta revisão prepara Render, PostgreSQL com TLS, Gunicorn, WhiteNoise e health check. O deploy só estará concluído depois de confirmar o endereço HTTPS e registrar as evidências reais.

## Evidências

- URL pública: pendente de confirmação após o primeiro deploy.
- Versão implantada: registrar o commit indicado pelo Render.
- Captura da aplicação: navegador completo com domínio público na barra de endereço.
- Monitoramento: configurar monitor HTTPS externo para `/healthz/`, observar uma verificação real e capturar o painel UP.
- Informar somente o período efetivamente acompanhado, sem estimativas de uptime anteriores ao monitor.

## Alternativa em GitHub Actions

O workflow `availability.yml` executa `check_availability.py` fora do Render a cada 15 minutos e manualmente. A variável de repositório `APP_URL` deve conter a origem HTTPS real. O script verifica certificado, HTTP 200, identidade do serviço e acesso ao banco. Até três tentativas toleram a retomada do plano gratuito. Falha gera processo não zero e execução vermelha, com resumo DOWN e horário UTC; sucesso gera resumo UP e tempo da última tentativa.

Notificações dependem das preferências de Actions da conta GitHub. Verificar antes de afirmar alertas por e-mail ativos. O agendador pode atrasar e o GitHub desabilita agendamentos públicos após 60 dias sem atividade. Não é uma garantia de disponibilidade contínua.

UptimeRobot pode ser o monitor principal: HTTPS para `/healthz/`, expectativa de HTTP 200 e intervalo de 15 minutos para limitar o consumo gratuito do banco. Só afirmar a configuração e o estado UP depois de observar o painel real.

## Verificações realizadas

Em 06/12/2026, 62 testes Django passaram localmente. Também passaram `makemigrations --check --dry-run`, `collectstatic --noinput` e `check --deploy --fail-level WARNING`. A conexão PostgreSQL externa foi verificada por TLS. Isso antecede a confirmação da aplicação pública e não substitui as capturas exigidas.
