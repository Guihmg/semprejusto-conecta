"""Sondagem HTTPS externa; falha o processo quando o serviço ou o banco não respondem."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def check(base_url, timeout=75):
    parsed = urlsplit(base_url)
    if parsed.scheme != 'https' or not parsed.netloc or parsed.username or parsed.password:
        raise ValueError('A URL de monitoramento deve ser HTTPS e não conter credenciais.')
    url = base_url.rstrip('/') + '/healthz/'
    started = time.monotonic()
    result = {'url': url, 'checked_at': datetime.now(timezone.utc).isoformat(), 'status': 'DOWN'}
    try:
        request = Request(url, headers={'User-Agent': 'SempreJusto-Availability/1.0', 'Cache-Control': 'no-cache'})
        with urlopen(request, timeout=timeout) as response:
            final_url = urlsplit(response.geturl())
            if (final_url.scheme != 'https' or final_url.hostname != parsed.hostname
                    or (final_url.port or 443) != (parsed.port or 443)):
                raise ValueError('O redirecionamento saiu da origem HTTPS monitorada.')
            payload = json.loads(response.read(4096))
            result['http_status'] = response.status
            if not isinstance(payload, dict) or response.status != 200 or payload.get('status') != 'up' or payload.get('database') != 'ok' or payload.get('service') != 'semprejusto-conecta':
                raise ValueError('A resposta não confirma a disponibilidade da aplicação e do banco.')
        result['status'] = 'UP'
    except HTTPError as exc:
        result.update(http_status=exc.code, error='Resposta HTTP de falha')
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        # Não registrar o corpo da resposta ou credenciais.
        result['error'] = type(exc).__name__
    result['response_ms'] = round((time.monotonic() - started) * 1000)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', required=True)
    parser.add_argument('--output', default='availability.json')
    args = parser.parse_args()
    attempts = []
    for attempt in range(3):
        result = check(args.url)
        attempts.append(result)
        if result['status'] == 'UP':
            break
        if attempt < 2:
            time.sleep(10)
    result = {**result, 'attempts': attempts}
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a', encoding='utf-8') as report:
            report.write(f"## SempreJusto Conecta — {result['status']}\n\n")
            report.write(f"- URL monitorada: {result['url']}\n- Verificação UTC: {result['checked_at']}\n")
            report.write(f"- Tempo da última tentativa: {result['response_ms']} ms\n- Tentativas: {len(attempts)}\n")
            report.write('- Critério UP: HTTPS válido, HTTP 200 e resposta da aplicação confirmando banco acessível.\n')
            report.write('\nEste resultado representa a verificação acima; não é uma garantia de disponibilidade contínua.\n')
    return 0 if result['status'] == 'UP' else 1


if __name__ == '__main__':
    sys.exit(main())
