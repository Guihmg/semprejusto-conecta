# Verificação do incremento inicial

Data: 06/12/2026. Ambiente local: Windows, Python 3.13, Django 5.2.20 e SQLite. O ambiente Python 3.12 previsto no planejamento também está definido na matriz de CI para Windows e Linux; o resultado remoto deve ser consultado no GitHub Actions.

## Comandos executados

- `python manage.py test`: 52 testes aprovados, cobrindo domínio, permissões, fluxo HTTP e segurança.
- `python manage.py check`: nenhuma ocorrência.
- `python manage.py makemigrations --check --dry-run`: nenhuma alteração pendente.
- `python manage.py check --deploy`: nenhuma ocorrência com configuração de produção de teste, chave fictícia longa e hosts explícitos. Isso verifica configurações, sem comprovar uma hospedagem externa.
- `git diff --cached --check`: sem erros de espaço em branco.

## Teste pelo navegador

Foi usado exclusivamente o banco local fictício criado por `seed_demo`.

1. Entrada com a conta da coordenação.
2. Sugestão automática para o encontro de 13/12/2026, das 09:00 às 12:00.
3. Revisão e salvamento de Ana Costa, Gabriel Almeida e Lucas Ribeiro, com responsabilidades padrão.
4. Publicação da escala salva, com confirmação e indicação de 3 de 3 vagas.
5. Encerramento de sessão e entrada como Gabriel Almeida.
6. Registro de disponibilidade adicional para 20/12/2026, das 09:00 às 12:00, com confirmação.
7. Consulta da participação publicada, data, horário, local, equipe e responsabilidade.
8. Inspeção da consulta individual em viewport de 320 × 800 px, sem excesso horizontal de conteúdo.

Também foi inspecionado o painel em viewport de 1440 × 1000 px. A inspeção visual não substitui a avaliação completa de acessibilidade, navegação por teclado e ampliação de texto prevista no roteiro.

## Correções da autorrevisão

- A regra etária foi concentrada na elegibilidade para a escala, permitindo registrar disponibilidades sem declaração de idade.
- E-mail normalizado na autenticação, inclusive entrada com letras maiúsculas.
- Login administrativo submetido ao mesmo limitador de tentativas do login público.
- Responsabilidades vazias recebem a descrição padrão; marcações HTML são rejeitadas.
- Administração de contas restrita a superusuários, mesmo que um usuário staff receba permissões de edição.
- Publicação revalida os usuários lidos dentro da transação.
- O helper de teste de login foi renomeado para não sobrescrever `unittest.TestCase.fail`; os seis testes de segurança foram repetidos e aprovados.

## Pendências de validação

Não foram realizados testes com o representante externo, medição LCP no cenário de 100 usuários/30 atividades/300 disponibilidades/150 atribuições, teste de instalação em um equipamento Linux físico, avaliação completa de WCAG ou implantação pública da aplicação. Não há resultados desses procedimentos a declarar. O repositório público contém o código; hospedar o sistema para uso pelo instituto é uma etapa posterior.
