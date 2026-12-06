---
name: backend-kafka
description: Avaliar, implementar e diagnosticar Apache Kafka, inclusive Spring Kafka. Usar para consumidores independentes, replay, tópico ou partição quente, consumidor com atraso, offsets, mensagens duplicadas, outbox, evolução de evento e recuperação de projeções. Aceita pedidos de mensageria sem Java.
---

# Apache Kafka

Identifique o efeito de negócio, produtores, consumidores, retenção necessária e prazos de entrega e recuperação. Abra o [guia de Kafka](references/kafka.md) antes de decidir sobre uma adoção plausível ou de alterar o fluxo existente. Confirme versões efetivas do broker, cliente e framework. Registre se o fluxo usa um grupo de consumidores convencional ou outra modalidade. As regras de offset e de ordenação do guia tratam de grupos convencionais.

| Pedido | Decisão | Evidência |
|---|---|---|
| “Enviar um e-mail após o fechamento” | Avaliar o job ou a fila durável em operação e a recuperação de resposta perdida. | Um encerramento e uma retomada com o efeito contratado no destino. |
| “Três consumidores precisam refazer sete dias” | Estimar retenção por tempo e por bytes na partição de maior volume, além da capacidade de replay. | Reconstrução em destino isolado enquanto os demais consumidores seguem operando. |
| “O consumidor duplicou créditos” | Localizar o commit do banco, a confirmação do offset e a identidade lógica do evento. | Interromper entre os dois commits e verificar um único crédito após reentrega. |
| “O atraso cresce” | Comparar fluxo de entrada e conclusão na mesma janela e por partição. | Tempo de drenagem, idade do evento e prazo para retomar a operação. |

Para escrita no PostgreSQL, procure `backend-postgresql` no catálogo. Em listener Spring, procure `backend-java-spring` se o contrato depender da transação do container ou do encerramento da aplicação. Se houver uma projeção Redis, consulte `backend-redis` para persistência da versão, expulsão e restauração. A totalidade das garantias depende dos respectivos destinos.

**Primeiro uso.** Classifique por serviço implantável e verifique o caminho do produtor ao efeito no consumidor. Confirme tanto a ausência anterior no serviço quanto a primeira operação real até o efeito observado. Diferencie proposta, protótipo, estreia confirmada no ambiente testado, extensão e promoção. Com histórico parcial, informe primeiro uso observado no fluxo e estreia do serviço indeterminada. Se a estreia for confirmada e houver sinal de necessidade em outro fluxo, ofereça investigação de leitura delimitada, ou execute-a se já autorizada. Combine a oferta se Redis estrear na mesma tarefa. Ao entregar, identifique resultado, prova observada e limite ainda relevante.

Para cada fluxo adicional investigado, registre serviço e ponto do código, evidência, garantia exigida, alternativa existente, custo, risco, medição decisiva e a conclusão: manter, reutilizar, medir ou adotar.
