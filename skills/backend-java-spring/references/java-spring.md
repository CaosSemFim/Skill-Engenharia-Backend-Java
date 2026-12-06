# Java e Spring Boot

**Neste guia:** [build e contrato](#começar-pelo-contrato-da-mudança) · [modelagem](#escolher-o-modelo-que-exprime-a-regra) · [transação](#traçar-a-fronteira-spring-e-o-efeito-durável) · [repetição HTTP](#provar-a-repetição-pela-api) · [diagnóstico](#diagnosticar-antes-de-alterar-a-concorrência) · [validação](#escolher-a-prova-de-entrega).

## Começar pelo contrato da mudança

Localize a entrada real (HTTP, job, consumidor ou método de biblioteca), a regra de domínio, a unidade de commit e quem usa a saída. Leia o teste mais próximo e reproduza a falha pelo caminho que importa ao chamador. Uma regra calculada em memória pode ser corrigida e testada sem iniciar o Spring.

Use o wrapper do módulo e os mesmos alvos da CI. Confira o JDK que executa o build, a toolchain que compila, a opção `--release`, o BOM efetivo do Boot, os drivers e a JVM da imagem de execução. Para bibliotecas, confira também a menor versão suportada pelos consumidores. Uma declaração em um POM pai pode ser sobrescrita em um módulo ou perfil. Use o Java 25 como referência para exemplos novos compatíveis. Preserve a linha suportada de projetos existentes. Em uma migração solicitada, separe a mudança da JVM, das dependências e do uso de APIs novas para isolar regressões.

No Maven, use `./mvnw -version`, `help:effective-pom` e `dependency:tree` no módulo e com os perfis da CI. No Gradle, use o wrapper, `--version`, `javaToolchains` e `dependencyInsight` na configuração que interessa. Compare o artefato produzido com a JVM real do deploy. O BOM gerencia versões de dependências; a toolchain e o alvo de compilação têm configurações próprias.

## Escolher o modelo que exprime a regra

| Pergunta | Decisão de implementação | Prova curta |
|---|---|---|
| Dois valores iguais representam a mesma coisa, independentemente de identidade? | Um `record` cabe em DTOs e valores. Faça cópia defensiva de componentes mutáveis, incluindo elementos quando necessário. Uma entidade com identidade persistente exige contrato de igualdade estável. | Alterar a coleção recebida pelo construtor e procurar a chave em um `Map` após a operação. |
| O chamador só precisa da elegibilidade ou deve explicar a recusa? | Uma função ou `Predicate<T>` atende ao primeiro contrato. Para o segundo, retorne a decisão e os motivos. Use alternativas seladas quando o conjunto fechado de resultados for parte do contrato. | Testar todos os resultados distinguíveis por um consumidor. |
| Uma coleção exige ordem, duplicatas ou unicidade por chave? | Escolha `List`, `Set` ou `Map` pela semântica. Use tipos genéricos para preservar o contrato na fronteira. Escolha um stream para transformação pura. Para efeitos com falha parcial, torne a ordem e a recuperação explícitas num laço. | Incluir entrada repetida, ordem diferente e falha no meio. |
| Uma cobrança vence em qual instante? | Modele data civil com `LocalDate`, instante em UTC com `Instant`, fuso de negócio com `ZoneId` e relógio injetável com `Clock`. Para dinheiro, explicite moeda, escala e ponto de arredondamento; construa valores decimais a partir de representação exata. | Exercitar virada de dia, limite de arredondamento e ida e volta pelo armazenamento conforme o caso. |

Em um `record Carrinho(List<Item> itens)`, faça `itens = List.copyOf(itens)` no construtor compacto se o domínio proíbe itens nulos e a lista não deve mudar. A cópia continua compartilhando cada `Item`: use elementos imutáveis ou copie os campos mutáveis. Um campo que muda após inserir uma chave em `HashMap` pode alterar seu hash e inviabilizar a busca. Para uma entidade com ID gerado, teste a igualdade antes e depois da persistência e diante de um proxy, conforme o contrato de uso.

Use `Pedido::total` quando o nome do método já expressar o cálculo. Prefira uma função nomeada a uma cadeia que oculta arredondamento ou efeitos. Em valores monetários, decida se `2.0` e `2.00` identificam o mesmo valor: `BigDecimal.compareTo` considera o valor numérico, enquanto `equals` inclui a escala. A escolha importa para chaves, DTOs e a impressão digital de um comando repetido.

Organize a alteração perto da capacidade de negócio que é dona da regra. Acrescente uma interface quando houver contrato que precise variar ou isolar. Preserve ausência, erro de regra, falha transitória e falha definitiva como resultados distinguíveis. Use try-with-resources para streams ligados a arquivos, cursores e demais recursos de I/O que exigem fechamento.

### Exemplo executável de domínio

**Contrato ilustrativo:** o título é válido até o fim do dia do vencimento em São Paulo. Salve como `Vencimento.java` e rode `java Vencimento.java` com JDK 17 ou superior. O programa termina com código zero se todos os casos passarem. A data UTC já é a mesma nos dois instantes. O último caso troca o fuso para detectar implementações que ignoram a zona recebida.

```java
import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.ZoneOffset;

class Vencimento {
    static boolean venceu(LocalDate limite, ZoneId zona, Clock relogio) {
        return LocalDate.now(relogio.withZone(zona)).isAfter(limite);
    }

    public static void main(String[] args) {
        var zona = ZoneId.of("America/Sao_Paulo");
        var limite = LocalDate.of(2026, 6, 1);
        var antes = Clock.fixed(Instant.parse("2026-06-02T02:59:59Z"), ZoneOffset.UTC);
        var depois = Clock.fixed(Instant.parse("2026-06-02T03:00:00Z"), ZoneOffset.UTC);
        if (venceu(limite, zona, antes)
                || !venceu(limite, zona, depois)
                || !venceu(limite, ZoneOffset.UTC, antes)) {
            throw new AssertionError("Vencimento incorreto na virada do dia local");
        }
    }
}
```

## Traçar a fronteira Spring e o efeito durável

- **Proxy e rollback.** No modo proxy, uma chamada de um método ao outro na mesma instância ignora a interceptação da anotação do método chamado. Verifique se já há uma transação externa. Quando a fronteira precisa ser própria, use um serviço injetado por construtor ou `TransactionTemplate`. A regra padrão de `@Transactional` reverte `RuntimeException` e `Error`. Para exceções verificadas, confira as regras por método e a configuração global efetiva.
- **Propagação.** Com `REQUIRED`, as operações podem participar da mesma transação física. Capturar uma exceção após o participante ter marcado rollback-only pode resultar em `UnexpectedRollbackException` na saída da transação externa. `REQUIRES_NEW` possibilita commit independente e pode exigir outra conexão enquanto a externa permanece ocupada. Se marcador e débito precisam ser atômicos, mantenha os dois na mesma transação. Verifique ambos após provocar falha no débito.
- **Threads e commit.** Uma nova tarefa no executor imperativo delimita sua própria transação quando necessária. Em gerenciadores reativos, mantenha a cadeia e o contexto Reactor. Em JPA/JDBC, evite reter conexão durante espera por HTTP. Um `flush` do ORM ajuda a revelar restrições pendentes, mas a prova de commit exige observação em outra transação. No Spring Boot 3.5, em `@SpringBootTest(webEnvironment = RANDOM_PORT)`, cliente e servidor HTTP executam em threads diferentes. Prepare a massa com commit prévio e remova os dados de teste explicitamente.
- **Comando repetível.** Autorize o acesso na chamada inicial e nas repetições. Vincule a chave a organização, operação e identidade autorizada conforme o contrato. Defina quais campos do comando determinam equivalência e o que ocorre após expirar a chave. Um hash do JSON bruto pode distinguir duas requisições equivalentes só pela ordem dos campos. Armazene a identidade normalizada, o resultado acordado e o efeito na mesma transação local; aplique unicidade ao escopo. Uma resposta perdida no HTTP deixa o resultado desconhecido para o cliente. Em efeito externo, use uma chave reconhecida pelo provedor ou consulte-o antes de repetir. Para entrega durável de evento, registre a intenção na transação de origem e preveja reenvio e deduplicação.
- **Concorrência no PostgreSQL.** Uma violação de unicidade aborta a transação corrente até rollback ou retorno a um savepoint anterior. Em `READ COMMITTED`, um padrão para este contrato é `INSERT ... ON CONFLICT (organizacao, operacao, chave) DO NOTHING RETURNING ...`. Sem linha retornada, leia o registro vencedor em uma instrução subsequente e confira o conteúdo normalizado. A retenção do registro precisa cobrir as tentativas admitidas. Se ele puder desaparecer nessa janela, defina recuperação explícita. Para isolamento mais forte, trate abortos de serialização na unidade transacional inteira.

### Provar a repetição pela API

Para um exemplo de reserva, combine antes do teste que a primeira solicitação e o replay retornam o mesmo identificador, que conteúdo divergente recebe conflito e que usuários autorizados de organizações diferentes têm escopos independentes. Adapte códigos e corpo ao contrato público. Rode o servidor HTTP do projeto com suas migrações em banco descartável, comece com estoque conhecido e use clientes autenticados distintos quando mudar a organização.

| Passo | Ação e sinal esperado |
|---|---|
| Duas chamadas em voo | Pause A em um gancho de teste após gravar a chave e antes do commit. Envie B com mesma organização, chave e conteúdo, confirme sua chegada ao trecho disputado e libere A. Use barreiras com prazo, sem bloquear ambas no mesmo ponto após a obtenção da chave. B devolve a reserva original ou o estado transitório previsto no contrato e, nesse caso, o replay posterior recupera o resultado. |
| Resposta perdida | Após o commit de A, descarte sua resposta em um adaptador de transporte de teste. Envie novamente a mesma chave. Exija a identidade original e um só débito visto por conexão independente. Um cliente que desiste antes da requisição chegar ao servidor exercita outra falha. |
| Conteúdo divergente | Troque a quantidade mantendo a chave. Verifique o conflito acordado, o estoque anterior e a ausência de uma nova reserva. |
| Escopo | Aplique a mesma chave no segundo tenant autorizado com estoque próprio. Confira um efeito para cada organização e identidades de recurso coerentes com o contrato. Tente ler a reserva do primeiro tenant com credencial do segundo e confira a recusa. |

Na camada HTTP, preserve formatos, códigos e consumidores reais. Valide tamanho e conteúdo na entrada e a regra de domínio no serviço. Defina prazo total da operação, timeouts de conexão e resposta e orçamento das tentativas. Uma falha de timeout após envio é ambígua. Autorize retentativa automática de uma escrita apenas quando o contrato cobrir essa ambiguidade. Faça streaming de uploads grandes com limites e limpeza em cancelamento. Para webhooks assinados, verifique a assinatura sobre a representação exigida pelo provedor, inclusive o corpo bruto quando previsto, e deduplique o identificador da entrega. Confirme o recebimento após registrar a intenção durável quando o contrato exigir processamento posterior. Em jobs, persista progresso no ponto compatível com os efeitos e valide retomada após interrupção. Valide configuração tipada no início, identifique o perfil realmente carregado e mantenha segredos fora de logs e erros enviados ao cliente.

## Diagnosticar antes de alterar a concorrência

- Com p99 alto, separe espera para entrar, aquisição de conexão, execução do SQL, chamada externa, CPU e pausas de GC. Use a mesma carga, cardinalidade e janela para comparar; registre também erros e vazão. Se o pool está esgotado durante uma API externa lenta, encurte a transação e meça de novo antes de aumentar conexões.
- Em carga com I/O bloqueante, considere uma virtual thread por tarefa na linha compatível. Limite concorrência no recurso escasso com semáforo, capacidade no pool ou admissão limitada. Controle filas, deadlines e interrupção. Mais threads não multiplicam CPU ou conexões. Para caminhos reativos, confirme que o event loop continua livre de JDBC e HTTP bloqueantes; isole esses trechos em executor limitado quando necessário.
- Para estado compartilhado, diferencie visibilidade e operação composta: `volatile` publica o valor, mas um incremento exige sincronização/atômico apropriado e uma regra entre vários registros pode exigir garantia no banco. Reproduza a disputa com duas tarefas e barreiras coordenadas. Evite depender de `sleep` para ordenar um teste.
- No JDK 25, `ScopedValue` é estável, `StructuredTaskScope` está na quinta preview e virtual threads são estáveis desde o 21. Se a linha do projeto não admitir preview, use por exemplo `ExecutorService` com cancelamento explícito das tarefas e limites no recurso compartilhado. No JDK 25, uma API preview requer ativação explícita (compilação com `--enable-preview --release 25`, execução e testes com `--enable-preview` na mesma edição). A Vector API está na décima incubação, no módulo `jdk.incubator.vector`; habilite esse módulo explicitamente quando ele for necessário. No JDK 25, investigue chamadas nativas/estrangeiras se houver eventos de pinning. Confira a edição de execução antes de atribuir um sintoma a `synchronized`.
- Examine JFR para localizar CPU, alocação, espera e pausas. Compare memória retida após GC com RSS do processo e memória nativa quando os sinais divergirem. Use JMH para isolar uma hipótese de código e depois valide a mudança na aplicação. No encerramento, deixe de receber trabalho, conclua ou devolva as tarefas dentro do prazo e verifique a retomada. Proteja as interfaces operacionais e evite expor conteúdo de requisições em traces.

**Incidente de exemplo.** O p99 de uma confirmação aumentou quando o provedor ficou lento. Compare, na mesma janela, tempo de aquisição de conexão, conexões em uso/pendentes, latência SQL no banco e duração da chamada externa no trace de uma requisição. Se a espera cresce com o pool ocupado por transações que aguardam HTTP e o SQL permanece rápido, priorize separar os passos com idempotência ou reconciliação. Se a aquisição é curta e a execução do SQL cresce, examine plano e bloqueios antes de mudar o pool. Se CPU está saturada com fila crescente, ampliar concorrência pode aumentar a latência. Repita a mesma distribuição de carga e observe p99, vazão, erros e consistência do efeito.

## Escolher a prova de entrega

Combine teste puro para regras, teste de fatia para serialização, validação ou autorização e integração com o produto e versão adequados quando a falha for transacional. Exercite a entrada do usuário, inspecione o estado persistido e execute o comando de CI pertinente pelo wrapper. Para alterações de empacotamento, inicialize o artefato no runtime suportado e verifique a prontidão. Registre o comando e o resultado observado, incluindo dependências indisponíveis.

Para dependências, verifique a árvore resolvida e o relatório de condições de autoconfiguração antes de sobrepor um bean. Para um serviço MVC com JDBC, considere um cliente síncrono suportado pela versão; para um caminho reativo, preserve I/O assíncrono com `WebClient` e evite bloqueio no event loop. Para configuração tipada, use `@ConfigurationProperties` e validação na inicialização conforme a versão. Exercite o perfil real com propriedade ausente e com limites inválidos.

Na implantação, diferencie liveness, que pode reiniciar a instância, e readiness, que pode tirá-la da rotação. Em Boot 3.5 com Kubernetes, uma liveness dependente de PostgreSQL pode reiniciar réplicas saudáveis durante pane compartilhada. Só incorpore uma dependência à readiness se o efeito de retirar réplicas for compatível com o atendimento degradado previsto. Verifique os sinais durante o encerramento pela porta do tráfego real, a finalização dos pedidos em andamento e a retomada dos jobs após o prazo de graça. Exponha os endpoints operacionais necessários com regras de acesso no perfil efetivo.

## Documentação primária

- Medição local. [OpenJDK JMH](https://github.com/openjdk/jmh)
- Recursos e compilação por edição. [JDK 25](https://docs.oracle.com/en/java/javase/25/migrate/significant-changes-jdk-25.html) · [Opções de javac](https://docs.oracle.com/en/java/javase/25/docs/specs/man/javac.html) · [Virtual threads](https://docs.oracle.com/en/java/javase/25/core/virtual-threads.html)
- Compatibilidade do framework e interceptação. [Spring Boot, selecionar a linha do projeto](https://docs.spring.io/spring-boot/system-requirements.html) · [Anotações transacionais](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html) · [Rollback](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/rolling-back.html)
- Propagação e testes com servidor real. [Spring Framework 7.0](https://docs.spring.io/spring/reference/7.0/data-access/transaction/declarative/tx-propagation.html) · [Spring Boot 3.5, ambientes de teste](https://docs.spring.io/spring-boot/3.5/reference/testing/spring-boot-applications.html) · [Spring Boot 3.5, probes e acesso](https://docs.spring.io/spring-boot/3.5/reference/actuator/endpoints.html)
- Registro concorrente. [PostgreSQL 18, isolamento transacional](https://www.postgresql.org/docs/18/transaction-iso.html)
- Efeito de commit. [Transações em testes Spring](https://docs.spring.io/spring-framework/reference/testing/testcontext-framework/tx.html) · [Eventos vinculados à transação](https://docs.spring.io/spring-framework/reference/data-access/transaction/event.html) · [Semântica HTTP](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2)
