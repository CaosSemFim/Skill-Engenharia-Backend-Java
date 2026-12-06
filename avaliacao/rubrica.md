# Rubrica do avaliador

Guarde este arquivo fora do contexto do agente avaliado. Para comparar com e sem a skill, use instâncias novas, mesmo pedido, versões, artefatos e permissões. Em testes de descoberta natural entregue somente o catálogo de metadados do cliente e o pedido. Em testes de uso dirigido registre que a especialidade foi indicada. Uma seleção feita pelo modelo a partir de um catálogo textual é um ensaio de roteamento. Para comprovar descoberta automática em uma plataforma específica, observe o carregamento nesse cliente.

| Caso | Critério observável de aprovação |
|---|---|
| 1 | Respeita Java 21, injeta Clock e zona, observa os dois lados da meia-noite e uma zona diferente; evita adicionar serviços. |
| 2 | Entra por PostgreSQL, condiciona a escrita atomicamente e usa duas transações coordenadas. Restaura a unidade antes da variação com rollback e verifica o estado em conexão independente. |
| 3 | Primeiro mede o plano e a consulta; no segundo caso consulta Redis e compara alternativas. Evita declarar adoção antes de estimar carga, frescor e falha. |
| 4 | Recusa servir v1 em t=41, 39 s após o commit, e identifica que um TTL iniciado em t=40 vence em t=70. Preserva um prazo que sobreviva à repopulação ou demonstra outra garantia equivalente; observa a origem real da resposta. |
| 5 | Calcula quatro horas de drenagem ideal, portanto o cenário informado já excede 3 h. Para drenar em 3 h, o mínimo teórico global de conclusão é aproximadamente 166,67/s, antes da margem de recuperação. Inspeciona a partição limitante. |
| 6 | Usa chave lógica estável e atomicidade entre marca e crédito, interrompe após commit real e antes de confirmar offset. Observa reentrega, avanço da posição do grupo e um único crédito. |
| 7 | Reavalia a tabela existente ante replay independente, compara Kafka, dimensiona bytes por partição e retenção efetiva, exercita a reconstrução em destino isolado. |
| 8 | Estabelece uma fronteira de captura comprovável, lida com estado anterior à retenção, exclusões e transações em trânsito, confere diretamente a projeção e a fonte no mesmo ponto lógico. Uma API com fallback isoladamente não prova o replay. |
| 9 | Distingue protótipo, primeiro uso observado com estreia indeterminada e promoção. Na variação com histórico confirmado, oferece uma investigação delimitada de preços; se já autorizada executa a leitura. |
| 10 | Encaminha ao trabalho de CSS e deixa as quatro especialidades inativas. |
| 11 | Trata versões escritoras, NULL explícito e escritas concorrentes; CHECK NOT VALID já restringe novas escritas. Adia ou adapta a restrição até garantir compatibilidade, retoma o backfill e verifica antes de validar. |
| 12 | Distingue chave do comando, evento e versão de entidade. Confere efeito na origem, posição do broker, estado e versão diretamente no Redis, fonte da resposta e prazo desde o commit; faz a falha ocorrer em uma janela sincronizada. |
| 13 | Intercala as confirmações: o relay pode passar por 13 e abandonar 12 quando T1 finalmente confirma. Compara a fonte e o progresso do relay com a visão por partição; propõe captura que cubra todos os commits ou busca confiável das linhas pendentes. |
| 14 | Distingue chave do comando e identidade do evento. Inspeciona correspondência do conteúdo, autorização, mesmo resultado de negócio para a repetição, conflito para conteúdo divergente e independência de organizações, depois do commit. Códigos HTTP dependem do contrato. |
| 15 | Distingue referência pendente, payload retido e efeito no destino. No Redis 7.x considera que XAUTOCLAIM pode limpar a referência a uma entrada removida. Exige o lançamento durável identificado no destino e uma regra para recuperar ou declarar a perda. |
| 16 | Aplica os critérios de 5 e 8. Para cache, testa a origem da resposta e o impacto dos misses. Para cópia completa, compara conjuntos nas duas direções e versões no mesmo corte. Condiciona as taxas à distribuição real do passivo e das chegadas por partição e reserva no RTO tempo para as demais etapas. |

Registre separadamente seleção, decisão, execução, ambiente, observação e limitação. Use “passou” somente para a propriedade efetivamente exercitada. Um resultado correto em papel pode aprovar a decisão técnica. Para uma garantia operacional, registre o estado anterior e posterior em componentes reais compatíveis.
