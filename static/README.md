# 🎨 Static (Recursos do Front-end)

Arquivos servidos diretamente ao navegador, sem processamento no back-end.

## 📂 Organização

- **`css/style.css`**: identidade visual roxa em degradê, card centralizado, tipografia (Google Fonts), estados `:hover`/`:focus-visible`, responsividade (input/botões empilham em telas < 480px) e placeholder decorativo em `#result:empty`.
- **`js/script.js`**: interatividade da página:
  - `fetch` com `AbortController` e timeout de **10s**, tratando `AbortError`, erros de rede e `dados.erro` da API.
  - Busca por ID (`/api/v1/elogios/<id>`), **Surpreenda-me** (`/api/v1/elogios/aleatorio?chat_id=web&canal=web`) e tecla **Enter**.
  - Botão **Copiar** via `navigator.clipboard` (com fallback) e feedback “Copiado ✔” por 2s.
  - Favoritos em `localStorage` (painel “Guardados” consulta `/api/v1/elogios/<id>`).
  - Contador de elogios via `/healthz` e grade explorável com filtro por categoria via `/api/v1/elogios?limite=100&categoria=...`.
  - Renderização **sempre com `textContent`** (nunca `innerHTML` com dados da API), botões desabilitados durante o carregamento e reabilitados no `finally`.
