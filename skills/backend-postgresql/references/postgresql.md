# PostgreSQL na prática

Identifique a versão do servidor (`SHOW server_version`), o papel da conexão (primário ou réplica), o esquema, o volume e o contrato da operação. Em uma consulta sobre SQL ou locks, comece diretamente no banco. Confirme o driver e o framework apenas quando o caminho da aplicação influenciar o resultado. Registre a garantia que será testada, por exemplo “duas reservas simultâneas da última unidade geram exatamente um débito confirmado”.

## Modelo, acesso e paginação

- Coloque a integridade compartilhada no banco. Escolha `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `CHECK` e `NOT NULL` pelos estados proibidos. Se os identificadores forem locais ao cliente, inclua o locatário nas chaves e relações correspondentes. Teste duas organizações com o mesmo identificador. Em colunas obrigatórias, associe `NOT NULL` a `CHECK` ou `UNIQUE` conforme a regra. Um `CHECK (valor > 0)` aceita resultado SQL desconhecido e, sozinho, permite nulo. Uma FK composta que exige organização e entidade deve exigir ambos os campos quando a relação for obrigatória. Avalie um índice no lado que referencia a FK para exclusões ou alterações da chave pai. [Restrições no PostgreSQL 18](https://www.postgresql.org/docs/18/ddl-constraints.html)
- Dinheiro pede moeda identificada, precisão e regra de arredondamento. Alinhe `numeric(p,s)` e `BigDecimal` ou unidades inteiras na escala definida pelo negócio. Para um vencimento civil, use `date` e `LocalDate`. Para um instante, use `timestamptz`. Guarde o identificador da zona separadamente quando a regra futura depender da hora local. Teste a passagem de dia no fuso do cliente. [Datas e horas](https://www.postgresql.org/docs/18/datatype-datetime.html)
- Preserve a camada de acesso que atende à operação. JPA/Hibernate serve ao ciclo de vida de entidades. Conte instruções e verifique N+1 com a cardinalidade real. Spring Data JDBC favorece agregados com persistência explícita. Inspecione o SQL gerado na atualização das coleções. Para projeções, lotes ou atualizações condicionais, considere SQL parametrizado. Meça round trips, linhas e bytes transferidos, além do tempo de cada consulta.
- **Teste de N+1.** Prepare primeiro dois e depois vinte pedidos com clientes distintos e dois itens por pedido. Em cada rodada abra um contexto de persistência novo, controle o cache de segundo nível, zere o contador do teste e chame o endpoint até serializar os itens. Conte as instruções da requisição inteira. Se a busca dos itens dispara uma vez por pedido, compare projeção ou segunda consulta em lote pelos IDs da página. Verifique IDs, quantidade, ordem, ausência de duplicações e limite de instruções previsto pelo plano escolhido. Um único join que multiplique linhas pode reduzir comandos e piorar o volume transferido.
- Liste pedidos de um cliente por `ORDER BY criado_em DESC, id DESC`, com ambos os campos não nulos. Na próxima página, filtre pelo mesmo cliente e por `(criado_em,id) < (?,?)` usando o último par devolvido. Considere um índice `(cliente_id, criado_em DESC, id DESC)` após analisar o plano. Inclua no teste três IDs com o mesmo instante e página de tamanho dois. Percorra até o fim e confira a sequência esperada sem omissões. Defina como tratar inserções e alterações durante a navegação. Uma exportação que exige o conjunto de um único instante precisa de uma estratégia de snapshot.
- Para grandes leituras no pgJDBC, use uma consulta por instrução, transação com autocommit desativado, resultado `TYPE_FORWARD_ONLY` e `fetchSize` positivo. Confira a versão do driver e o protocolo V3. Processe em lotes e feche resultado, instrução e transação antes de devolver a conexão. Confira memória e tempo da transação para o volume-alvo. [Leitura com cursor no pgJDBC](https://jdbc.postgresql.org/documentation/query/)

## Concorrência e idempotência

Para uma única linha, expresse a guarda e a escrita no mesmo comando. Para detectar perda de atualização, compare a versão esperada no `WHERE`. Para alterações em várias linhas, determine a ordem de bloqueio e se todas as linhas relevantes existem. Para invariantes sobre conjuntos variáveis, considere constraint apropriada ou `SERIALIZABLE` com retentativa. Separe conflito de negócio de falha transitória. [Isolamento](https://www.postgresql.org/docs/18/transaction-iso.html)

**Exercício com duas conexões independentes.** Em um banco de teste descartável e vazio, crie a tabela compartilhada e confirme a preparação antes de abrir A e B. Reserve o ambiente para esta rodada, sem outros escritores.

```sql
CREATE TABLE estoque_demo (
    sku text PRIMARY KEY,
    livre integer NOT NULL CHECK (livre >= 0)
);
INSERT INTO estoque_demo (sku, livre) VALUES ('A', 1);
```

1. Identifique A e B com `SELECT pg_backend_pid();` em cada conexão. Na sessão A, execute `BEGIN ISOLATION LEVEL READ COMMITTED;` e o comando abaixo. Mantenha a transação aberta.
2. Na B, inicie uma transação com o mesmo isolamento, configure, por exemplo, `SET LOCAL statement_timeout = '30s';` como prazo de interrupção do ensaio e envie o mesmo comando de forma assíncrona. Na conexão observadora, em autocommit, repita `SELECT pg_blocking_pids(<pid_B>);` substituindo o marcador pelo PID numérico. Só prossiga quando A constar no resultado. Use um prazo de teste e registre falha na barreira se expirar. Um atraso fixo não demonstra que B executou o comando.
3. Confirme A. B deve terminar sem linha retornada. Confirme B. Uma leitura independente deve encontrar zero unidades, e só A deve ter recebido uma linha de sucesso. Após encerrar ambas as transações, restaure uma unidade com `UPDATE estoque_demo SET livre = 1 WHERE sku = 'A';` em transação independente e confirme. Repita os passos 1 e 2, desta vez com `ROLLBACK` em A. B deve receber uma linha. Confirme B e releia zero unidades disponíveis. Em caso de falha, reverta as transações abertas. Ao concluir as duas rodadas, encerre as sessões e descarte o banco de teste ou remova somente a tabela criada no esquema de ensaio.

```sql
UPDATE estoque_demo
SET livre = livre - 1
WHERE sku = 'A' AND livre >= 1
RETURNING sku, livre;
```

O débito condicional protege o saldo. Para repetição do mesmo comando após perda da resposta HTTP, persista uma chave de idempotência com escopo apropriado, o vínculo com o conteúdo da requisição e o resultado no mesmo commit da alteração. Teste a mesma chave com conteúdo idêntico e divergente. Se houver evento, grave o registro de outbox na mesma transação. O destinatário deve tolerar publicação repetida.

Em `40001`, desfaça e repita toda a transação com nova leitura, inclusive a lógica que escolheu os valores. Em `40P01`, avalie repetição limitada e corrija a ordem de aquisição dos locks em fluxos recorrentes. Defina prazo total e número de tentativas. Se a conexão cair durante o commit, reconcilie pela chave na fonte autoritativa. Uma leitura ausente, especialmente em réplica atrasada ou enquanto o commit original ainda está em curso, deixa o resultado indeterminado. Havendo retentativa, reutilize a mesma chave sob unicidade durável, com decisão atômica de executar ou devolver o resultado. Rejeite conteúdo divergente. A janela de retenção da chave deve cobrir as repetições admitidas. Para efeito externo, verifique a chave e o estado no provedor. [Tratamento de falhas de serialização](https://www.postgresql.org/docs/18/mvcc-serialization-failure-handling.html)

## Investigação de latência e bloqueio

1. Identifique a consulta, a frequência, os parâmetros representativos e o tempo total na aplicação. Separe espera pelo pool, espera por lock, execução e transporte. Se disponível, consulte a janela e o horário de reset de `pg_stat_statements`. Proteja valores sensíveis nos exemplos. [Estatísticas de instruções](https://www.postgresql.org/docs/18/pgstatstatements.html)
2. Comece por `EXPLAIN`. Em base apropriada, use `EXPLAIN (ANALYZE, BUFFERS)` com dados representativos. Compare as linhas estimadas e reais por execução do nó. Em nós repetidos, `actual rows` e o tempo exibido são médias por loop. Para estimar as linhas totais processadas pelo nó, multiplique por `loops`. Examine buffers, leituras temporárias e ordenações em disco. Um bloco `shared read` pode ter sido atendido pelo cache do sistema operacional. Uma varredura sequencial pode ser eficiente em tabela pequena ou consulta que precisa da maioria das linhas. Investigue estatísticas e seletividade antes de acrescentar índice. Para DML, gatilhos ou funções com efeitos, use cópia isolada. A análise executa o SQL e um rollback pode preservar efeitos como avanço de sequências. [Leitura de planos](https://www.postgresql.org/docs/18/using-explain.html) · [EXPLAIN](https://www.postgresql.org/docs/18/sql-explain.html) · [Sequências](https://www.postgresql.org/docs/18/functions-sequence.html)
3. Em contenção, identifique o bloqueador, idade e dono da transação e caminho que a mantém aberta. Com as permissões disponíveis, use a consulta abaixo. Observe antes de intervir em sessões e transações. [Estatísticas](https://www.postgresql.org/docs/18/monitoring-stats.html) · [Identificação dos bloqueadores](https://www.postgresql.org/docs/18/functions-info.html)

```sql
SELECT espera.pid AS pid_em_espera, espera.wait_event,
       bloqueio.pid AS pid_bloqueador, origem.application_name,
       origem.usename, origem.state, origem.xact_start
FROM pg_stat_activity AS espera
CROSS JOIN LATERAL unnest(pg_blocking_pids(espera.pid)) AS bloqueio(pid)
LEFT JOIN pg_stat_activity AS origem ON origem.pid = bloqueio.pid
WHERE espera.wait_event_type = 'Lock'
ORDER BY origem.xact_start NULLS LAST, espera.pid;
```

Cada linha é uma relação de espera na amostra. Siga a cadeia se o bloqueador também estiver esperando. Um bloqueador pode estar à frente na fila, e o PID 0 representa transação preparada. Permissões podem ocultar dados do titular. Uma amostra vazia pede correlação com a janela do incidente.

4. Some os máximos dos pools conectados diretamente ao servidor, incluindo instâncias, workers e versões coexistentes durante o deploy. Quando houver pooler intermediário, calcule separadamente conexões de clientes e sessões servidor por destino e configuração. Reserve capacidade para manutenção, migrações e administração. Meça espera, conexões ativas e saturação de CPU/I/O. Transações longas podem prejudicar a limpeza de versões antigas. Compare por tabela `n_dead_tup` (estimativa), `last_autovacuum`, `last_autoanalyze`, taxa de alterações e duração dos ciclos. Procure snapshots antigos e a idade de congelamento antes de ajustar o limiar ou a capacidade de vacuum por tabela. Reavalie o acúmulo e a latência sob a mesma carga. [Manutenção rotineira](https://www.postgresql.org/docs/18/routine-vacuuming.html)

**Incidente de referência.** O p99 da reserva sobe com CPU estável e espera do pool crescente. Se a consulta de espera apontar a mesma transação longa em vários pedidos, investigue onde o titular conserva o lock. Se o SQL começa tarde e não há espera por lock em amostras durante o pico, meça aquisição e ocupação das conexões no serviço. Se a execução em si cresce com os parâmetros problemáticos, confronte plano, buffers e distribuição. Mude uma variável por vez e repita a carga com a mesma concentração por SKU.

## Migração com duas versões em produção

Considere uma migração em que pedidos antigos precisam receber um campo de origem que passará a ser obrigatório. Combine o significado das linhas antigas com o negócio. Identifique todos os escritores e leitores, incluindo jobs e integrações.

1. Adicione a coluna aceitando nulos. Viabilize leitura mista e defina quem garante o preenchimento em cada versão. Um default correto cobre escritas que omitem a coluna. Teste separadamente o cliente que envia nulo explícito.
2. Preencha o histórico em lotes pequenos e retomáveis com predicado `origem IS NULL`, confirmando cada lote. Use valor sustentado pelas regras do domínio. Intercale escritas das versões antiga e nova. Meça duração, espera e atraso de réplica.
3. Quando os escritores forem compatíveis, instale `CHECK (origem IS NOT NULL) NOT VALID`. A restrição já vale para novas inserções e atualizações. Para uma atualização de outro campo em linha antiga ainda nula, faça o escritor compatível preencher a origem na mesma escrita ou drene essas linhas antes de instalar a guarda. Após instalar a guarda, procure novamente linhas com `origem IS NULL` e drene as pendências antes de validar em transação separada. Um escritor antigo que envia NULL explícito ainda precisa de tratamento compatível. No PostgreSQL 18, um `CHECK` válido que prova a condição pode evitar nova varredura para `SET NOT NULL`. Mantenha esse `CHECK` ao executar `SET NOT NULL` e retire a restrição redundante em outro comando. Adicionar o `CHECK` nesse exemplo precisa de `ACCESS EXCLUSIVE`. Validar usa `SHARE UPDATE EXCLUSIVE`. Separe as transações para liberar o lock mais forte antes da varredura. Em implantação, defina `lock_timeout` por etapa, registre tempo até adquirir o lock e ensaie a reversão com o escritor antigo. [ALTER TABLE](https://www.postgresql.org/docs/18/sql-altertable.html)
4. Se a mudança envolver `CREATE INDEX CONCURRENTLY`, configure essa etapa fora de bloco transacional e verifique se um índice inválido sobreviveu a uma falha antes de retomar. Confira definição e validade do índice pelo catálogo. [Construção concorrente de índices](https://www.postgresql.org/docs/18/sql-createindex.html)

## Fila local, operação e recuperação

- Para jobs recuperáveis, considere tabela com estado, tentativas, instante de nova tentativa e identificador do titular. `FOR UPDATE SKIP LOCKED` pode distribuir lotes entre workers. Confirme a reivindicação em transação curta e modele recuperação de um titular que caiu e idempotência do efeito. A visão parcial de `SKIP LOCKED` serve a essa disputa por trabalho. Quando surgirem assinantes independentes ou reconstrução a partir de histórico, dimensione retenção e compare a fila existente com Kafka. [Bloqueios na seleção](https://www.postgresql.org/docs/18/sql-select.html)
- Separe permissões de execução, migração e recuperação. Estabeleça perda máxima de dados (RPO) e prazo máximo para retomar (RTO). Para PITR físico, valide uma cópia-base apropriada concluída antes do alvo e a sequência contínua de WAL exigida desde o início dessa cópia até o ponto desejado. Uma exportação lógica com `pg_dump` tem outro processo de restauração. Inclua configurações, chaves e credenciais necessárias ao retorno do serviço no plano operacional. Em serviço gerenciado, confirme janela de retenção e procedimento oferecido. [Arquivamento contínuo e PITR](https://www.postgresql.org/docs/18/continuous-archiving.html)
- Ensaie em destino isolado. Crie duas marcas em transações distintas e escolha um ponto de restauração entre os commits. Para PostgreSQL autogerido com arquivamento, um ponto nomeado com `pg_create_restore_point` entre o commit A e o início de B permite exercitar `recovery_target_name`. Use nome único, arquive WAL suficiente e confira a linha do tempo escolhida. Em alvo temporal use instante com fuso e confirme o critério inclusivo ou exclusivo. Após restaurar, verifique presença e ausência respectivas, uma invariante da aplicação e a primeira leitura real com credenciais de execução. Cronometre o processo completo e registre o último commit comprovadamente recuperado. Se houver Kafka, Redis ou pagamentos externos, reconcilie o estado desses sistemas com o banco no ponto recuperado antes de retomar os workers. [Alvos de recuperação](https://www.postgresql.org/docs/18/runtime-config-wal.html#RUNTIME-CONFIG-WAL-RECOVERY-TARGET)
