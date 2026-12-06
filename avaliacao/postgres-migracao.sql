-- PostgreSQL 18 + psql. Use uma sessão nova num banco de integração.
-- PGDATABASE e demais opções libpq devem apontar para o banco de teste.
-- psql -X -v ON_ERROR_STOP=1 -f avaliacao/postgres-migracao.sql
-- Ensaio sequencial da compatibilidade de versões. Os objetos são temporários.
\set ON_ERROR_STOP on
SELECT version();

CREATE TEMP TABLE pedido_migracao (id integer PRIMARY KEY, nota text);
INSERT INTO pg_temp.pedido_migracao VALUES (1, 'A'), (2, 'B');
ALTER TABLE pg_temp.pedido_migracao ADD COLUMN origem text;
-- Para a fixture, a regra de negócio classifica toda origem omitida como 'legado'.
ALTER TABLE pg_temp.pedido_migracao ALTER COLUMN origem SET DEFAULT 'legado';
-- Dois escritores antigos possíveis: omitir a coluna ou enviar NULL explicitamente.
INSERT INTO pg_temp.pedido_migracao (id) VALUES (3);
INSERT INTO pg_temp.pedido_migracao (id, origem) VALUES (4, NULL);
INSERT INTO pg_temp.pedido_migracao (id, origem) VALUES (5, 'app');

CREATE FUNCTION pg_temp.exigir(ok boolean, mensagem text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
    IF ok IS DISTINCT FROM TRUE THEN
        RAISE EXCEPTION '%', mensagem;
    END IF;
END;
$$;
SELECT pg_temp.exigir(
    (SELECT array_agg(id ORDER BY id) FROM pg_temp.pedido_migracao WHERE origem IS NULL)
    = ARRAY[1, 2, 4], 'default ou estado inicial incorreto');

-- O primeiro lote confirma, o segundo é interrompido antes do commit.
BEGIN;
UPDATE pg_temp.pedido_migracao SET origem = 'legado' WHERE id = 1 AND origem IS NULL;
COMMIT;
BEGIN;
UPDATE pg_temp.pedido_migracao SET origem = 'legado' WHERE id = 2 AND origem IS NULL;
ROLLBACK;
SELECT pg_temp.exigir(
    (SELECT array_agg(id ORDER BY id) FROM pg_temp.pedido_migracao WHERE origem IS NULL)
    = ARRAY[2, 4], 'o lote confirmado ou o revertido se perdeu');

-- O escritor que envia NULL já teria sido corrigido ao instalar a guarda.
ALTER TABLE pg_temp.pedido_migracao ADD CONSTRAINT origem_presente
    CHECK (origem IS NOT NULL) NOT VALID;
DO $$
BEGIN
    BEGIN
        INSERT INTO pg_temp.pedido_migracao (id, origem) VALUES (6, NULL);
        RAISE EXCEPTION 'insercao explicita com NULL deveria falhar';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    BEGIN
        UPDATE pg_temp.pedido_migracao SET nota = 'outra' WHERE id = 2;
        RAISE EXCEPTION 'atualizar linha historica com NULL deveria falhar';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
END;
$$;
INSERT INTO pg_temp.pedido_migracao (id) VALUES (7);
UPDATE pg_temp.pedido_migracao SET origem = 'legado' WHERE origem IS NULL;
ALTER TABLE pg_temp.pedido_migracao VALIDATE CONSTRAINT origem_presente;
ALTER TABLE pg_temp.pedido_migracao ALTER COLUMN origem SET NOT NULL;
ALTER TABLE pg_temp.pedido_migracao DROP CONSTRAINT origem_presente;

SELECT pg_temp.exigir(
    (SELECT array_agg(id ORDER BY id) FROM pg_temp.pedido_migracao WHERE origem = 'legado')
    = ARRAY[1, 2, 3, 4, 7], 'conjunto de pedidos antigos incorreto');
SELECT pg_temp.exigir(
    (SELECT origem FROM pg_temp.pedido_migracao WHERE id = 5) = 'app',
    'backfill sobrescreveu a origem gravada pela versao nova');
DO $$
BEGIN
    BEGIN
        INSERT INTO pg_temp.pedido_migracao (id, origem) VALUES (8, NULL);
        RAISE EXCEPTION 'a coluna deveria impedir NULL depois da remocao do CHECK';
    EXCEPTION WHEN not_null_violation THEN NULL;
    END;
END;
$$;
\echo 'OK: escritor antigo, rollback, retomada, guarda e restricao definitiva'
