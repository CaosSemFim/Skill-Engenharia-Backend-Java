# Backend com Java/Spring, PostgreSQL, Redis e Kafka

No Claude, abra **Plugins → Enviar um plugin**, selecione o ZIP inteiro e clique em **Fazer upload**. Em uma conversa, digite `/` para encontrar as quatro especialidades pelo nome.

Para usar as especialidades individualmente em outro cliente compatível, extraia o ZIP e registre as pastas desejadas de `skills/`. Mantenha a pasta `references/` de cada uma no lugar. Os exercícios ficam em `avaliacao/` na raiz do plugin.

| Você quer… | Ponto de entrada | Exemplo de pedido |
|---|---|---|
| Corrigir uma API, biblioteca, job ou investigar uma falha entre camadas | [Backend Java e Spring](skills/backend-java-spring/SKILL.md) | “O cliente repetiu o POST após um timeout e o pedido foi duplicado. Corrija e demonstre o efeito no banco.” |
| Trabalhar só com o banco | [PostgreSQL](skills/backend-postgresql/SKILL.md) | “Duas sessões disputam a última unidade. Como identificar o bloqueador e provar o saldo?” |
| Avaliar ou usar Redis | [Redis](skills/backend-redis/SKILL.md) | “O catálogo tolera 30 s de atraso e quatro réplicas repetem consultas. Compare as alternativas.” |
| Avaliar ou usar Kafka | [Apache Kafka](skills/backend-kafka/SKILL.md) | “Três consumidores precisam reproduzir sete dias de eventos sem interferir um no outro.” |

**Em um cliente com descoberta de skills**, faça o pedido em linguagem natural ou selecione a especialidade pelo nome no catálogo. Quando a hipótese justificar outra área, o agente consulta sua entrada. O [guia de integração](skills/backend-java-spring/references/integracao.md) cobre a fronteira entre commit, publicação, projeção e resposta da API.

**Em um chat que aceita somente texto**, envie o conteúdo de `SKILL.md` da área relevante e dos guias locais indicados, junto com seu pedido e os arquivos de projeto necessários. Para uma investigação mista, acrescente as especialidades envolvidas. Uma LLM pode percorrer essas etapas sozinha. Quando houver agentes disponíveis e verificações independentes, o responsável integra e valida as contribuições.

## Repetir as verificações

Rode os comandos a partir da raiz extraída. O primeiro verifica a estrutura. O segundo acrescenta quatro exercícios em Python, o exemplo Java e a cota em Lua. As opções podem ser usadas individualmente. No Windows, use o lançador Python disponível na sua instalação, por exemplo `py -3`.

```sh
python3 avaliacao/verificar.py
python3 avaliacao/verificar.py --ensaios --java --lua
```

| Opção | Requisitos | O que exercita |
|---|---|---|
| Sem opções | Python 3.9+ | Nomes, descrições, guias acessíveis pela entrada e links locais dentro de cada especialidade |
| `--ensaios` | Python 3.10+, SQLite 3.35+ incluído no Python, possibilidade de abrir um servidor em loopback e iniciar processos locais | POST concorrente com resposta perdida, crédito reentregue, preenchimento tardio do cache, exclusão seguida de escrita antiga e lacuna entre snapshot e replay |
| `--java` | JDK 17+ com lançamento de arquivo-fonte | Virada de data por fuso e três alterações intencionalmente incorretas |
| `--lua` | Lua 5.3/5.4 ou texlua compatível | Cota por organização com expiração e comandos Redis simulados |

Há também um [ensaio de migração PostgreSQL](avaliacao/postgres-migracao.sql). Em um banco de integração com PostgreSQL 18 e `psql`, configure a conexão conforme o ambiente e execute `psql -X -v ON_ERROR_STOP=1 -f avaliacao/postgres-migracao.sql`. O guia de cada área traz os roteiros que dependem do produto real, como contenção entre sessões, falha do consumidor Spring Kafka e recuperação de pendências de Streams.

Para avaliar decisões da LLM, envie um dos [pedidos](avaliacao/pedidos.md) em um contexto novo. Entregue a [rubrica](avaliacao/rubrica.md) apenas ao avaliador. Os [resultados desta edição](avaliacao/resultados.md) identificam o ambiente, as observações e os testes que ainda dependem de infraestrutura.

[Especificação Agent Skills](https://agentskills.io/specification) · [Descoberta e ativação](https://agentskills.io/client-implementation/adding-skills-support)
