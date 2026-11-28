# Plano de implementação

As etapas AWS abaixo continuam planejadas. O demonstrador Flatpak já foi implementado como incremento independente de consumo e publicação; veja [seu escopo](DEMONSTRADOR.md). Isso não conclui as etapas cloud ou o contrato unificado de governança.

| Etapa | Entrega | Critério para concluir |
|---|---|---|
| 1. Contrato e políticas | Schema do registro de versão, estados e responsabilidades | Exemplos válidos e inválidos testados; revisão humana da política |
| 2. Núcleo local | Validação de candidatos, digests e decisões | Alteração após revisão impede a promoção |
| 3. Fundação AWS | Terraform, OIDC, IAM e armazenamento de evidências | Plano revisado, permissões testadas, orçamento e destruição do laboratório definidos |
| 4. Piloto OCI | Build descartável, ECR, assinatura e autorização | Imagem aprovada é entregue; adulterada e não aprovada são bloqueadas |
| 5. Auditoria e operação | Correlação de eventos, inventário e resposta a incidentes | Uma versão pode ser rastreada e um incidente simulado é investigável |
| 6. Outros destinos | Instâncias gerenciadas e adaptador Flatpak | Cada integração tem modelo de confiança, testes e limitações documentados |
| 7. Colaboração externa | Segundo curador e submissão sem escrita em produção | Autor não aprova a própria entrega; exceções administrativas são auditáveis |

Não publicar indicadores de conclusão baseados apenas na existência de arquivos Terraform ou workflows: cada etapa exige evidência de execução e testes de rejeição.

## Primeiro incremento

Especificar o schema do registro de versão e o ciclo candidato → avaliado → aprovado → promovido → suspenso/substituído. Vincular cada decisão ao conteúdo e à política utilizados. Decidir como reavaliar uma versão após descoberta de vulnerabilidade.

## Fora do primeiro piloto

Nova loja gráfica, suporte a todos os gerenciadores de pacotes, cluster de produção, aceitação pública de builds de terceiros, certificação de segurança ou conformidade e alegações de nível SLSA.
