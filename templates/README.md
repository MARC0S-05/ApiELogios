# 🖼️ Templates (Camada de Apresentação)

Arquivos HTML renderizados pelo Flask via `render_template()`.

## 📄 `index.html`

Estrutura principal da **BomplimentsAPI**, montada pelo `app.create_app()` (que aponta `template_folder` para esta pasta na raiz do repo).

- Busca por ID (`#searchInput`, `type="number"`, `min="1"`, `max="40"`) e botão `#buscar`.
- Botões `#surpreenda` (elogio aleatório), `#copiar` e `#favoritar`, exibidos após um resultado.
- `#result` com `aria-live="polite"` e `#feedback` para avisos curtos.
- Seções opcionais `#guardados` (favoritos em `localStorage`) e `#explorar` (grade com filtro por categoria).
- CSS e JS vinculados com `{{ url_for('static', filename='...') }}`, garantindo caminhos corretos em qualquer ambiente.
