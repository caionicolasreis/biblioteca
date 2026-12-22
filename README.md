# Biblioteca do Mago

A gestão de minhas leituras era originalmente feita pelo Obsidian com suas Bases. Eu poderia analisar meus dados vibecodando um dashboard com Dataviewjs e Charts que me entregue cada informação, mas preferi criar minha própria ferramenta. É mais divertido; e útil para minhas ambições.

Mesmo que eu tenha acesso a ferramentas como SQL, preferi utilizar somente Python e arquivos JSON puramente pelo aprendizado e esporte.

A Biblioteca do Mago pretende ser um sistema *primariamente* para agentes de IA que permite inserção, modificação e remoção de leituras e análise de dados de forma estruturada e organizada. Assim, minimizando erros e consumo de tokens de agentes por meio da *mecanização* de parte de seu trabalho.

## Estrutura

A Bilbioteca é uma ferramenta que manipula dados JSON para armazenar informações de leitura. 

Ela permite inserção, leitura, pesquisa e remoção de dados. Esses dados podem ser importados ou exportados ao simplesmente compartilhar o arquivo `dados.json`.

## Planos

Desejo um sistema que me permita tirar uma foto de um livro e enviar para meu agente para que ele cadastre no sistema; e voilá! Um livro já com seu nome, autor e outros dados já cadastrados de maneira estruturada e organizada.

A análise desses dados será préviamente digerida para auxiliar o Agente na interpretação, como:

- Padrões de leitura
- Gêneros preferidos
- Tendências de leitura
- Velocidade de leitura
- Entre outros

Dessa forma, o agente pode compreender como eu leio e penso, tendo mais capacidade de me auxiliar.

Conforme o núcleo do projeto se desenvolver, os dados das entradas se tornarão mais amplos e adequados para diversos tipos de leitura além de livros.

Inicialmente não planejo construir um front-end, embora não descarte a possibilidade.

## Meu uso de LLMs e agentes

Inicialmente, minha intenção era aprender Python profundamente com projetos diversos. Todavia, meus planos se beneficiam mais de conhecer os fundamentos de programação e de manter meu conhecimento em um nível mais alto de abstração, pensando em estruturas, organização e sistemas. Por isso, a biblioteca, agora, é desenvolvida com agentes e não apenas os tendo como tutores para meu estudo.