# ADR 0002 — Cliente de origens publicadas

Estado: histórico da versão 0.1.0. A escolha gráfica foi substituída pela [ADR 0003](0003-terminal-first.md).

## Contexto

É necessário demonstrar uma origem própria reconhecida pelo Flatpak e permitir ao usuário apontar outro projeto que já distribui um aplicativo. A escolha de escopo foi instalar uma origem já publicada, não gerar empacotamento ou pipelines para projetos arbitrários.

## Decisão

Implementar um cliente GTK/Libadwaita em sandbox que consulta projetos públicos, encontra a referência em GitHub Pages, identifica campos e chave e envia a referência exata à loja via FileLauncher/portal. A confirmação e a instalação ficam sob controle do Flatpak do host.

Não solicitar execução genérica no host, credenciais do GitHub ou acesso geral aos arquivos. Limitar os endereços à fronteira HTTPS do mesmo Pages para esta versão. Não executar nenhum conteúdo do projeto apontado.

O diagnóstico de sucesso refere-se somente à instalação do demonstrador. O cliente não certifica segurança do projeto externo nem comprova a instalação de outro aplicativo.

## Consequências

- Funciona com origens existentes compatíveis, incluindo a do Bipe.
- Suporte a outros domínios e repositórios privados exige revisão própria.
- O catálogo/projeto AWS permanece uma iniciativa de governança; este cliente é apenas uma demonstração de um adaptador de consumo.
- O pacote tem uma origem própria e chave independente, com publicação controlada por aprovação humana.
