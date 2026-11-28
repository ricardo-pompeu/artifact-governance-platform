# Contribuição

O núcleo cloud está na fase de arquitetura. Há uma CLI nativa e Flatpak com testes e fluxo próprio de publicação. São bem-vindas revisões do modelo de ameaças, propostas de contratos, critérios de teste e decisões sobre identidade e distribuição.

Abra uma issue para mudanças de escopo e um pull request com problema, proposta, limites e forma de validação. Registre decisões relevantes em `docs/adr/`.

Não adicione credenciais, chaves privadas, dados de clientes, IDs de contas reais desnecessários ou recursos cloud que serão provisionados automaticamente. Exemplos devem usar dados fictícios.

Uma mudança não deve ser apresentada como implementada ou segura sem evidências. Os testes do demonstrador rodam no CI; a infraestrutura AWS será introduzida em incrementos separados. Mudanças de confiança, assinatura e privilégios precisam de revisão específica.

Ricardo Pompeu é o mantenedor inicial. Revisão independente por uma segunda pessoa é um requisito antes de aceitar entregas de terceiros para produção.
