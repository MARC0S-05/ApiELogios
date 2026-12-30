# 📊 Performance & Big-O

Análise de complexidade das operações críticas do BomplimentsAPI, com observação dos gargalos atuais e ações propostas para reduzir custos.

## Tabela de funções

| Função | Operação | Custo atual | Gargalo / observação | Custo antes da otimização |
|---|---|---|---|---|
| `repo.aleatorio` | Sorteio ponderado por curtidos + marcação em `enviados` | `O(N + E)` em leitura única + memória `O(N)`; escolha `O(1)` em média | Busca os `elogio_id` enviados ao par `(chat_id, canal)` em um **set** (hash) e monta o pool em memória; quando o pool esvazia, reinicia o ciclo apagando os enviados desse par | `O(N · E)` com subconsulta correlacionada `NOT EXISTS` por linha |
| `repo.listar` | `SELECT COUNT(*)` + `SELECT ... LIMIT/OFFSET` com filtro opcional por categoria | Filtro por categoria `O(log N + página)`; `COUNT(*)` e `OFFSET` ainda `O(N)` | `OFFSET` é aceitável enquanto o banco permanecer ~40 itens; para volumes maiores, evoluir para **keyset pagination** (`WHERE id > último_id`) | Scan total da tabela ao filtrar sem índice em `categoria` |
| `repo.buscar` | `WHERE id = ?` por chave primária | `O(1)` — índice B-tree da PK | Nenhum | `O(1)` |
| `repo.criar` / `atualizar` / `remover` | Insert/Update/Delete por PK | `O(log N)` por operação + limpeza consistente de `enviados` e `curtidas` | `remover()` remove explicitamente as linhas dependentes (não há `ON DELETE CASCADE` no schema) | Deixava linhas órfãs em `curtidas` |
| `repo.registrar_curtida` | `INSERT OR IGNORE INTO curtidas (elogio_id, chat_id)` com constraint `UNIQUE (elogio_id, chat_id)` | `O(log N)` — escrita única com índice | Uso correto do índice único; índice composto `(chat_id, elogio_id)` criado para leituras futuras | `O(log N)` |
| `db.criar_tabelas` | `executescript(SCHEMA)` + `seed()` | Seed `O(N)` para construir o set + `O(1)` médio por verificação | Mensagens já existentes carregadas em um `set` antes do insert em lote | Busca linear `O(N)` por mensagem |
| Rate limiter (app/__init__.py) | `deque[float]` por IP com `popleft()` baseado em janela deslizante | Memória `O(I)` onde `I` = IPs ativos | Chave do dicionário removida quando a fila esvazia, evitando crescimento com IPs inativos | Dicionário crescia indefinidamente |

## Índices criados (idempotentes em `app/db.py`)

```sql
CREATE INDEX IF NOT EXISTS idx_elogios_categoria ON elogios(categoria);
CREATE INDEX IF NOT EXISTS idx_enviados_par ON enviados(chat_id, canal, elogio_id);
CREATE INDEX IF NOT EXISTS idx_curtidas_par ON curtidas(chat_id, elogio_id);
```

- `idx_elogios_categoria`: acelera o filtro `WHERE categoria = ?` em `listar`.
- `idx_enviados_par`: acelera a busca de `elogio_id` já enviados pelo par `(chat_id, canal)`.
- `idx_curtidas_par`: acelera possíveis leituras de curtidas por par de usuário + elogio.

## Lógica otimizada em `aleatorio` (app/repo.py)

A principal mudança de complexidade foi substituir a subconsulta `NOT EXISTS` correlacionada por filtragem em **set** (hash) na memória:

```python
# 1. IDs já enviados para o par (chat_id, canal) em um set — O(1) por conferência
enviados = {
    row[0]
    for row in conn.execute(
        "SELECT elogio_id FROM enviados WHERE chat_id = ? AND canal = ?",
        (chat_id, canal),
    )
}

# 2. Pool: elogios cujo id NÃO está no set de enviados
pool = [r for r in conn.execute("SELECT * FROM elogios").fetchall() if r["id"] not in enviados]

# 3. Se o pool ficou vazio (todos já foram enviados), redefinir o ciclo
if not pool:
    conn.execute(
        "DELETE FROM enviados WHERE chat_id = ? AND canal = ?",
        (chat_id, canal),
    )
    conn.commit()
    pool = conn.execute("SELECT * FROM elogios").fetchall()

# 4. Ponderação: 70% de chance de escolher entre os favoritos (curtidos), resto do pool
curtidos = {
    row[0]
    for row in conn.execute(
        "SELECT elogio_id FROM curtidas WHERE chat_id = ?", (chat_id,)
    )
}
favoritos = [row for row in pool if row["id"] in curtidos]
pool = favoritos if favoritos and random.random() < 0.7 else pool

escolhido = random.choice(pool)
marcar_enviado(conn, escolhido["id"], chat_id, canal)
return _item(escolhido)
```

## Frontend — `static/js/script.js`

| Ponto | Custo/comportamento | Ação |
|---|---|---|
| `carregarGuardados` | `N + 1` chamadas HTTP (uma por favorito) | Para a escala atual (40 elogios) o custo é aceitável; futuro endpoint `GET /api/v1/elogios?ids=1,2,3` poderia reduzir para 1 requisição. |
| `carregarGrade` | `limite=100` na primeira abertura ou troca de categoria | Já cacheado em memória (`gradeCache`); não refaz a requisição ao reabrir o `<details>` com o mesmo filtro. |
| `requestJson` | `AbortController` por chamada | Manter timeout de 10s; reutilizar controller em fluxos simples evita abortes desnecessários. |
| Renderização | `textContent` + `createElement` | Manter — é seguro e barato; não há `innerHTML` com dados da API. |

## Observações finais

- O banco SQLite contém **40 elogios** (constante). Todos os custos `O(N)` são, na prática, `O(1)` fixo, mas a refatoração serve de base caso o catálogo cresça.
- Os índices criados são **idempotentes** (`IF NOT EXISTS`), seguros para aplicar em produção.
