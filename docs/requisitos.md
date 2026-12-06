# Requisitos e critérios de aceitação

Esta matriz relaciona o MVP às Experiências Práticas 1 e 2. As descrições são sínteses para implementação. Os trechos cortados dos PDFs estão registrados em [arquitetura e decisões](arquitetura.md); não foram reconstruídos como se fossem texto literal.

## Requisitos funcionais

| ID | Prioridade na Experiência 2 | Comportamento e critério de aceitação |
| --- | --- | --- |
| RF01 | Obrigatório | Cadastrar nome, e-mail válido e único e senha. Cadastro público cria voluntário; o perfil de coordenador só pode ser concedido pela administração autorizada. Rejeitar e-mail repetido, inclusive por variação de maiúsculas e minúsculas. |
| RF02 | Obrigatório | Autenticar por e-mail e senha e disponibilizar funções conforme o perfil. Rejeitar credenciais incorretas, conta inativa e acesso administrativo por voluntário. |
| RF03 | Obrigatório | Registrar data e horário de disponibilidade do voluntário autenticado. Rejeitar data passada, fim igual ou anterior ao início, duplicidade e sobreposição na mesma data para o mesmo usuário. |
| RF04 | Obrigatório | Coordenador cadastra atividade com nome, data, horários, local e quantidade necessária de participantes. Campos essenciais e horários devem ser válidos; a atividade inicia planejada. A regra preservada da Experiência 1 estabelece pelo menos três vagas. |
| RF05 | Obrigatório | Coordenador consulta somente voluntários ativos, elegíveis e com disponibilidade que cubra o intervalo completo da atividade. Excluir quem tenha atribuição vigente conflitante; disponibilidade parcial não basta. |
| RF06 | Obrigatório | Coordenador inclui participantes e responsabilidades na escala. Revalidar disponibilidade, conflitos, duplicidade e limite de vagas; rejeitar atribuições em atividades canceladas ou concluídas. |
| RF07 | Obrigatório | Coordenador publica a escala revisada. Bloquear publicação com menos de três voluntários elegíveis ou com atribuição inválida e respeitar o limite de vagas; a operação torna as participações consultáveis pelos respectivos voluntários. Se o mínimo for atingido e houver vagas adicionais sem cobertura, avisar o coordenador sem impedir a publicação. |
| RF08 | Obrigatório | Voluntário consulta suas próprias participações publicadas, com data, horário, local, situação, equipe e responsabilidades necessárias à atividade. Rascunhos e escalas individuais de terceiros não são acessíveis por troca de identificador. |
| RF09 | Desejável, incluído no MVP | Voluntário edita suas disponibilidades. Reaplicar as regras de data, horários e sobreposição e impedir alterações que invalidem atribuições vigentes. Exclusão obedece à mesma proteção. |

RF07 a RF09 estão sintetizados a partir do fluxo, das telas e da justificativa de priorização visíveis na Experiência 2, porque a exportação corta parte da tabela original.

## Regras herdadas da Experiência 1

| Regra | Comportamento esperado |
| --- | --- |
| Equipe mínima | Cada encontro precisa de pelo menos três voluntários ativos e declarados maiores de 16 anos. A quantidade definida para a atividade é o limite de participantes. Vagas adicionais não preenchidas geram aviso, mas o mínimo de três permite publicação por decisão da coordenação. |
| Sugestão automática | Considerar apenas voluntários elegíveis e horários compatíveis. Gerar uma sugestão para revisão, sem publicar automaticamente e sem fabricar cobertura quando faltarem participantes. |
| Autonomia da coordenação | Permitir composição manual, revisão e aprovação antes da publicação. |
| Cobertura insuficiente | Apresentar aviso textual e contagem de participantes, possibilitando ação antecipada da coordenação. |
| Responsabilidades | Registrar e exibir responsabilidades relacionadas às atividades e à organização do lanche. |

O campo `maior_de_16` é uma autodeclaração, não uma verificação documental. A decisão mantém a regra inicial sem coletar data de nascimento.

## Requisitos não funcionais

| ID | Compromissos | Como verificar |
| --- | --- | --- |
| RNF01 | Login individual, autorização por perfil e titularidade, Argon2id com salt, senhas com ao menos 12 caracteres e validadores de qualidade, HTTPS na implantação, cookies seguros, expiração após 30 minutos de inatividade e logout efetivo. Após cinco falhas consecutivas, restrição de 15 minutos considerando conta e origem; falhas usam mensagem genérica. | Inspecionar hash de conta fictícia; testar acessos válidos e inválidos, autorização, limitação de tentativas, expiração e logout. Conferir cookies e HTTPS no ambiente remoto. |
| RNF02 | Validação no servidor, CSRF, ORM parametrizado, escape de saída, proteção de conteúdo e configuração de produção por variáveis. Banco e backups privados; dados mínimos. Controles alinhados aos riscos tratados no planejamento OWASP. | Testar operações sem CSRF, acesso indevido, entradas de SQL e HTML como dados; executar `check --deploy` com configuração de produção e revisar dependências e exposição de arquivos. Não equivale a certificação de segurança. |
| RNF03 | Instalação reproduzível em Windows/Linux, acesso móvel pelo navegador e persistência na hospedagem. Mediana do LCP inferior a 3 segundos na consulta individual, nas condições previstas. | CI verifica instalação e testes nos dois sistemas. O ensaio de navegador usa cinco medições após aquecimento, cache desabilitado, 1,6 Mbps de download, 750 Kbps de upload e 150 ms de latência adicional; dados fictícios: 100 usuários, 30 atividades, 300 disponibilidades e 150 atribuições. |
| RNF04 | Alvos de interação de pelo menos 44 × 44 pixels CSS, contraste textual mínimo de 4,5:1, zoom a 200%, rótulos associados, teclado com foco visível, mensagens com texto/símbolo/cor e uso a partir de 320 pixels sem rolagem horizontal nas tarefas essenciais. | Inspeção manual e ferramentas de acessibilidade nas três telas centrais, com teclado, zoom e largura móvel; registrar barreiras e correções. A interface responsiva sozinha não comprova todos os critérios. |

O detalhamento dos ensaios e a ficha de registro estão em [validação](validacao.md).

## Fora do escopo

Gestão financeira, doações, estoque de roupas, reembolsos e pagamentos; integrações automáticas com WhatsApp, Google Forms, redes sociais e serviços externos de notificação; aplicativos Android/iOS; cadastro e acompanhamento das crianças e famílias; controle de presença e relatórios de participação.
