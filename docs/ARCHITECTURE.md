# Arquitetura proposta

Estado: proposta. Nenhum componente AWS está implantado.

## Planos de responsabilidade

1. **Controle:** catálogo de versões, políticas versionadas, submissões e decisões.
2. **Construção:** ambientes descartáveis recebem fontes fixadas e produzem candidatos e evidências. Não recebem chaves de assinatura ou permissões de publicação em produção.
3. **Publicação:** verifica identidade da execução, digest e autorização antes de assinar e promover. Não executa scripts dos candidatos.
4. **Consumo:** mecanismos específicos de cada destino verificam se o conteúdo é autorizado e confiável antes da instalação ou implantação.
5. **Auditoria:** correlaciona eventos de origem, aprovação, publicação e entrega. Resultados ausentes permanecem desconhecidos, sem inferir instalação a partir do download.

Os papéis IAM de build, publicação e implantação devem ser distintos. OIDC requer condições de confiança restritas; sua simples habilitação não concede segregação. Antes do piloto, uma ADR decidirá as fronteiras entre contas AWS e o acesso administrativo de emergência.

## Contrato de versão a especificar

- Identidade do projeto e versão.
- Commit e entradas imutáveis, incluindo dependências e ambiente de construção.
- Artefatos por formato, arquitetura, algoritmo e digest.
- Inventário de componentes (SBOM), resultados de testes e análises.
- Permissões necessárias, alterações desde a versão anterior e exceções justificadas.
- Identidade do pipeline e evidências de procedência.
- Decisão de revisão, política aplicada, ambiente autorizado e condições de expiração ou reavaliação.
- Assinaturas e identidades de confiança adequadas a cada formato.
- Relações com versões substituídas e plano de suporte.

Esse contrato não é um manifesto nativo de Flatpak, Kubernetes ou SSM. Adaptadores terão responsabilidade de gerar e validar documentos compatíveis com esses consumidores.

## Adaptadores

### OCI / AWS

Construir uma imagem candidata, testar, registrar o digest e promover esse conteúdo após aprovação. ECR armazena as imagens. Uma política no destino precisa bloquear imagens não autorizadas. A assinatura de todo upload não equivale a aprovação para produção. O mecanismo concreto de verificação e admissão será validado antes de escolher ECS ou EKS como primeiro destino.

### Instâncias gerenciadas

Um piloto posterior avaliará Systems Manager Distributor, com pacote, manifesto, identidade de instalação e resultados por nó. RPM/DEB e os mecanismos de confiança de cada distribuição são uma extensão separada. Scripts de instalação podem ter privilégios elevados e precisam de revisão específica.

### Flatpak

Repositório OSTree e catálogo AppStream próprios, assinados por um publicador cuja chave é confiada pelo cliente. O cliente Flatpak verifica a publicação; as permissões definem o alcance do sandbox. GPG e o processo de confiança existente devem ser preservados até existir plano explícito de migração. Não há assinatura fornecida ou certificação automática pelo sistema operacional.

## Evidências e retenção

O desenho deverá fixar retenção, acesso e recuperação para logs, SBOMs, políticas e decisões. S3 versionado, Object Lock e eventos de dados do CloudTrail serão avaliados conforme o requisito; nenhum deles deve ser presumido ativo. Identificar hashes não demonstra reprodutibilidade: uma reconstrução independente precisa comparar resultados segundo critérios documentados.

## Fontes de referência

- [ECR: assinatura de imagens](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-signing.html)
- [EKS: verificação de assinaturas](https://docs.aws.amazon.com/eks/latest/userguide/image-verification.html)
- [Systems Manager Distributor](https://docs.aws.amazon.com/systems-manager/latest/userguide/distributor.html)
- [GitHub Actions e OIDC para AWS](https://github.com/aws-actions/configure-aws-credentials#oidc)
- [Distribuição Flatpak](https://docs.flatpak.org/en/latest/publishing.html)
