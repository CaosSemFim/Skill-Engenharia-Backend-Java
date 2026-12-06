-- Na raiz do pacote, execute lua avaliacao/quota.lua (Lua 5.3+).
-- Exercita o trecho do guia num modelo sequencial com tempo em milissegundos.
local guide = assert(io.open("skills/backend-redis/references/redis.md", "r"))
local markdown = guide:read("*a")
guide:close()
local source = assert(markdown:match("```lua\n(.-)\n```"), "Trecho Lua ausente")

local time = 0
local counts = {}
local deadlines = {}
local function call(command, key, ...)
    if deadlines[key] and time >= deadlines[key] then
        counts[key], deadlines[key] = nil, nil
    end
    if command == "SET" then
        local value, nx, px, ttl = ...
        assert(value == "1" and nx == "NX" and px == "PX")
        assert(tonumber(ttl) and tonumber(ttl) > 0, "Duração inválida")
        if counts[key] then return false end
        counts[key], deadlines[key] = 1, time + tonumber(ttl)
        return {ok = "OK"}
    end
    assert(command == "INCR" and counts[key], "Incremento inesperado")
    counts[key] = counts[key] + 1
    return counts[key]
end

local function attempt(key, ttl)
    local env = {redis = {call = call}, KEYS = {key}, ARGV = {ttl or "1000"}}
    return assert(load(source, "quota-do-guia", "t", env))() <= 10
end

local accepted = 0
for i = 1, 20 do
    time = i - 1
    if attempt("org-a") then accepted = accepted + 1 end
end
assert(accepted == 10 and counts["org-a"] == 20 and deadlines["org-a"] == 1000)
assert(attempt("org-b") and deadlines["org-b"] == 1019)
assert(not pcall(attempt, "inválido", "zero") and counts["inválido"] == nil)
time = 999
assert(not attempt("org-a") and deadlines["org-a"] == 1000)
time = 1000
assert(attempt("org-a") and counts["org-a"] == 1 and deadlines["org-a"] == 2000)

-- Falha simulada: apagar o contador antes de terminar uma janela saturada.
for i = 2, 10 do assert(attempt("org-a")) end
assert(not attempt("org-a"))
counts["org-a"], deadlines["org-a"] = nil, nil
assert(attempt("org-a"), "uma perda permite que a cota recomece")
print("OK: dez admissões, recusa, isolamento, prazo fixo, reabertura, TTL inválido e perda do contador (modelo).")
