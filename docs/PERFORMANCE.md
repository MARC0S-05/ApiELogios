# 📊 Performance & Big-O

Análise de complexidade das operações críticas do BomplimentsAPI, com observação dos gargalos atuais e ações propostas para reduzir custos.

## Tabela de funções

| Função | Operação | Custo atual observado | Gargalo | Ação proposta | Custo esperado |
|---|---|---|---|---|---|
| `repo.aleatorio` | Sorteio ponderado por curtidos + marcação em `enviados` | `O(N · E)` — para cada candidato, subconsulta `NOT EXISTS` em `enviados`; leituras repetidas ao longo do tempo | Subconsulta correlacionada `SELECT ... FROM enviados WHERE v.elogio_id = e.id AND v.chat_id = ? AND v.canal = ?` executada para cada linha de `elogios`; ao acumular envios, o `NOT EXISTS` escaneia mais linhas | Buscar os `elogio_id` já enviados do par `(chat_id, canal)` uma vez em um **set** (hash), montar o pool em memória e usar `random.choice`. Quando o pool esvazia, reiniciar o ciclo apagando o registro de enviados para esse par. | `O(N + E)` em leitura única + memória `O(N)`. A subconsulta `NOT EXISTS` some; a escolha passa a ser `O(1)` em média. |
| `repo.listar` | `SELECT COUNT(*)` + `SELECT ... LIMIT/OFFSET` com filtro opcional por categoria | `O(N)` para `COUNT(*)` (varredura completa) + `O(página × limite)` para o offset. Sem índice em `categoria`, o filtro faz scan total da tabela. | Ausência de índice em `elogios(categoria)`. O `OFFSET` descarta linhas crescentemente à medida que `pagina` cresce. | Criar `INDEX IF NOT EXISTS idx_elogios_categoria ON elogios(categoria)`. Documentar que `OFFSET` é aceitável enquanto o banco permanecer ~40 itens; para volumes maiores, evoluir para **keyset pagination** (filtro `WHERE id > último_id`). | Filtro por categoria: `O(log N + página)`. `COUNT(*)` ainda é `O(N)` mas o banco é pequeno; aceitar ou substituir por contagem aproximada no futuro. |
| `repo.buscar` | `WHERE id = ?` por chave primária | `O(1)` — índice B-tree da PK já garante busca constante. | Nenhum — a PK já está indexada. | Nenhuma mudança necessária. Apenas documentar. | `O(1)` (índice da PK). |
| `repo.criar` / `atualizar` / `remover` | Insert/Update/Delete por PK | `O(log N)` por operação (index B-tree). | `remover()` deletava apenas `enviados`, deixando linhas órfãs em `curtidas` (sem `FOREIGN KEY ... ON DELETE CASCADE`). | Limpar também a tabela `curtidas` do elogio excluído; ou adicionar `FOREIGN KEY (elogio_id) REFERENCES elogios(id) ON DELETE CASCADE` na tabela `curtidas`. | `O(1)` por operação + limpeza consistente entre tabelas. |
| `repo.registrar_curtida` | `INSERT OR IGNORE INTO curtidas (elogio_id, chat_id)` com constraint `UNIQUE (elogio_id, chat_id)` | `O(log N)` — escrita única com índice. | Nenhum; uso correto do índice único. | Adicionar índice de consulta no par `(chat_id, elogio_id)` para possíveis leituras futuras. | Escrita `O(log N)`; leitura rápida com índice composto. |
| `db.criar_tabelas` | `executescript(SCHEMA)` + `seed()` | Seed compara mensagens em lista; busca linear `O(N)` para verificar se já existe. | Transformar a lista de mensagens em **set** para busca `O(1)` médio. | No `seed()`, carregar mensagens já existentes em um `set` e conferir `membro in set` ao invés de varredura linear. | Seed `O(N)` de construção do set + `O(1)` por verificação. |
| Rate limiter (app/__init__.py) | `deque[float]` por IP com `popleft()` baseado em janela deslizante | Dicionário `historico` cresce com IPs sem limpeza quando fila esvazia (teórico; na prática irrelevante para escala do app). | Remover a chave do dicionário quando a fila ficar vazia, para não acumular memória com IPs inativos (micro-otimização). | No `before_request`, ao remover um elemento do `deque` e este ficar vazio, deletar a entrada do dicionário. | Memória `O(I)` onde `I` = IPs ativos (em vez de crescer indefinidamente). |

## Índices sugeridos (criação idempotente em `app/db.py`)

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
| `carregarGuardados` | `N + 1` chamadas HTTP (uma por favorito) | Documentado: para a escala atual (40 elogios) o custo é aceitável. Futuro endpoint `GET /elogios?ids=1,2,3` poderia reduzir para 1 requisição. |
| `carregarGrade` | Requer `limite=100` a cada abertura do `<details>` | Cachear a lista em memória; requisitar novamente só ao mudar o filtro ou ao esgotar a cache. |
| `requestJson` | `AbortController` por chamada | Manter; reutilizar controller em fluxos simples evita aborte desnecessário. |
| Renderização | `textContent` + `createElement` | Manter — é seguro e barato; não há `innerHTML` com dados da API. |

## Observações finais

- O banco SQLite contém **40 elogios** (constante). Todos os custos `O(N)` são, na prática, `O(1)` fixo, mas a refatoração serve de base caso o catálogo cresça.
- Os índices propostos são **idempotentes** (`IF NOT EXISTS`), seguros para aplicar em produção.
- O banco de dados pode conter tabelas `reescritas` e `ia_uso` de versões anteriores (do ecossistema de bot). Elas não são mais usadas; para limpar, remova-as manualmente com:
  ```sql
  DROP TABLE IF EXISTS reescritas;
  DROP TABLE IF EXISTS ia_uso;
  ```
  com a API parada.
