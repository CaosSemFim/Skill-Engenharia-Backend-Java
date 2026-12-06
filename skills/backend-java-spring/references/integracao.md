# Integração entre banco, cache e eventos

Use o fluxo abaixo quando a operação atravessar fronteiras de transação ou precisar recompor uma projeção. Para uma tarefa restrita a uma tecnologia, siga o guia dessa especialidade.

## Escolher o contrato por operação

| Operação ilustrativa | Garantia do negócio | Desenho e observação decisiva |
|---|---|---|
| Reservar a última unidade de estoque | Duas requisições concorrentes só podem conceder uma reserva | Aplicar a condição e a atualização na mesma operação atômica no banco autoritativo. Testar com duas conexões e conferir reservas e saldo após commit. |
| Consultar o catálogo | A versão anterior pode ser exibida por até 30 s após o commit durante o regime operacional contratado | Medir idade/versão e definir a resposta ao esgotar esse prazo. Se a atualização atrasar, usar a fonte com carga limitada ou retornar a indisponibilidade acordada. Expulsar uma chave remove também metadados guardados nela. |
| Distribuir alterações para projeções independentes | Após commit, cada alteração deve poder ser publicada, reaplicada e atribuída ao pedido de origem | Registrar alteração de negócio e linha de outbox na mesma transação. Confirmar publicação antes de marcar a linha como entregue. Se o relay cair nessa janela, a reentrega deve produzir o resultado contratado em cada destino. |

Separe a chave idempotente do comando, a identidade estável da ocorrência do evento, a versão de negócio da entidade e a versão do esquema. Exemplos de escopo são organização + operação + chave para o comando e consumidor + identificador do evento para deduplicação. Vincule comandos repetidos ao conteúdo normalizado acordado. Teste mesma chave com conteúdo diferente e chaves iguais de duas organizações. Se os efeitos do consumidor estiverem no banco, grave sua marca de deduplicação e os efeitos na mesma transação. Para cobrança externa, propague uma chave aceita pelo provedor e reconcilie resposta perdida antes de uma nova tentativa. Defina por quanto tempo essas identidades precisam sobreviver ao replay.

## Localizar uma falha entre dois commits

Registre a posição de transporte separadamente das identidades de negócio. Em Kafka ela compreende tópico, partição e offset dentro desse tópico no cluster observado. O offset confirmado pelo grupo indica a próxima posição de leitura. Para uma republicação, o mesmo evento pode ocupar outra posição. Um identificador de correlação pode atravessar serviços e agrupar vários eventos na mesma requisição.

| Falha introduzida | Recuperação esperada | Observação decisiva |
|---|---|---|
| API perde a conexão depois do commit SQL e antes da resposta | Repetir com a mesma chave. Recuperar o resultado associado ao comando original. | Mesmo resultado contratado e uma única reserva/linha de outbox para esse fato, observadas no banco. |
| Relay cai após confirmação definitiva da publicação e antes de registrar o progresso | Reenviar com o mesmo ID lógico. Em produtor transacional, usar a confirmação do commit Kafka como marco. | Evento visível ao consumidor previsto e um único efeito, mesmo havendo várias publicações. |
| Consumidor persiste o efeito e cai antes de avançar a posição do grupo | Reentregar, reconhecer a marca persistida na mesma transação do efeito e só então avançar. | Duas tentativas no grupo, um lançamento e progresso além do registro. |
| Invalidação atrasa ou falha após commit na autoridade | Aplicar a política de frescor e limitar simultaneamente a carga transferida ao banco. | Instante e versão na leitura pública, acertos, consultas à fonte e erros durante a falha. |

Em Spring Kafka, sincronizar dois gerenciadores transacionais define uma ordem de commits. Se o segundo falhar após o primeiro ter confirmado, o primeiro efeito persiste. Para publicação obrigatória use uma intenção durável, como a outbox, e um processo de recuperação. Em relays paralelos, defina como manter a ordem por agregado quando o consumidor exige deltas sequenciais. Um contador SQL atribuído na inserção pode sair em ordem diferente da confirmação das transações. Antes de adotar um cursor baseado em `MAX(id)`, simule a transação de ID menor ainda aberta quando a de ID maior confirma e o leitor avança.

## Provar reentrega e frescor

1. Faça a gravação pela API real e observe o commit por uma conexão independente. Use barreiras do teste para posicionar a falha entre dois passos e impor um tempo máximo de espera.
2. Interrompa o relay após a publicação confirmada e antes de atualizar a outbox. Após o reinício, confira identificador estável, número de ocorrências no transporte e quantidade de efeitos no destino.
3. Interrompa o consumidor após o efeito e antes do commit do offset. Comprove reentrega e progresso do grupo após o reinício. Confira diretamente o estado da projeção e a origem usada pela resposta HTTP. A resposta da API sozinha pode mascarar uma projeção vazia quando há fallback ao banco.
4. Pause o preenchimento de cache com v1. Confirme v2 ou a exclusão no banco, invalide, expulse a chave e solte v1. Observe também leituras durante a transição. Registre o instante do commit, a última resposta obsoleta e a origem de cada resposta. Um TTL iniciado pela gravação tardia pode exceder o orçamento inteiro.
5. Se a promessa for monotonicidade das leituras ou ordem crescente de versões, especifique se a promessa vale por sessão, chave ou projeção. Para implementá-la, conserve o estado necessário para rejeitar regressões durante toda a janela de reentrega ou reconstrua a partir da autoridade com publicação protegida contra gravações concorrentes. Na projeção, todos os escritores devem comparar a versão com uma marca que sobreviva à expulsão e aplicar a alteração na mesma operação atômica no destino. A pode ler a autorização para v2, B aplicar a exclusão v3 e A sobrescrever o resultado ao retomar. Uma marca persistida no banco seguida de um SET incondicional ainda permite essa sequência. Se a marca do destino se perder, interrompa o uso da projeção até reconstruir uma fronteira confiável; use a fonte autoritativa nas leituras que precisarem da garantia. Aplique esse teste também aos preenchimentos disparados pelo fallback. Para um evento de estado completo pode caber descartar versões antigas. Para um delta, como “somar 3”, uma lacuna exige recuperar o predecessor ou recompor o estado.

## Reconstruir após perda da projeção

Defina como ligar o estado inicial a um ponto de retomada. Exemplo com captura de mudanças do PostgreSQL: usar o snapshot exportado e o fluxo de alterações associados à criação do slot no protocolo suportado pelo conector. Se o transporte final for Kafka, identifique como a ferramenta mapeia a posição de origem nas partições. Sem esse mapeamento, use uma sobreposição comprovadamente completa e reaplicável ou uma pausa coordenada de escrita dentro do escopo autorizado. Leituras independentes do banco e dos offsets em momentos próximos podem omitir commits.

Confirme se o contrato promete uma projeção completa ou um cache preenchido sob demanda. No segundo, misses legítimos são esperados; avalie frescor da resposta, acertos e capacidade do fallback. Para uma projeção completa, exija igualdade de chaves e conteúdo no mesmo corte. Faça a inspeção direta antes de uma consulta que possa repovoar o cache, ou use traces já coletados.

Em ambiente isolado, reconstrua em outro conjunto de chaves. Inclua uma entidade anterior à retenção, uma exclusão, uma transação aberta antes do corte e confirmada durante o snapshot, um evento antigo após a expulsão da chave e uma escrita recebida enquanto o replay alcança a ponta. Compare conteúdo, chaves, versões e exclusões com o estado autoritativo **no mesmo ponto lógico**. Valide o modo de consulta antes, durante e depois da troca e meça a duração até o retorno do serviço. Em tópico compactado, confronte o tempo de reconstrução com a retenção dos marcadores de exclusão. Separe reconstrução de projeção de reexecução de efeitos como cobranças e e-mails.

**Aplicar o corte em um serviço real.** No protocolo de replicação lógica do PostgreSQL 18, identifique o `consistent_point` e o `snapshot_name` devolvidos na criação do slot com exportação. Mantenha a conexão de exportação aberta e sem novo comando até que cada leitor abra uma transação `REPEATABLE READ` e execute `SET TRANSACTION SNAPSHOT` antes da primeira consulta ou escrita. Se o conector gerencia esse protocolo, use os marcos que ele documenta. Registre tabelas e operações capturadas, filtros, identidade das linhas excluídas e a disponibilidade do WAL até o consumo. Em Kafka, registre as posições por partição, a convenção de próxima leitura e como comprovar que todos os eventos de origem até o marco chegaram ao transporte. Um grupo com atraso zero enquanto o relay está parado pode coexistir com uma outbox atrasada.

**Contraexemplo reproduzível.** Execute com Python 3. O exemplo simula uma partição com eventos de estado completo. O estado inicial já incorpora os offsets até 6. Entre a leitura do estado e a consulta independente da posição do broker, o registro 7 é publicado. A consulta ao banco por fallback poderia ocultar sua perda. O teste compara diretamente a projeção no encerramento da posição 8.

```python
snapshot = {"antigo": "v1", "removido": "v1"}
eventos = [(7, "novo", "v1"), (8, "removido", None)]
esperado = {"antigo": "v1", "novo": "v1"}

def reconstruir(proximo_offset):
    projecao = snapshot.copy()
    for offset, chave, valor in eventos:
        if offset < proximo_offset:
            continue
        if valor is None:
            projecao.pop(chave, None)
        else:
            projecao[chave] = valor
    return projecao

com_lacuna = reconstruir(8)
assert "novo" not in com_lacuna
assert com_lacuna.get("novo", esperado["novo"]) == "v1"  # fallback esconde a lacuna
assert reconstruir(7) == esperado
assert "removido" not in reconstruir(7)
```

**Troca e reversão.** Durante o replay, mantenha leitores na geração ativa e capture novas alterações para a candidata. Compare em um marco verificável e defina como a candidata continuará recebendo o fluxo após a troca. Para reverter, mantenha a geração anterior atualizada ou recomponha nela o intervalo perdido antes de rotear leituras de volta. Preserve as posições e as identidades de cada geração. Para um destino reconstruído do zero, a tabela de deduplicação antiga pode suprimir operações indispensáveis. Isole a deduplicação da geração e continue protegendo efeitos irreversíveis pela identidade original do negócio. Ensaie a leitura do novo formato por binários antigos antes de admitir rollback de código.

## Reconhecer a primeira adoção

Classifique Redis e Kafka separadamente, por serviço implantável e por fluxo. Use histórico, caminho de execução e configuração acessíveis. Guarde o ambiente de verificação na conclusão.

| Evidência observada | Classificação e conduta |
|---|---|
| Dependência transitiva, cluster de outro serviço ou hipótese ainda sem código | Presença indireta ou proposta. Explicitar o que foi possível verificar. |
| Cliente isolado chegou ao servidor em teste | Protótipo. Identificar o que falta para verificar a operação de negócio. |
| Histórico confirma ausência no serviço e a primeira integração passou pela entrada real até o efeito verificável | Primeira adoção verificada no ambiente testado. Se apareceu indício específico em outro fluxo, oferecer uma investigação delimitada, somente de leitura, ou executá-la se já autorizada. |
| A integração funciona, mas o histórico está incompleto | Primeiro uso observado neste fluxo. Estreia do serviço indeterminada. |
| Fluxo adicional em serviço já integrado, ou promoção da mesma integração a produção | Extensão ou promoção. Registrar a nova evidência conforme o pedido. |

Para cada candidato, informe serviço e ponto do código, evidência observada, garantia exigida, alternativa existente, custo, risco, medição decisiva e decisão (manter, reutilizar, medir ou adotar). Quando as duas tecnologias estrearem juntas, agregue a proposta de investigação.

## Referências primárias

- [Spring Kafka — sincronização de transações e falha no segundo commit](https://docs.spring.io/spring-kafka/reference/kafka/transactions.html)
- [PostgreSQL 18 — snapshots exportados e decodificação lógica](https://www.postgresql.org/docs/18/logicaldecoding-explanation.html) · [protocolo de replicação](https://www.postgresql.org/docs/18/protocol-replication.html) · [importação do snapshot](https://www.postgresql.org/docs/18/sql-set-transaction.html) · [sequências](https://www.postgresql.org/docs/18/functions-sequence.html)
- [Kafka 4.2 — semântica de entrega e compactação](https://kafka.apache.org/42/design/design/)
- [Redis — políticas de expulsão](https://redis.io/docs/latest/develop/reference/eviction/)
