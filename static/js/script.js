const button = document.getElementById("buscar");
const surpriseButton = document.getElementById("surpreenda");
const copyButton = document.getElementById("copiar");
const favoriteButton = document.getElementById("favoritar");
const searchInput = document.getElementById("searchInput");
const resultDiv = document.getElementById("result");
const feedbackDiv = document.getElementById("feedback");
const totalSpan = document.getElementById("total");
const guardadosSection = document.getElementById("guardados");
const guardadosLista = document.getElementById("guardadosLista");
const explorar = document.getElementById("explorar");
const filtroCategoria = document.getElementById("filtroCategoria");
const grade = document.getElementById("grade");

const TIMEOUT_MS = 10000;
const FAVORITOS_KEY = "bompliments:favoritos";
let itemAtual = null;
let feedbackTimer = null;

button.addEventListener("click", buscarElogio);
surpriseButton.addEventListener("click", surpreender);
copyButton.addEventListener("click", copiarMensagem);
favoriteButton.addEventListener("click", alternarFavorito);
searchInput.addEventListener("keydown", (evento) => {
  if (evento.key === "Enter") {
    evento.preventDefault();
    buscarElogio();
  }
});
explorar.addEventListener("toggle", carregarGrade);
filtroCategoria.addEventListener("change", carregarGrade);

async function requestJson(url) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const resposta = await fetch(url, { signal: controller.signal });
    const dados = await resposta.json().catch(() => ({}));
    if (!resposta.ok) {
      const erro = new Error(dados.erro || dados.message || "Elogio não encontrado");
      erro.dados = dados;
      throw erro;
    }
    return dados;
  } catch (erro) {
    if (erro.name === "AbortError") {
      throw new Error("O servidor demorou demais pra responder. Tenta de novo?");
    }
    if (erro instanceof TypeError) {
      throw new Error("Erro ao conectar com o servidor. O Flask tá rodando?");
    }
    throw erro;
  } finally {
    clearTimeout(timeoutId);
  }
}

function setLoading(ativo) {
  button.disabled = ativo;
  surpriseButton.disabled = ativo;
  if (ativo) {
    resultDiv.textContent = "Buscando elogio... ⏳";
  }
}

function mostrarResultado(item) {
  itemAtual = item;
  resultDiv.textContent = item.mensagem;
  copyButton.hidden = false;
  favoriteButton.hidden = false;
  favoriteButton.textContent = favoritos().includes(item.id) ? "❤️" : "♡";
}

function mostrarErro(mensagem) {
  itemAtual = null;
  resultDiv.textContent = mensagem;
  copyButton.hidden = true;
  favoriteButton.hidden = true;
}

function feedback(texto) {
  feedbackDiv.textContent = texto;
  clearTimeout(feedbackTimer);
  feedbackTimer = setTimeout(() => {
    feedbackDiv.textContent = "";
  }, 2000);
}

async function buscarElogio() {
  const bruto = searchInput.value.trim();
  const id = Number(bruto);
  if (!bruto || !Number.isInteger(id) || id < 1) {
    mostrarErro("Digite um ID válido");
    return;
  }

  setLoading(true);
  try {
    mostrarResultado(await requestJson(`/api/v1/elogios/${id}`));
  } catch (erro) {
    mostrarErro(erro.message);
  } finally {
    setLoading(false);
  }
}

async function surpreender() {
  setLoading(true);
  try {
    mostrarResultado(
      await requestJson("/api/v1/elogios/aleatorio?chat_id=web&canal=web")
    );
  } catch (erro) {
    mostrarErro(erro.message);
  } finally {
    setLoading(false);
  }
}

async function copiarMensagem() {
  if (!itemAtual) return;

  // navigator.clipboard não existe em HTTP sem TLS ou em contextos sem HTTPS.
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(itemAtual.mensagem);
      feedback("Copiado ✔");
      return;
    } catch {
      // Tenta o fallback legado abaixo.
    }
  }

  const area = document.createElement("textarea");
  area.value = itemAtual.mensagem;
  area.readOnly = true;
  area.hidden = true;
  document.body.appendChild(area);
  area.select();
  const copiou = document.execCommand("copy");
  area.remove();
  feedback(copiou ? "Copiado ✔" : "Não foi possível copiar. Tenta selecionar o texto.");
}

function favoritos() {
  try {
    const salvos = JSON.parse(localStorage.getItem(FAVORITOS_KEY) || "[]");
    return Array.isArray(salvos) ? salvos : [];
  } catch {
    return [];
  }
}

function salvarFavoritos(ids) {
  localStorage.setItem(FAVORITOS_KEY, JSON.stringify(ids));
}

function alternarFavorito() {
  if (!itemAtual) return;
  const salvos = favoritos();
  const posicao = salvos.indexOf(itemAtual.id);
  if (posicao === -1) {
    salvos.push(itemAtual.id);
  } else {
    salvos.splice(posicao, 1);
  }
  salvarFavoritos(salvos);
  favoriteButton.textContent = posicao === -1 ? "❤️" : "♡";
  carregarGuardados();
}

async function carregarGuardados() {
  const ids = favoritos();
  guardadosLista.replaceChildren();
  guardadosSection.hidden = ids.length === 0;
  if (!ids.length) return;

  const resultados = await Promise.allSettled(
    ids.map((id) => requestJson(`/api/v1/elogios/${id}`))
  );
  resultados.forEach((res) => {
    if (res.status !== "fulfilled") return;
    const li = document.createElement("li");
    const botao = document.createElement("button");
    botao.type = "button";
    botao.textContent = res.value.mensagem;
    botao.addEventListener("click", () => mostrarResultado(res.value));
    li.appendChild(botao);
    guardadosLista.appendChild(li);
  });
}

async function carregarTotal() {
  try {
    const dados = await requestJson("/healthz");
    totalSpan.textContent = `${dados.total} elogios disponíveis`;
    searchInput.max = String(dados.total);
    searchInput.placeholder = `Número de 1 a ${dados.total}`;
  } catch {
    totalSpan.textContent = "Total indisponível";
  }
}

let gradeCache = null;

async function carregarGrade() {
  if (!explorar.open) return;
  const categoria = filtroCategoria.value;

  try {
    if (!gradeCache || gradeCache.categoria !== categoria) {
      grade.replaceChildren("Carregando... ⏳");
      const query = new URLSearchParams({ limite: "100" });
      if (categoria) query.set("categoria", categoria);
      gradeCache = {
        categoria,
        dados: await requestJson(`/api/v1/elogios?${query}`),
      };
    }

    const dados = gradeCache.dados;
    grade.replaceChildren();
    dados.itens.forEach((item) => {
      const botao = document.createElement("button");
      botao.type = "button";
      botao.className = "grade-item";
      botao.textContent = item.mensagem;
      botao.addEventListener("click", () => mostrarResultado(item));
      grade.appendChild(botao);
    });
    if (!dados.itens.length) grade.textContent = "Nenhum elogio nesta categoria.";
  } catch (erro) {
    grade.textContent = erro.message;
  }
}

carregarTotal();
carregarGuardados();
