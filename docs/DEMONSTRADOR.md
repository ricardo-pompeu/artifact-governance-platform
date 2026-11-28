# Demonstrador Flatpak — 0.1.0

Este é o primeiro cliente funcional da plataforma, não uma implantação dos componentes AWS. Ele comprova instalação do próprio pacote e descobre origens Flatpak públicas já publicadas.

## Instalação

[Instalar o demonstrador](https://ricardo-pompeu.github.io/artifact-governance-platform/AGP.flatpakref)

Abra o arquivo na loja do sistema, confira o publicador e confirme. Na primeira publicação, esse endereço só fica disponível depois da aprovação do deployment `agp-production` no GitHub. É necessário Linux x86_64 com suporte a Flatpak e acesso ao runtime GNOME 50.

O `.flatpakref` inclui a chave pública e sugere o nome `agp` para a origem. Ela aponta para `https://ricardo-pompeu.github.io/artifact-governance-platform/repo/`. A loja escolhe ou solicita o escopo; instalações por usuário e sistema são distintas. Não é necessário adicionar a origem separadamente quando a loja processa a referência.

Para uma instalação explicitamente por usuário no terminal:

```sh
flatpak install --user https://ricardo-pompeu.github.io/artifact-governance-platform/AGP.flatpakref
flatpak run io.github.ricardo_pompeu.ArtifactGovernancePlatform
```

Depois, confira a origem e o aplicativo:

```sh
flatpak remotes --show-details
flatpak list --app --columns=application,origin
flatpak run io.github.ricardo_pompeu.ArtifactGovernancePlatform --check
```

O último comando produz JSON com `status: installed` e `passed: 3`. São verificações do contexto Flatpak, módulo e ícone do demonstrador, não uma certificação do sistema ou da segurança de outros projetos. Fora do pacote, o status é `development` e o comando termina com código 1.

## Conectar um projeto

1. Informe a URL principal de um projeto público: por exemplo, `https://github.com/ricardo-pompeu/bipe`.
2. Clique em **Analisar origem**. O cliente consulta metadados do GitHub e procura uma referência publicada no GitHub Pages daquele projeto.
3. Confira identificador, canal, endereço da origem e impressão digital da chave. Compare a chave com uma informação confiável do mantenedor antes de aceitá-la pela primeira vez.
4. Marque a confirmação e clique em **Abrir instalação na loja**.
5. Confirme na loja. É o Flatpak do sistema que cadastra a origem e verifica as assinaturas ao instalar ou atualizar.

O cliente passa à loja os mesmos bytes da referência que analisou. Abrir a solicitação não comprova instalação; o aplicativo não tem acesso geral ao host para inspecionar ou modificar as instalações. O comando alternativo copiado consulta novamente o endereço; confira os dados apresentados pelo Flatpak antes de confirmar.

Se o projeto não publica uma origem compatível, o demonstrador explica o requisito. Ele não transforma um código arbitrário do GitHub em pacote e não executa scripts remotos.

## Como um publicador anuncia sua origem

Na branch padrão do projeto, publique `.agp/distribution.json`:

```json
{
  "schema_version": 1,
  "flatpakref_url": "https://autor.github.io/projeto/Programa.flatpakref"
}
```

A referência e o repositório devem estar no Pages desse mesmo autor e projeto, em HTTPS, com chave pública incorporada. O `Name` continua sendo o identificador permanente do aplicativo, e `SuggestRemoteName` sugere o nome da origem.

Sem o descritor, o demonstrador procura exatamente um link `.flatpakref` na página inicial do Pages. Havendo várias referências, o publicador deve definir o descritor para evitar escolhas ambíguas.

Nesta versão, não são suportados projetos privados, domínios personalizados, downloads de Releases, origens adicionais de runtime diferentes da referência oficial do Flathub ou um repositório da página pessoal `autor.github.io` na raiz. Expanda esses casos somente com testes de fronteiras e revisão de confiança.

O commit consultado no GitHub identifica a consulta ao projeto. Não comprova qual código produziu o binário distribuído no Pages. Esse vínculo de procedência pertence ao futuro contrato de versão e à infraestrutura de publicação do mantenedor.

## Permissões e privacidade

Acesso à rede para consultas iniciadas pelo usuário, display e renderização. Sem `flatpak-spawn --host`, acesso geral ao sistema de arquivos ou credenciais do GitHub. O cliente não coleta tokens, não modifica repositórios GitHub e não envia telemetria. GitHub e GitHub Pages recebem as consultas normais de rede.

O leitor OpenPGP identifica uma chave primária v4/v6 segundo o RFC 9580. Não valida certificações, revogação ou identidade do mantenedor. A validação das assinaturas da distribuição é delegada ao Flatpak.

## Desenvolvimento e validação

```sh
python3 -m unittest discover -s tests -v
python3 -m agp
python3 -m agp --inspect https://github.com/ricardo-pompeu/bipe
sh scripts/build-flatpak.sh /tmp/agp-build /tmp/agp-repo
```

O comando de build precisa do Flatpak e do SDK/runtime GNOME 50 instalados. Ele não instala o pacote no host. `scripts/ui-smoke.py` usa dados temporários e simula a abertura da loja; não instala origens. Os testes de rede reais são feitos separadamente, por consulta somente leitura.
