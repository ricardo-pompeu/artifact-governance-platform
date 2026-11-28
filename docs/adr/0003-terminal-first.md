# ADR 0003 — CLI nativa e terminal em sandbox

Estado: implementado em 0.2.0; substitui a escolha gráfica da ADR 0002.

## Decisão

Remover a interface GTK/Libadwaita. Fornecer comandos de diagnóstico, inspeção, exportação e instalação. Para servidores, distribuir um pacote Python nativo, sem dependências gráficas. Manter ID, canal e chave do Flatpak para atualizar instalações existentes.

A execução nativa pode chamar o Flatpak do host depois de conferir a chave e obter autorização explícita. Automação com --yes exige --fingerprint. A execução em sandbox apenas analisa e exporta; não solicita execução genérica no host.

## Consequências

- Não depende de sessão desktop, portal de abertura ou loja gráfica.
- O Flatpak conserva somente a permissão de rede; seu runtime continua GNOME 50 por compatibilidade do provedor Python.
- A CLI nativa não exige Flatpak para análise/exportação, mas precisa dele para instalar este formato.
- Não há implementação de operações AWS ou de outros adaptadores de instalação nesta versão.
- Tar nativo e bundle Flatpak são candidatos distintos, construídos no CI, identificados por hashes e promovidos sem reconstrução depois de revisados.
