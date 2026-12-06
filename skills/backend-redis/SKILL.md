---
name: backend-redis
description: Avaliar, implementar e diagnosticar Redis em cache, sessão, cota distribuída, Streams ou coordenação. Usar para leituras repetidas entre réplicas, dados antigos após escrita, chaves expulsas, tempestade de consultas, limites por organização, failover ou reconstrução de cache, com ou sem aplicação Java.
---

# Redis

Defina a autoridade do dado, o papel do Redis e o custo de perder ou atrasar uma escrita. Abra o [guia de Redis](references/redis.md) ao avaliar a adoção ou alterar uma integração existente. Identifique versão, topologia, cliente, escopo de chaves e política de memória. Registre o que fazer quando a fonte e o cache estiverem lentos ao mesmo tempo. Se pediram implementação, exercite o caminho real de leitura ou de escrita e separe o efeito observado do comportamento ainda inferido.

| Pedido | Primeira decisão | Prova |
|---|---|---|
| “Este relatório precisa de cache?” | Comparar SQL, frequência de reutilização e cache local com o custo de um cache compartilhado. | Latência e carga antes/depois, inclusive com o cache frio. |
| “A API exibe a versão antiga” | Fixar tolerância desde o commit e ponto em que o cliente observa a resposta. | Pausar o leitor antigo, confirmar uma atualização, expulsar a chave e liberar o leitor. |
| “Cada organização pode fazer dez tentativas” | Definir janela, rajada, fonte do contador e conduta em timeout, pressão de memória e failover. | Concorrência entre réplicas, isolamento entre organizações e teste de perda do contador. |

Ao escolher Redis, implemente o menor caminho que cumpra o contrato e verifique queda, recuperação e impacto sobre a fonte. Quando a alternativa existente cumprir a meta, registre a medida que sustentou a escolha. Em caso com PostgreSQL ou Kafka, procure `backend-postgresql` ou `backend-kafka` no catálogo, conforme o trecho envolvido. Para uma projeção, teste conteúdo e versão diretamente no Redis e identifique a origem da resposta na API.

**Primeiro uso.** Identifique o serviço implantável, a evidência de ausência anterior e a primeira operação que exercitou um efeito de negócio real. Registre o ambiente. Uma conexão de teste é protótipo. Histórico indisponível permite afirmar apenas o primeiro uso observado no fluxo. Novo endpoint e promoção a produção são extensão e promoção. Só após primeira integração verificada e indício em outro ponto, ofereça uma investigação específica de leitura. Execute-a diretamente se esse levantamento já estiver autorizado. Se Redis e Kafka estrearem juntos, faça uma única proposta.

Para cada fluxo adicional investigado, registre serviço e ponto do código, evidência, garantia exigida, alternativa existente, custo, risco, medição decisiva e a conclusão: manter, reutilizar, medir ou adotar.
