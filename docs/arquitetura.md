# Arquitetura e decisões

O SempreJusto Conecta é um monólito Django organizado em apresentação, lógica de negócio e persistência. A estrutura atende ao desenvolvimento individual e ao volume inicial de uso previsto, sem serviços distribuídos.

| Camada | Responsabilidade | Tecnologia |
| --- | --- | --- |
| Apresentação | Formulários, navegação, mensagens, equipe e consulta individual | Templates Django, HTML5, CSS3, Bootstrap 5.3 |
| Lógica de negócio | Autenticação, permissões, elegibilidade, conflitos, sugestões, publicação | Python e Django |
| Persistência | Usuários, atividades, disponibilidades e atribuições com integridade | Django ORM e SQLite |

As validações do navegador orientam o preenchimento. As decisões sobre permissão e consistência são verificadas no servidor. A consulta de elegibilidade deve usar o mesmo conjunto de regras aplicado às atribuições e à publicação.

## Dados essenciais

| Entidade | Dados e relacionamentos principais |
| --- | --- |
| Usuário | Nome, e-mail único, hash de senha, perfil, situação ativa e autodeclaração etária. Um voluntário pode ter várias disponibilidades e atribuições. |
| Atividade | Nome, descrição, data, início, fim, local, quantidade de voluntários, situação e coordenador responsável. Uma atividade pode ter várias atribuições. |
| Disponibilidade | Voluntário, data e intervalo de horário. Deve cobrir integralmente uma atividade para torná-lo elegível. |
| Escala/atribuição | Vínculo individual entre voluntário e atividade, com responsabilidades. A equipe é o conjunto desses vínculos. |

A aplicação coleta somente os dados necessários à identificação, autenticação e organização das equipes. Não coleta CPF, endereço residencial, informações financeiras nem dados das crianças e famílias atendidas. A autodeclaração etária evita coletar a data de nascimento completa.

## Decisões que reconciliam as experiências

### Flask na Experiência 1 e Django na Experiência 2

A primeira proposta previa Python com Flask. A modelagem posterior especificou Python 3.12, Django 5.2 LTS, MVT, ORM, formulários e autenticação integrados. O código segue Django, a decisão mais recente e detalhada, preservando o objetivo e o fluxo definidos inicialmente.

### Sugestão automática com revisão humana

A geração de sugestões automáticas aparece explicitamente na Experiência 1. A Experiência 2 enfatiza a seleção de participantes pela coordenação e a publicação após as validações. O MVP combina os dois compromissos: a aplicação pode sugerir uma equipe a partir dos voluntários elegíveis, mas o coordenador revisa, ajusta e publica. Uma sugestão não equivale a uma escala aprovada e não garante que haverá voluntários suficientes.

### Quantidade mínima e critério etário

A Experiência 1 estabelece pelo menos três voluntários **maiores de 16 anos** por encontro. A Experiência 2 usa uma quantidade positiva de vagas e não repete explicitamente o critério etário na tabela visível de usuário. Para preservar a regra de negócio inicial, a implementação exige quantidade mínima de três e elegibilidade etária na organização das equipes. A quantidade de vagas limita as atribuições; quando houver vagas adicionais sem cobertura, um aviso informa o coordenador, que pode publicar ao atingir o mínimo de três elegíveis.

O campo booleano `maior_de_16` registra uma autodeclaração conforme a redação do levantamento. Ele não comprova idade nem substitui um procedimento da instituição. O significado operacional de “maiores de 16” e qualquer verificação adicional devem ser confirmados com a coordenação durante a validação. Não se coleta data de nascimento no MVP.

### Atualização de disponibilidades

RF09 foi classificado como desejável na Experiência 2. A edição é incluída nesta implementação, junto à exclusão de registros, desde que não torne incompatível uma atribuição vigente. A aplicação rejeita alterações que comprometam compromissos já registrados, com mensagem explicativa.

### Dados fictícios e validação

O cenário de demonstração usa Gabriel Almeida, Lucas Ribeiro e Ana Costa como personagens fictícios e calcula um domingo futuro. O PDF cita 13/12/2026 para um roteiro específico; a data calculada evita que a demonstração deixe de funcionar por usar uma data passada.

A validação externa é uma atividade a executar e documentar. O software, os dados de exemplo e os testes técnicos não demonstram aprovação do parceiro comunitário.

## Situações e consistência

O fluxo normal é atividade planejada, composição de equipe, revisão e publicação. Atividades concluídas ou canceladas não recebem novas atribuições. A publicação verifica se há cobertura suficiente e se cada atribuição permanece válida. Alterações posteriores devem preservar a consistência entre disponibilidade, situação da atividade e equipe divulgada.

Intervalos são tratados como períodos do mesmo dia. Um horário final igual ou anterior ao inicial é inválido. Períodos consecutivos, em que um termina exatamente quando o outro começa, não constituem sobreposição.

## Evolução prevista

SQLite é proporcional ao MVP de baixa concorrência. A hospedagem exige arquivo de banco privado e persistente, além de cópias de segurança. Crescimento de usuários ou de gravações concorrentes pode justificar PostgreSQL, com migração e validação próprias.

Controle de presença, relatórios de participação, finanças, doações e integrações externas permanecem fora do escopo. Essas possibilidades não alteram os critérios de entrega desta versão.

## Limitações dos documentos de origem

Os PDFs exportados apresentam trechos cortados no rodapé. Na Experiência 2, a tabela visível de requisitos começa RF07, mas não expõe seu texto completo nem os textos integrais de RF08 e RF09. A síntese em [requisitos](requisitos.md) usa os fluxos e as justificativas visíveis nas outras páginas e identifica a prioridade de RF09 conforme o próprio documento. Não representa transcrição literal de conteúdo ausente.

As capturas do protótipo representam interface e fluxo; não comprovam os mecanismos internos de autenticação, segurança, persistência ou desempenho.
