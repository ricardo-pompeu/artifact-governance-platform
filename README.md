# Artifact Governance Platform

Infraestrutura aberta para governar a construção, aprovação e distribuição de artefatos de software em AWS, com entrega para registros OCI, instâncias gerenciadas e repositórios Flatpak.

**Estado:** CLI 0.2.0 implementada, sem interface gráfica; arquitetura AWS em definição. Há distribuição nativa em Python e em Flatpak. O adaptador atual analisa origens Flatpak já publicadas. Não há implantação de recursos AWS ativa.

## Instalação e atualizações pela loja

[Instalar o AGP](https://ricardo-pompeu.github.io/artifact-governance-platform/AGP.flatpakref)

O AGP é um **programa de terminal distribuído em Flatpak**. Abra o arquivo na GNOME Software ou no Discover e confirme a instalação. A origem `agp` fornece as próximas versões pela mesma loja; não é necessário reinstalar arquivos manualmente a cada atualização.

A versão 0.2.0 fica disponível após a aprovação da publicação `agp-production` no GitHub. A aprovação da publicação é do mantenedor; a instalação é confirmada pelo usuário no computador dele.

Depois de instalar pela loja, use no terminal:

```sh
flatpak run io.github.ricardo_pompeu.ArtifactGovernancePlatform check
flatpak run io.github.ricardo_pompeu.ArtifactGovernancePlatform inspect https://github.com/ricardo-pompeu/bipe --json
```

Não há janela GTK/Libadwaita. A loja gerencia o pacote; os comandos operam no terminal. O ID e a chave da origem são preservados para atualizar a mesma aplicação.

Veja [instalação, comandos e exportação de referências](docs/DEMONSTRADOR.md). A instalação nativa em Python é uma alternativa avançada; não é necessária para usar ou atualizar o Flatpak pela loja.

## Problema

Equipes que distribuem software por fontes próprias precisam relacionar o código de origem ao conteúdo instalado ou implantado. Ter um pipeline, um hash ou uma assinatura isoladamente não demonstra que aquele conteúdo foi revisado e autorizado para produção.

A proposta é estabelecer uma cadeia verificável de decisões e evidências: qual conteúdo foi construído, com quais entradas, por qual processo, quem autorizou a entrega e onde ela ocorreu.

## Arquitetura proposta

```mermaid
flowchart TD
    A[Código e manifesto versionados] --> B[PR e políticas]
    B --> C[Construção descartável sem acesso a produção]
    C --> D[Candidatos identificados e evidências]
    D --> E[Testes e avaliação de risco]
    E --> F{Aprovação vinculada ao conteúdo}
    F -->|Rejeitado| A
    F -->|Aprovado| G[Assinatura e promoção sem reconstrução]
    G --> H[Catálogo de versões autorizadas]
    H --> I[OCI / Amazon ECR]
    H --> J[Pacotes / EC2 e Systems Manager]
    H --> K[Flatpak / OSTree e AppStream]
    I --> L[Verificação antes da implantação]
    J --> M[Entrega controlada e resultado da instalação]
    K --> N[Verificação pelo cliente Flatpak]
    L --> O[Inventário e auditoria]
    M --> O
    N --> O
```

O inventário depende de integração explícita com os destinos. Um log de publicação não comprova instalação. Cada formato tem seu próprio artefato; promoção sem reconstrução se aplica a cada candidato aprovado, não a um binário universal.

## Componentes planejados

| Camada | Tecnologia proposta | Responsabilidade |
|---|---|---|
| Infraestrutura como código | Terraform | Identidades, armazenamento, registros e observabilidade |
| Colaboração e CI/CD | GitHub e GitHub Actions | Submissão, verificações e candidatos |
| Identidade temporária | OIDC, AWS IAM e STS | Acesso limitado por workflow e ambiente |
| Construção | Runners descartáveis ou CodeBuild | Executar builds sem credenciais de produção |
| Evidências | S3, SBOM e relatórios de procedência | Registrar entradas, resultados e decisões |
| Contêineres | Amazon ECR e mecanismo de assinatura compatível | Distribuir imagens por digest |
| Instâncias | AWS Systems Manager Distributor | Distribuir pacotes e acompanhar resultados |
| Catálogo Flatpak | OSTree, AppStream e GPG | Manter uma origem própria assinada |
| Auditoria | CloudTrail e registros de implantação | Relacionar ações, identidades e artefatos |

A escolha final de ferramentas e custos será registrada em decisões de arquitetura antes da implementação. O processo de publicação do demonstrador é separado da arquitetura AWS, que continua planejada.

## Princípios

- Aprovar versões exatas, sem conceder autorização permanente ao autor.
- Separar construção, revisão, assinatura e publicação.
- Executar conteúdo não confiável sem acesso às identidades de produção.
- Verificar autorização e assinatura no destino, além de assinar na origem.
- Registrar commit, digest, ambiente, política e decisão.
- Tratar assinatura, auditoria, vulnerabilidades e isolamento como controles diferentes.
- Preservar o mecanismo de confiança de cada formato; Flatpak não substitui OCI, RPM ou DEB.
- Projetar recuperação e fim de suporte desde o início.

## Primeiro caso de referência

O [Bipe](https://github.com/ricardo-pompeu/bipe) foi usado para experimentar candidatos identificados, assinatura local, verificação integral de catálogo e aprovação de publicação pelo GitHub. Ele é um projeto separado. Essa experiência não representa validação de uma plataforma AWS ou de uma arquitetura para múltiplos autores.

## Documentação

- [Arquitetura e fronteiras de confiança](docs/ARCHITECTURE.md)
- [Modelo inicial de ameaças](docs/THREAT-MODEL.md)
- [Plano de implementação e critérios de aceite](docs/ROADMAP.md)
- [ADR 0001 — Núcleo comum e adaptadores de distribuição](docs/adr/0001-core-and-adapters.md)
- [Contribuição](CONTRIBUTING.md)
- [Segurança](SECURITY.md)

## Próxima entrega do núcleo cloud

Especificar o contrato de uma versão e seu conjunto de evidências. O primeiro piloto AWS deverá provar tanto uma entrega autorizada quanto o bloqueio de um artefato alterado, não aprovado ou emitido por uma origem não confiável.

Licença [MIT](LICENSE). O projeto é independente e não é afiliado à AWS, ao GitHub, ao Flathub ou ao GNOME.
