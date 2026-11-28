# AGP CLI — 0.2.0

Ferramenta de terminal, sem GTK ou Libadwaita. O adaptador atual analisa origens Flatpak públicas e permite sua instalação pelo host quando executado nativamente. Não provisiona AWS, instala agentes ou configura ECR/EKS/SSM.

## CLI nativa: servidores e instâncias

Requisitos: Python 3.10+, rede HTTPS. Apenas o comando `install` exige Flatpak no host; `inspect`, `reference` e o diagnóstico funcionam sem ele.

Após a aprovação da publicação 0.2.0, baixe o pacote e os controles assinados:

```sh
curl -fLO https://ricardo-pompeu.github.io/artifact-governance-platform/AGP-cli.tar.gz
curl -fLO https://ricardo-pompeu.github.io/artifact-governance-platform/SHA256SUMS
curl -fLO https://ricardo-pompeu.github.io/artifact-governance-platform/SHA256SUMS.asc
curl -fLO https://ricardo-pompeu.github.io/artifact-governance-platform/AGP-signing-key.asc
```

Antes de importar, confira a impressão digital da chave por um canal confiável. A identidade inicial publicada no código é **F99ACD13FF945A0F4FE39A053DCF8FD9C27530D0**. Baixar chave e assinatura do mesmo endereço não estabelece por si só a identidade do publicador.

```sh
gpg --show-keys --with-fingerprint AGP-signing-key.asc
gpg --import AGP-signing-key.asc
gpg --verify SHA256SUMS.asc SHA256SUMS
sha256sum --check --ignore-missing SHA256SUMS
```

Prossiga somente se a chave, a assinatura e o hash de `AGP-cli.tar.gz` estiverem corretos:

```sh
tar -xzf AGP-cli.tar.gz
python3 agp-cli/install.py --prefix "$HOME/.local"
"$HOME/.local/bin/agp" check
```

O instalador não usa sudo e não instala dependências. Grava código versionado sob `PREFIX/lib/agp-cli/` e um comando gerenciado em `PREFIX/bin/agp`. Recusa substituir outro programa chamado `agp` ou uma versão existente com conteúdo diferente. Para atualizar, repita o processo com um novo pacote aprovado; a versão nativa não possui atualização automática em segundo plano.

## Comandos

```sh
agp --help
agp check
agp check --json
agp inspect https://github.com/ricardo-pompeu/bipe
agp inspect https://github.com/ricardo-pompeu/bipe --json
agp reference https://github.com/ricardo-pompeu/bipe --output bipe.flatpakref
agp install https://github.com/ricardo-pompeu/bipe --dry-run
```

`check` informa ambiente, módulo e entrada CLI. A mensagem de sucesso e o resultado 3/3 são diagnósticos locais, não certificação de segurança do sistema, do software externo ou de AWS.

Na instalação interativa, compare a chave com a informação do mantenedor e digite a impressão digital completa. O padrão é escopo `user`; use `--scope system` explicitamente quando necessário e autorizado. Não há elevação automática de privilégios. O cliente evita uma duplicação conhecida se o mesmo aplicativo já está instalado no outro escopo e recusa colisões de nomes de origem.

Para automação nativa, obtenha a impressão digital esperada por um canal confiável e forneça os dois parâmetros:

```sh
agp install https://github.com/autor/projeto \
  --scope user --yes --fingerprint IMPRESSAO_DIGITAL_CONFIAVEL
```

O cliente verifica a chave, preserva os mesmos bytes da referência consultada e chama o Flatpak por argumentos, sem shell. O Flatpak verifica as assinaturas e pode criar a origem ou baixar dependências. Uma falha no processo não implica rollback de todas essas operações.

## CLI em Flatpak

O ID e a origem existentes são preservados para atualização: `io.github.ricardo_pompeu.ArtifactGovernancePlatform`, canal `stable`, origem sugerida `agp`.

```sh
flatpak install --user https://ricardo-pompeu.github.io/artifact-governance-platform/AGP.flatpakref
flatpak run io.github.ricardo_pompeu.ArtifactGovernancePlatform check
flatpak run io.github.ricardo_pompeu.ArtifactGovernancePlatform inspect https://github.com/ricardo-pompeu/bipe
```

O Flatpak fica sem permissões de display, GPU, IPC ou execução genérica no host. Ele mantém acesso à rede e usa GNOME 50 como provedor de runtime Python, sem iniciar uma interface gráfica. Para uma instância que só precisa da ferramenta de terminal, prefira a CLI nativa sem esse runtime adicional.

O sandbox não instala no host. Exporte pela saída padrão e execute a instalação explicitamente no terminal do host:

```sh
flatpak run io.github.ricardo_pompeu.ArtifactGovernancePlatform reference \
  https://github.com/ricardo-pompeu/bipe --output - > bipe.flatpakref
# Confira o retorno do comando e a referência antes de continuar.
flatpak install --user --from bipe.flatpakref
```

Essa confirmação é deliberada. O pacote não recebe `flatpak-spawn --host` ou acesso geral a arquivos do sistema. O app não depende mais de loja gráfica ou sessão desktop.

## Publicadores e escopo

O projeto público pode anunciar a referência com `.agp/distribution.json`:

```json
{
  "schema_version": 1,
  "flatpakref_url": "https://autor.github.io/projeto/Programa.flatpakref"
}
```

Sem descritor, é necessário exatamente um link `.flatpakref` na página inicial do Pages. A referência deve conter chave pública e apontar para a origem HTTPS desse mesmo autor/projeto. Runtimes adicionais só são aceitos pela referência oficial do Flathub.

Não há suporte a projetos privados, domínios personalizados, downloads de Releases ou URLs arbitrárias. O cliente não empacota projetos, não executa scripts remotos e não associa o binário ao commit consultado no GitHub. O leitor OpenPGP identifica chaves v4/v6; não verifica sua certificação, revogação ou identidade. A validação das assinaturas de instalação cabe ao Flatpak.

Não há coleta de credenciais do GitHub ou telemetria. GitHub e Pages recebem as consultas HTTPS iniciadas pelo usuário.

## Desenvolvimento

```sh
python3 -m unittest discover -s tests -v
python3 -m agp --help
python3 scripts/build-native.py
sh scripts/build-flatpak.sh /tmp/agp-build /tmp/agp-repo
```

A construção Flatpak exige SDK/runtime GNOME 50; a CLI nativa usa somente a biblioteca padrão Python. Testes de instalação de origens são simulados. Testes do instalador nativo gravam apenas em prefixos temporários.
