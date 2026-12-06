# Resultados da revisão de 6 de dezembro de 2026

Os resultados abaixo foram observados na revisão da edição portátil original de 23 arquivos. O plugin para Claude reúne as mesmas quatro especialidades em `skills/`. Os cenários restantes em [pedidos.md](pedidos.md) servem para repetir ou ampliar a avaliação.

## Ensaios locais

| Ensaio | O que aconteceu | O que a execução cobre |
|---|---|---|
| Vencimento no fuso da organização | No OpenJDK 21.0.13.1, a regra acertou os dois lados da meia-noite em São Paulo e o caso em UTC. O verificador rejeitou três variações que ignoravam a zona, fixavam uma zona ou antecipavam o vencimento. | Código Java de domínio e lançamento de arquivo-fonte. A compatibilidade com cada aplicação continua dependente do build, dos consumidores e da JVM de implantação. |
| Comando HTTP repetido | Num servidor local, a segunda requisição observou SQLITE_BUSY enquanto a primeira mantinha o lock. A primeira perdeu a resposta após o commit. A segunda requisição simultânea e a repetição posterior recuperaram a mesma reserva (200). Outra quantidade com a mesma chave recebeu 409. Outra organização obteve uma reserva própria (201). A leitura independente encontrou uma reserva e saldo 7 em cada organização, a partir de 10. | HTTP em loopback, barreiras entre requisições e commits reais em SQLite 3.53.1, com Python 3.12.16. A serialização dos escritores no SQLite, o roteamento e as identidades de teste são específicos deste exercício. |
| Crédito entregue novamente | A interrupção real do processo antes do commit deixou saldo e marcador em zero. A interrupção após o commit deixou saldo 100 e um marcador. Após a nova entrega, ambos os cenários terminaram com saldo 100, um marcador e a posição modelada passando de 9 para 10. | Transação real em arquivo SQLite, consulta independente e encerramento de subprocesso. A posição do grupo é simulada em Python. O guia de Kafka descreve a repetição com broker, listener Spring e banco reais. |
| Frescor de 30 s | O leitor obteve v1 em t=0, houve commit em t=2 e o leitor voltou em t=40. Em oito combinações de invalidação, expulsão e exclusão, renovar o prazo no preenchimento fez a leitura servir v1 em t=41. Preservar o prazo original conduziu à fonte e devolveu v2 ou ausência. | Modelo Python de relógio controlado. O atraso de 39 s excede o contrato. Atraso de réplica, trânsito, TTL real e clock skew precisam de medição na implantação. |
| Cota por organização | Em Lua 5.3 via texlua, dez de vinte tentativas foram admitidas na primeira janela. O teste conferiu cota independente da segunda organização, prazo original, nova janela, TTL inválido e admissão adicional após perda do contador. | Trecho Lua da skill com respostas dos comandos Redis simuladas. O servidor, a pressão real de memória e o failover exigem teste no Redis. |
| Snapshot e replay | O snapshot incluía os registros até 6. Retomar em 8 perdeu o item do registro 7, embora a consulta com fallback pudesse devolver v1. A retomada em 7 preservou o item antigo, recuperou o novo e aplicou a exclusão. | Contraexemplo Python com uma partição e comparação direta de estado. A associação entre snapshot real, posição de origem e offsets do conector é específica da implantação. |

## Portabilidade do pacote

O ZIP foi extraído em uma pasta vazia. Os 23 arquivos coincidiram com os revisados. Cada uma das quatro especialidades foi aberta separadamente, com leitura dos metadados YAML, conferência dos links locais e do guia acessível pela entrada. Os testes locais foram repetidos a partir da cópia extraída.

## Decisões em contexto novo

- **Seleção da especialidade.** Um agente recebeu seis pedidos e consultou apenas nomes e descrições. Selecionou Java para vencimento, PostgreSQL para locks, Redis para expulsão e Kafka para atraso por partição. No caso misto, escolheu Java com apoio de Kafka e Redis. No pedido exclusivamente de CSS, não acionou especialidade do pacote. Isto exercita escolha por catálogo textual. O carregamento automático precisa ser observado depois do registro no cliente escolhido.
- **Comparação com e sem o pacote.** Dois agentes em contextos novos receberam o mesmo caso de reconstrução (pedido 16), sem rubrica. Ambos distinguiram os contratos de cache e de cópia completa, calcularam quatro horas para alcançar o tráfego vivo e condicionaram a meta por partição à distribuição observada. O agente guiado explicitou a inspeção do Redis antes de o fallback repovoar a chave. O agente sem os guias distinguiu ainda o prazo para concluir um lote fixo do prazo para alcançar o tráfego vivo. Uma comparação em um caso não mede ganho geral.
- **Adoção, migração e custo.** Outro agente consultou os guias sem ver a rubrica. Para leituras pouco repetidas, começou pelo plano SQL; para quatro réplicas com leituras repetidas, condicionou o cache à capacidade de fallback e à prova de frescor. Classificou PING, histórico parcial, primeira adoção comprovada e promoção. Comparou tabela de jobs com histórico independente por consumidor e identificou que o escritor que envia NULL exige compatibilidade antes de instalar a guarda da migração. São decisões sobre dados de exemplo.

## Ajustes motivados pelas verificações

| Problema identificado | Mudança e verificação |
|---|---|
| O primeiro ensaio HTTP admitia que B sinalizasse sua chegada antes de disputar a escrita com A. Isso comprovava sobreposição de requisições, mas deixava o momento da disputa indefinido. | B passou a tentar escrever com espera zero. O coordenador só libera A após observar SQLITE_BUSY em B. Três execuções independentes reproduziram a contenção e o saldo correto em ambas as organizações. |
| O cenário de replay devolvia o valor esperado pela API mesmo quando faltava um item na projeção. | Acrescentamos um exemplo executável que compara a projeção diretamente no mesmo corte. Ele reproduziu o falso positivo com o offset 8 e a recuperação com o offset 7. |
| Uma autorização de preenchimento obtida antes de uma exclusão ainda permitia recriar o valor antigo com uma escrita tardia. | O guia especifica a comparação e a atualização atômicas no destino. No modelo, o SET tardio recriou v2 após a exclusão v3. A operação condicionada à marca persistente rejeitou v2 e preservou a ausência. |
| Na comparação dos pareceres, o prazo de recuperação comportava duas leituras: finalizar um lote de posição fixa ou alcançar o tráfego que continua chegando. | O guia Kafka passou a dar as duas contas e a condicionar a conclusão à meta acordada e à capacidade da partição limitante. |

Em cópias descartáveis, o revisor independente introduziu três defeitos. O teste HTTP detectou a aceitação de conteúdo divergente para a mesma chave. O teste de reentrega detectou saldo 200 com um só marcador ao ignorar a deduplicação. O teste de frescor detectou a renovação indevida do prazo do dado antigo.

## Reprodução e cobertura pendente

Use o [guia de uso](../USO.md) para repetir as verificações. Os ensaios locais usam somente dados criados pelo próprio exercício. Nesta revisão não houve execução de aplicação Spring Boot, PostgreSQL servidor, Redis servidor ou cluster Kafka. A migração em [PostgreSQL](postgres-migracao.sql), o PITR, a perda de um primário Redis, as pendências em Streams e a falha do listener perante o broker têm roteiros com condições e resultados esperados. Latência em produção, RPO, RTO e ativação automática precisam de observação no ambiente correspondente.
