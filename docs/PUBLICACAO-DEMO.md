# Publicação do demonstrador

A CLI em Flatpak tem ID permanente `io.github.ricardo_pompeu.ArtifactGovernancePlatform`, canal `stable` e origem sugerida `agp`. A chave é exclusiva deste projeto e não é a chave do Bipe.

1. Abra um PR e execute o check **Testes e validação**.
2. Integre a versão revisada e inicie **Construir candidato AGP** em `main`.
3. Confira código, resultados, `candidate.json` e o hash do bundle. Em uma cópia Git limpa daquele commit, com as ferramentas de publicação disponíveis, execute:

   ```sh
   python3 scripts/release.py promote RUN_ID SHA256_FLATPAK_REVISADO SHA256_NATIVO_REVISADO
   ```

4. A ferramenta confirma execução oficial, commit e hash. Importa e assina o mesmo commit OSTree sem executar o candidato. Prepara a origem e um `release.json` assinado com o inventário completo de arquivos.
5. Execute `python3 scripts/release.py publish`. O snapshot final é conferido antes do commit em `gh-pages`.
6. O workflow valida assinatura e inventário integral. O deployment **agp-production** exige aprovação no GitHub antes de servir o catálogo pelo Pages.

A chave privada permanece em `~/.local/share/artifact-governance-platform-signing` (ou `AGP_SIGNING_HOME`), fora do código e do CI. Mantenha backup privado e certificado de revogação em local protegido. A configuração inicial usa armazenamento local com permissões restritas e não um HSM ou uma chave de hardware. Nunca publique o chaveiro nem o certificado de revogação; apenas a chave pública em `security/` é pública.

O fingerprint público esperado está em `security/release-fingerprint.txt`. Não altere chave e identidade da origem como se fosse uma atualização comum; planeje a rotação e a atualização da confiança dos clientes.

Ricardo Pompeu é o curador inicial e aprovador do deployment. Como há um único curador, a configuração permite sua própria aprovação. Isso não é revisão independente por duas pessoas. Antes de aceitar software de terceiros, separe papéis e exija outro revisor.

Publicação assinada não implica ausência de falhas. O demonstrador continua experimental; os componentes AWS da proposta não são provisionados por esse processo.

A partir de 0.2.0, o CI também gera `AGP-cli.tar.gz` e testa o instalador em um prefixo temporário. `candidate.json` registra os dois hashes. A promoção copia os dois conteúdos revisados, sem reconstruí-los. `SHA256SUMS` recebe assinatura GPG para conferência do download nativo; `release.json` continua selando o snapshot completo. A versão nativa atualiza por instalação explícita de um novo pacote aprovado, não por um serviço automático.
