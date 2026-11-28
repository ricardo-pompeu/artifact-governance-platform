# ADR 0001 — Núcleo comum e adaptadores

Estado: proposta inicial.

## Contexto

Flatpak, imagens OCI e pacotes para instâncias têm formatos, consumidores e mecanismos de confiança diferentes. A experiência do Bipe mostrou a utilidade de candidatos identificados e aprovação de publicação, mas não demonstra uma plataforma multiformato.

## Decisão proposta

Definir um núcleo para identidade de versão, evidências, políticas e autorização. Integrar os destinos por adaptadores que preservem as garantias e limitações de cada ecossistema. O primeiro piloto AWS será OCI; Flatpak permanece como referência e futura integração.

## Consequências

- Não haverá pacote ou manifesto universal executado por todos os consumidores.
- Cada adaptador precisa de testes no destino, não apenas de geração de metadados.
- O publicador não deve executar código vindo dos candidatos.
- Promover sem reconstruir se aplica ao conteúdo de cada artefato candidato.
- A assinatura e a autorização são conceitos distintos, mesmo quando o mesmo fluxo as coordena.

## Alternativa descartada nesta proposta

Reempacotar todos os formatos como Flatpak. Isso não atende adequadamente serviços em contêineres e instalação gerenciada em instâncias.
