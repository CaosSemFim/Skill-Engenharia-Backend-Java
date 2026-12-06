---
name: backend-postgresql
description: Modelar dados e investigar PostgreSQL, com ou sem Java. Usar para SQL lento, planos, N+1, índices, locks no banco, reserva da última unidade, conexões esgotadas, pool, autovacuum, migração com versões coexistentes, backup e recuperação no tempo.
---

# PostgreSQL

Confirme versão do servidor, esquema, permissões, ambiente, papel de primário ou réplica e consulta ou escrita do caso. Abra o [guia de PostgreSQL](references/postgresql.md) na seção aplicável. Um pedido de locks ou SQL pode ser resolvido diretamente aqui.

| Sintoma ou requisito | Primeira investigação | Observação que decide |
|---|---|---|
| Consulta lenta | Localizar SQL, parâmetros representativos, frequência e plano estimado antes da medição real. | Linhas, loops, buffers e espera por execução, lock ou conexão. |
| Reserva duplicada | Escrever a invariante e extrair as transações concorrentes. | Duas conexões disputam a última unidade, com exatamente um débito confirmado. |
| Migração sem parar escritores | Verificar as duas versões, incluindo leitores, jobs e NULL explícito. | Escrita antiga durante backfill e retomada de lote interrompido. |
| Recuperar até um instante | Conferir cópia-base, WAL e alvo no ambiente autorizado. | Duas marcas em lados opostos do alvo e leitura da regra de negócio no banco restaurado. |

Faça a mudança por migração e pela camada de acesso já adotadas. Para uma consulta sobre configuração ou desenho, dê a decisão sustentada pelos dados disponíveis. Para correção ou implementação, comprove o efeito com o menor teste capaz de revelar o erro. Quando houver dados insuficientes, solicite somente o plano, a versão ou a medição que alteraria a conclusão.

Para espera pelo pool no serviço Java, procure `backend-java-spring` no catálogo. Se a consulta otimizada ainda for repetida entre réplicas e houver tolerância de frescor, consulte `backend-redis`. Para assinantes que exigem replay fora da capacidade da fila atual, consulte `backend-kafka`. Em uma migração crítica, a análise do DDL e a verificação independente dos locks podem ocorrer em paralelo.
