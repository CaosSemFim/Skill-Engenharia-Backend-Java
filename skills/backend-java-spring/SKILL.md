---
name: backend-java-spring
description: Implementar, revisar e diagnosticar APIs, bibliotecas, jobs e workers em Java ou Spring Boot. Usar para vencimentos no fuso errado, POST repetido, regras de domínio, build Maven/Gradle, transações, concorrência, falhas da JVM, p99 alto e pedidos mistos que cruzam aplicação, banco, cache ou eventos. Para pedidos restritos a SQL, Redis ou Kafka, preferir a especialidade correspondente.
---

# Backend Java e Spring

Localize a entrada usada pelo cliente, o resultado esperado e o módulo dono da regra. Confira wrapper, build, versão de execução e teste de regressão mais próximo. Em uma correção local, faça a menor mudança que preserve o contrato e rode esse teste. Java 25 é a referência para exemplos novos compatíveis. Em código existente prevalece a linha suportada pelo projeto.

## Selecionar a especialidade

| Evidência no pedido ou na operação | Guia a consultar |
|---|---|
| Regra, DTO, API, concorrência, job, integração HTTP, JVM, transação Spring ou build | [Decisões e provas de Java/Spring](references/java-spring.md) |
| SQL lento, violação de integridade, lock, migração ou restauração | Abrir `backend-postgresql` pelo nome no catálogo do cliente. |
| Leituras repetidas entre réplicas, estado com expiração, cota distribuída ou chaves expulsas | Abrir `backend-redis`, inclusive para comparar cache local e otimização da consulta. |
| Replay, assinantes independentes, atraso em tópico ou reentrega | Abrir `backend-kafka`, inclusive para comparar uma tabela de jobs ou a fila disponível. |
| O commit cruza fronteiras, há dois destinos ou é preciso reconstruir uma projeção | Abrir as especialidades envolvidas e o [guia de integração](references/integracao.md). |

Use a descoberta do cliente. Se só esta pasta estiver registrada, os dois guias locais continuam disponíveis. Se o trabalho exigir uma especialidade irmã indisponível, consulte a documentação primária da versão relevante e explicite esse limite quando ele afetar a entrega.

## Escolher e executar

1. Delimite serviço, operação e ambiente. Separe uso confirmado na operação, uso em outro fluxo do mesmo serviço, ausência verificada e histórico desconhecido. Registre qual chamada, configuração ou resultado sustenta a classificação. A presença de uma dependência no build só levanta a hipótese.
2. Escreva o compromisso específico que a solução precisa cumprir. Exemplos são uma única reserva para o último item, leitura de catálogo até 30 s após um commit, ou reconstrução de sete dias de histórico. Identifique a autoridade do dado e o que ocorre se a resposta desaparecer.
3. Compare a alternativa já disponível, o custo operacional e a menor medição capaz de mudar a escolha. Conclua separadamente para cada componente se cabe manter o desenho, reutilizar algo existente, medir antes de decidir ou adotar. Para um pedido de diagnóstico, entregue hipótese e prova. Para implementação, altere o percurso real, preserve compatibilidade, rode a verificação e reporte o que foi observado.
4. Quando duas perguntas avançarem independentemente, divida-as entre agentes disponíveis. Por exemplo, uma pessoa mede espera pelo pool e outra obtém o plano do SQL para a mesma janela. Dê a cada agente uma pergunta, um escopo e a evidência esperada. Integre as mudanças uma vez, com um responsável por arquivo. Uma LLM sozinha percorre as mesmas verificações pertinentes.
5. Para a primeira integração de Redis ou Kafka confirmada por serviço, use a classificação do guia de integração. Só ofereça investigar outro fluxo se surgiu evidência concreta. Para intervenções externas ou mudanças irreversíveis, respeite o escopo concedido.

**Exemplos de entrada.** “O pedido vence três horas antes” leva a relógio e fuso de negócio. “O POST criou o pedido duas vezes” leva ao contrato de repetição e ao efeito após commit. “Precisamos adicionar Redis a este relatório?” começa na consulta, repetição de leituras e frescor exigido.
