# Modelo inicial de ameaças

Estado: levantamento para orientar implementação e testes, não avaliação de segurança concluída.

## Ativos

Identidades de publicação e implantação, chaves de assinatura, fontes aprovadas, candidatos, registros de decisão, catálogo, workloads e dados dos consumidores.

## Ameaças e verificações esperadas

| Ameaça | Controle a projetar | Evidência de aceite |
|---|---|---|
| Autor envia código ou build malicioso | Build descartável sem segredos de produção e revisão independente | Build não consegue assumir a identidade de publicação |
| Conta de mantenedor comprometida | Aprovação por versão, proteção de políticas e revisão por outra pessoa | Alteração da fonte não libera entrega sem nova decisão |
| Troca do artefato após revisão | Autorização vinculada ao digest | Digest divergente é rejeitado |
| Uso indevido de credenciais do CI | OIDC restrito, permissões mínimas e papéis segregados | Origem não autorizada falha ao assumir o papel |
| Dependência ou base vulnerável | Entradas fixadas, SBOM, análise e política de exceção | Entrada de risco tem decisão rastreável e prazo de tratamento |
| Imagem assinada mas não aprovada | Verificação de autorização no destino | Assinatura válida sem autorização não libera implantação |
| Retrocesso para versão não autorizada | Política de versão, validade e atualização de confiança | Replay de autorização inválida é rejeitado |
| Apagamento de evidências | Retenção e controles separados | Tentativas de alteração são bloqueadas ou registradas conforme o requisito |
| Comprometimento da chave | Rotação, resposta a incidentes e atualização da confiança | Exercício documentado de substituição e bloqueio de novas entregas |

## Limites

- Assinatura comprova autenticidade sob uma identidade confiada; não comprova ausência de malware.
- Scanners e revisão humana podem falhar.
- Administradores da infraestrutura são autoridades de confiança. Exceções e mudanças em proteções precisam de registro.
- Publicar, baixar, instalar e executar são eventos distintos.
- Suspender uma versão não a remove automaticamente dos destinos.
- Restaurar um binário não restaura dados ou desfaz migrações.
- Aplicações que modificam o host exigem análise própria; um contêiner ou Flatpak não elimina esse risco por si só.

O primeiro piloto não aceitará código de terceiros não confiáveis em ambientes com acesso administrativo ou credenciais de produção.
