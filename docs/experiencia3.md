# Experiência 3: implementação e controle de versão

O material fornecido descreve uma etapa de organização do código, repositório remoto público, histórico com commits semânticos e revisão por Pull Request. A parte visível da entrega solicita a URL pública e uma captura da página inicial do repositório, comprovando sua criação e visibilidade. Isso não dispensa os demais itens de implementação, histórico e autorrevisão apresentados nos objetivos da etapa.

## Repositório para a entrega

URL completa: [https://github.com/Guihmg/semprejusto-conecta](https://github.com/Guihmg/semprejusto-conecta).

O repositório foi verificado como público na preparação desta implementação, em 06/12/2026. A criação inicial continha somente um README. Confirme o estado que estiver publicado na hora da entrega, pois uma cópia local ou um arquivo ZIP não atualiza o GitHub automaticamente.

## Histórico semântico

Cada commit deve corresponder a uma mudança real e coesa. Exemplos de tipos adequados:

| Tipo | Uso | Exemplo |
| --- | --- | --- |
| `feat` | Funcionalidade | `feat: permitir registro de disponibilidades` |
| `fix` | Correção | `fix: bloquear publicação com cobertura insuficiente` |
| `test` | Verificação de comportamento | `test: cobrir conflitos entre atribuições` |
| `docs` | Documentação | `docs: registrar execução e critérios de validação` |
| `ci` | Automação | `ci: verificar Django em Windows e Linux` |

Não retrodate commits nem produza um histórico que simule trabalho anterior. A data do cronograma acadêmico é planejamento; os registros do Git devem refletir quando cada alteração foi feita.

## Pull Request e autorrevisão

Crie uma branch para o incremento e abra um Pull Request para `main`. Na descrição, registre o problema, o comportamento entregue, os comandos de verificação realmente executados e as limitações materiais. Use a aba **Files changed** para rever o código antes da integração.

Roteiro de autorrevisão:

- O fluxo atende RF01 a RF09 e preserva as regras da Experiência 1?
- Permissões e titularidade são verificadas no servidor?
- Elegibilidade, conflitos, quantidade mínima e publicação usam regras consistentes?
- As alterações de disponibilidade preservam atribuições vigentes?
- O repositório contém somente código e dados fictícios, sem banco, segredos ou evidências pessoais?
- README, migrações e configuração permitem reproduzir o ambiente?
- Os resultados relatados correspondem a comandos ou sessões realmente realizados?

Registre no próprio PR o resultado da autorrevisão e correções encontradas, sem afirmar que houve revisão por terceiros. O GitHub pode impedir que o autor aprove formalmente seu próprio PR; a autoanálise pode ficar documentada na descrição do PR, junto às verificações e decisões.

## Captura exigida

Após publicar o incremento que será apresentado, abra a página inicial do repositório e faça uma captura legível contendo:

1. URL e nome `Guihmg/semprejusto-conecta`.
2. Indicação de visibilidade **Public**.
3. Arquivos e pastas do projeto.
4. README descrevendo o MVP e sua execução.

Cole a URL completa no campo de link da plataforma acadêmica e anexe a captura no campo de evidência. Não use uma imagem de protótipo como se fosse a página real do GitHub. Se houver outros campos na continuação da experiência, siga as instruções deles; as três imagens recebidas mostram somente parte da etapa.

## Registro da entrega

| Evidência | Preenchimento após realização |
| --- | --- |
| URL do repositório | `https://github.com/Guihmg/semprejusto-conecta` |
| Branch e commit funcional verificado | `feat/mvp-escalas` · `15db978f2cc247a690466a29476eed3ff3bad569` |
| URL do Pull Request | [Pull Request #1](https://github.com/Guihmg/semprejusto-conecta/pull/1) |
| Autorrevisão e correções | Registradas na descrição do PR e em [verificação inicial](verificacao-inicial.md) |
| Execução de CI | [Execução 47632232116](https://github.com/Guihmg/semprejusto-conecta/actions/runs/47632232116), aprovada em Windows e Linux com Python 3.12 |
| Captura da página inicial pública | Anexar na plataforma acadêmica |

Código, Pull Request e CI foram publicados em 06/12/2026. A versão baixada do GitHub também foi comparada com o código local e submetida aos 52 testes. A captura e o envio à plataforma acadêmica têm evidências próprias; este registro não declara que a entrega na plataforma foi enviada, nem substitui a validação com o instituto.
