// Ditado da ação (cartão 211): o microfone no campo da missão, no lugar do antigo "?". Usa o reconhecimento de voz do
// próprio navegador (Web Speech API, pt-BR): grátis, sem servidor e sem chave. O app.js só baixa este módulo quando o
// navegador tem a API; sem ela, o botão nem existe e o campo fica como sempre foi.
//
// Regras: o texto ditado cai no campo para o jogador conferir e NUNCA é enviado sozinho (quem envia é o "Agir"). Ditar
// com texto no campo acrescenta no fim, sem apagar o que já foi digitado. Tocar de novo para; o fim da fala também
// para. Erro (microfone negado, silêncio, sem internet) vira um aviso curto e o campo segue normal para digitar.

const ICONE = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="2" ' +
  'stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>';
export const OUVINDO = "Pode falar: o texto cai aqui para você conferir.";
export const AVISOS = {
  "not-allowed": "Sem acesso ao microfone. Libere nas permissões do navegador ou escreva a ação.",
  "service-not-allowed": "Sem acesso ao microfone. Libere nas permissões do navegador ou escreva a ação.",
  "audio-capture": "Nenhum microfone encontrado. Escreva a ação.",
  "no-speech": "Não ouvi nada. Toque no microfone e fale de novo.",
  network: "O ditado precisa de internet. Escreva a ação.",
};
const AVISO_OUTRO = "O ditado falhou. Toque de novo ou escreva a ação.";

// O que o navegador oferece: a classe do reconhecimento ou null.
export function reconhecedorDoNavegador(janela) {
  return (janela && (janela.SpeechRecognition || janela.webkitSpeechRecognition)) || null;
}

// Junta o que já estava no campo com o que foi falado: um espaço entre os dois, maiúscula no começo de frase, sem passar
// do limite do campo.
export function juntar(base, falado, limite) {
  let fala = String(falado || "").trim();
  if (!fala) return base;
  if (!base.trim() || /[.!?]\s*$/.test(base)) fala = fala.charAt(0).toLocaleUpperCase("pt-BR") + fala.slice(1);
  const texto = base && !/\s$/.test(base) ? base + " " + fala : base + fala;
  return limite > 0 ? texto.slice(0, limite) : texto;
}

// avisar(texto, "erro"): o aviso curto acima do campo (envioDeAcao.mostrar, do acao.js); avisar("") apaga.
// opcoes (testes): campo (o #texto), antesDe (o "Agir": o microfone entra logo antes dele) e Reconhecimento (a classe
// da API, dublê nos testes). Sem opcoes, vêm da página.
export function montar(avisar, opcoes = {}) {
  const pagina = typeof document !== "undefined" ? document : null;
  const campo = opcoes.campo || (pagina && pagina.querySelector("#texto"));
  const antesDe = opcoes.antesDe || (pagina && pagina.querySelector("#acao button[type=submit]"));
  const Reconhecimento = opcoes.Reconhecimento || reconhecedorDoNavegador(typeof window !== "undefined" ? window : null);
  if (!Reconhecimento || !campo || !antesDe) return null;
  const doc = campo.ownerDocument;
  const botao = doc.createElement("button");
  botao.type = "button";
  botao.className = "acao-ditar";
  botao.setAttribute("aria-label", "Ditar a ação");
  botao.setAttribute("aria-pressed", "false");
  botao.title = "Ditar a ação";
  botao.innerHTML = ICONE;
  antesDe.before(botao);

  let rec = null;
  let base = "";
  let placeholder = campo.placeholder;

  function marcar(ouvindo) {
    botao.setAttribute("aria-pressed", ouvindo ? "true" : "false");
    if (ouvindo) {
      placeholder = campo.placeholder;
      campo.placeholder = OUVINDO;
    } else {
      campo.placeholder = placeholder;
    }
  }

  function escrever(evento) {
    let falado = "";
    for (let i = 0; i < evento.results.length; i += 1) falado += evento.results[i][0].transcript;
    campo.value = juntar(base, falado, campo.maxLength);
    // O rascunho da missão (acao.js) acompanha o campo pelo "input".
    campo.dispatchEvent(new doc.defaultView.Event("input", { bubbles: true }));
  }

  // Tocar de novo: para de ouvir e o que já foi falado fica no campo.
  function parar() {
    if (rec) rec.stop();
  }

  // "Agir" com o microfone aberto: descarta o resto da fala, para nada reescrever o campo depois do envio.
  function cancelar() {
    if (!rec) return;
    rec.onresult = null;
    rec.abort();
  }

  function comecar() {
    rec = new Reconhecimento();
    rec.lang = "pt-BR";
    rec.interimResults = true;
    rec.continuous = false;
    rec.maxAlternatives = 1;
    base = campo.value;
    rec.onresult = escrever;
    rec.onerror = (evento) => {
      if (evento.error === "aborted") return;
      avisar(AVISOS[evento.error] || AVISO_OUTRO, "erro");
    };
    rec.onend = () => {
      rec = null;
      marcar(false);
    };
    try {
      rec.start();
    } catch (_e) {
      rec = null;
      avisar(AVISO_OUTRO, "erro");
      return;
    }
    avisar("");
    marcar(true);
  }

  botao.addEventListener("click", () => (rec ? parar() : comecar()));
  if (campo.form) campo.form.addEventListener("submit", cancelar);
  return { botao, parar, cancelar, ouvindo: () => Boolean(rec) };
}
