# Roteiro de demonstração e validação

Este documento é um plano e um modelo de registro. Campos vazios não são resultados. Os testes automatizados e as verificações locais de desenvolvimento não substituem a validação com o parceiro comunitário nem a medição em navegador.

## Preparar a demonstração

Siga a instalação no README e execute `python manage.py seed_demo` com `DJANGO_DEBUG=1` e uma senha definida em `DEMO_PASSWORD`. O comando usa contas fictícias e um domingo futuro. Anote a data exibida pelo comando para usar nas tarefas abaixo.

Use sessões distintas do navegador ou faça logout para alternar entre as contas fictícias. A aplicação funcional usa autenticação real; a troca de perfis simulada do protótipo da Experiência 2 não concede acesso na aplicação.

Para executar T01, a disponibilidade solicitada deve estar ausente antes do início. Se o cenário de demonstração já tiver esse registro, remova-o em uma base de teste antes da sessão, preservando as disponibilidades dos demais voluntários. Prepare também a atividade sem publicação. Não use contas, senhas ou dados reais no ensaio acadêmico.

## Três tarefas observáveis

| Tarefa | Enunciado apresentado ao participante | Estado inicial | Resultado esperado |
| --- | --- | --- | --- |
| T01 - Registrar disponibilidade | Você poderá ajudar no próximo encontro de domingo, das 09:00 às 12:00. Registre essa disponibilidade. | Login de `gabriel@example.test`, sem esse registro. | Disponibilidade persistida na data solicitada e reconhecimento da mensagem de confirmação. |
| T02 - Elaborar e publicar | Organize uma equipe com três voluntários disponíveis para o encontro de domingo e publique o resultado. | Login de `coordenacao@example.test`, atividade planejada e disponibilidades dos três voluntários registradas. | Gabriel, Lucas e Ana incluídos, responsabilidades revisadas, cobertura suficiente e publicação confirmada. Pode-se usar a sugestão automática, seguida de revisão. |
| T03 - Consultar participação | Consulte sua participação e informe a data, o horário, o local e a situação da atividade. | Login de `gabriel@example.test` após T02. | Consulta da escala publicada e interpretação correta das informações. |

A Experiência 2 cita 13/12/2026. Na demonstração executável, substitua essa data pelo domingo futuro criado no cenário e registre a substituição na ficha. Preserve o mesmo intervalo de horário e a mesma quantidade de participantes.

## Sessão com representante externo

O planejamento da Experiência 2 prevê uma sessão de aproximadamente 20 minutos com um representante da coordenação, preferencialmente presencial, em celular ou computador com Chrome. A data prevista no documento era 06/12/2026; isso não demonstra que a sessão aconteceu.

Antes do teste, explique o objetivo acadêmico e obtenha a concordância do participante. Esclareça que o teste avalia a interface. Apresente uma tarefa por vez, sem ensinar antecipadamente os botões. Registre tempo, erros, hesitações e pedidos de ajuda. Ofereça ajuda quando solicitada ou quando não for possível prosseguir, registrando a intervenção.

Critérios definidos na Experiência 2:

- Concluir corretamente as três tarefas; pelo menos duas sem auxílio.
- Concluir T02 em até 180 segundos e as três tarefas em até 480 segundos no total.
- Obter satisfação de pelo menos 4 em escala de 1 a 5.
- Não ocorrer falha crítica, perda de informação, publicação incorreta, exposição de dados ou barreira de acessibilidade que impeça a tarefa.

Inicie a contagem após a leitura da tarefa e encerre quando o resultado correto aparecer. Não pause por erros ou pedidos de ajuda. Erros corrigidos autonomamente não tornam uma tarefa malsucedida. Tempo baixo ou satisfação alta não compensam falha nas tarefas.

### Ficha a preencher após execução real

| Campo | Registro |
| --- | --- |
| Data/hora e versão/commit | A preencher |
| Participante e função, com concordância | A preencher em registro privado |
| Dispositivo, navegador e ambiente | A preencher |
| Dados fictícios e data do cenário | A preencher |

| Tarefa | Tempo em segundos | Sem auxílio / com auxílio / falha | Erros, hesitações e ajuda |
| --- | --- | --- | --- |
| T01 | A medir | A observar | A registrar |
| T02 | A medir | A observar | A registrar |
| T03 | A medir | A observar | A registrar |
| Total | A calcular | - | - |

Pergunta final: **Qual é seu nível de satisfação com a clareza das informações e a facilidade de navegação?** Registre a resposta sem indução: 1 muito insatisfeito; 2 insatisfeito; 3 nem satisfeito nem insatisfeito; 4 satisfeito; 5 muito satisfeito. Registre comentários separadamente dos resultados observados.

Decisão a registrar: aceito, aceito com ajustes ou revisão obrigatória. Se uma meta mínima falhar, registre as correções e repita os testes afetados. Um representante fornece evidência preliminar, sem generalização estatística para toda a comunidade. Preserve dados identificáveis e autorizações fora do repositório público.

## Verificações técnicas

Execute `python manage.py test`, `python manage.py check` e `python manage.py makemigrations --check --dry-run`. Registre comando, ambiente, versão e resultado real. Verifique especialmente:

- Cadastro com e-mail repetido, senha inválida e tentativa de conceder perfil administrativo pelo formulário público.
- Login de conta inativa, senha incorreta, cinco falhas consecutivas, expiração de sessão e logout.
- Acesso administrativo por voluntário e acesso a disponibilidades ou escalas individuais de terceiros.
- Disponibilidade passada, invertida, duplicada, parcial e sobreposta.
- Atribuição duplicada, conflito de horários, equipe sem vagas e tentativa em atividade encerrada.
- Bloqueio de publicação com menos de três elegíveis ou atribuição incompatível; publicação com três pessoas e aviso de saldo quando a atividade solicitar mais vagas.
- Alteração de disponibilidade que invalidaria atribuição vigente.
- Sugestão com cobertura possível e com falta de candidatos; nenhuma publicação automática.
- Persistência de responsabilidades e consulta somente após a publicação.
- CSRF, escape de conteúdo e hashes Argon2id em contas fictícias.

No ambiente de produção, execute também `python manage.py check --deploy` e confira HTTPS, cookies, exposição do banco e comportamento de erros. A aprovação dos testes não é uma auditoria completa de segurança.

## RNF03: desempenho e portabilidade

1. Prepare base fictícia com 100 usuários, 30 atividades, 300 disponibilidades e 150 atribuições.
2. Use Android com pelo menos 4 GB de RAM ou ambiente equivalente controlado; registre versão do Chrome, dispositivo, servidor e commit.
3. Configure a rede no DevTools: 1,6 Mbps download, 750 Kbps upload e latência adicional de 150 ms. Desabilite o cache do navegador.
4. Aqueça o servidor com uma execução. Faça cinco carregamentos da página de escalas individuais e registre LCP.
5. Ordene os cinco tempos e use o terceiro como mediana. A meta é mediana inferior a 3 segundos.

| Medição | LCP em segundos |
| --- | --- |
| 1 | A medir |
| 2 | A medir |
| 3 | A medir |
| 4 | A medir |
| 5 | A medir |
| Mediana | A calcular |

Preserve capturas do DevTools e as configurações de rede. Verifique instalação em Windows e Linux e acesso nos navegadores Chrome, Edge, Firefox e Safari conforme a plataforma disponível. A matriz de CI cobre Python e testes de servidor; não simula esses navegadores nem comprova LCP.

## RNF04: acessibilidade

Nas telas de disponibilidade, gerenciamento e consulta individual, verifique teclado e ordem de foco, foco visível, rótulos associados, contraste textual de 4,5:1, botões de 44 × 44 pixels CSS, zoom de 200% e largura de 320 pixels. Confirme que mensagens comunicam resultado por texto e símbolo, além da cor.

Registre tela, condição, barreira encontrada e correção. Ferramentas automáticas ajudam a detectar problemas, mas complemente com execução manual das tarefas.

## Indicadores de resultado da Experiência 1

| Indicador | Cálculo e meta planejada |
| --- | --- |
| Redução de tempo da elaboração | `(tempo anterior - tempo com o sistema) / tempo anterior × 100`; meta de redução de pelo menos 50%, comparando períodos equivalentes. |
| Conformidade das escalas | `encontros com cobertura adequada / encontros programados × 100`; meta de 100%, com insuficiências sinalizadas antecipadamente. |
| Continuidade das atividades | `atividades realizadas / atividades programadas × 100`; meta de pelo menos 90%, registrando motivos dos cancelamentos. |

Essas metas dependem de acompanhamento real. O MVP não inclui controle de presença; a realização efetiva de atividades deve ser coletada com a coordenação, em registro separado, e não inferida automaticamente de uma escala publicada. Se o denominador for zero, registre o indicador como não calculável.
