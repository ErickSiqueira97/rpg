// Hub de Técnicas (Heróis › Técnicas), mobile primeiro: mão (deck) no topo, trilha em constelação,
// técnicas como cartas, detalhe em folha inferior (celular) ou painel fixo (desktop) e mestres com retrato.
// Plano e decisões: docs/ux/hub-tecnicas.md. A moldura é a mesma do inventário (P.medalha, ART-BIBLE).
// Nada aqui decide regra: números, estados e limites vêm prontos de estado_tecnicas (app/techniques.py).
(function () {
  // Auditoria de UX (A11): "1 Runa", "2 Runas" (antes saía "1 Runas").
  function rotuloRunas(n) {
    return n + (Number(n) === 1 ? " Runa" : " Runas");
  }
  // Cartão 200 (R1): "Falta 1 Runa", "Faltam 2 Runas" (antes saía "Faltam 1 Runa").
  function faltamRunas(n) {
    return (Number(n) === 1 ? "falta " : "faltam ") + rotuloRunas(n);
  }
  const maiuscula = (t) => t.charAt(0).toUpperCase() + t.slice(1);
  const NS = "http://www.w3.org/2000/svg";
  const P = () => window.rpgInventario.pecas;

  // ------------------------------------------------------------------ textos fixos
  const SELO_ESTADO = {
    preparada: "No deck", aprendida: "Aprendida", descoberta: "Descoberta",
    bloqueada: "Bloqueada", sem_pergaminho: "Não aprendida", outra_via: "Outra Via",
  };
  const FILTROS = [["todas", "Todas"], ["espadas", "Ataque"], ["paus", "Defesa"], ["ouros", "Magia"], ["copas", "Suporte"]];
  const ORDEM_ESTADO = { preparada: 0, aprendida: 1, descoberta: 2, bloqueada: 3, sem_pergaminho: 4 };
  const ABREV = { forca: "For", agilidade: "Agi", vigor: "Vig", percepcao: "Per", intelecto: "Int", essencia: "Ess" };
  const DANO = {
    fogo: "fogo", frio: "frio", eletrico: "elétrico", acido: "ácido", trovao: "trovão", necrotico: "necrótico",
    psiquico: "psíquico", radiante: "radiante", energia: "energia", cortante: "cortante", perfurante: "perfurante",
    contundente: "contundente", veneno: "veneno",
  };
  const ICONES = {
    acao: "M13 2 L4 14 L10 14 L9 22 L18 10 L12 10 Z",
    reacao: "M12 3 A9 9 0 1 0 21 12 L18 12 A6 6 0 1 1 12 6 L12 9 L17 4.5 L12 0 Z",
    alcance: "M12 2 A10 10 0 1 0 12.01 2 Z M12 5 A7 7 0 1 1 11.99 5 Z M12 8.5 A3.5 3.5 0 1 0 12.01 8.5 Z",
    cadeado: "M7 10 V7 A5 5 0 0 1 17 7 V10 H18.5 V21 H5.5 V10 Z M9.2 10 H14.8 V7 A2.8 2.8 0 0 0 9.2 7 Z",
    check: "M5 12.5 L9.5 17 L19 7.5",
    busca: "M10.5 4 A6.5 6.5 0 1 0 10.51 4 Z M15.5 15.5 L21 21",
    mais: "M12 5 V19 M5 12 H19",
  };

  // Glifos provisórios das técnicas sem gravura própria (TODO arte, docs/arte/TODO-arte-tecnicas.md):
  // traço 24×24 no mesmo desenho dos ícones do inventário, um por técnica (static/img/tecnicas/manifesto.json),
  // para duas técnicas diferentes nunca terem o mesmo ícone. Não são arte final.
  const GLIFOS = {
    vento: "M3 7 Q11 3 17 6 Q21 8 19 11 Q17 13 15 11 M3 12 Q11 9 21 13 M3 17 Q10 14 16 17 Q19 19 17 21",
    selo_fogo: "M12 3 A9 9 0 1 0 12.01 3 Z M12 7 Q16 11 15 14 Q14 17 12 17 Q9 17 9 14 Q9 12 11 10 Q11 13 12.5 13 Q13 10 12 7 Z",
    respiro: "M12 3 L12 10 M12 10 Q8 7 6 9 Q3 12 4 17 Q5 21 9 20 Q11 19 11 15 L11 11 Z M12 10 Q16 7 18 9 Q21 12 20 17 Q19 21 15 20 Q13 19 13 15 L13 11 Z",
    punho: "M6 11 L6 8 Q6 6 8 6 L16 6 Q18 6 18 8 L18 15 Q18 20 13 20 L10 20 Q6 20 6 16 Z M9 6 L9 11 M12 6 L12 11 M15 6 L15 11 M6 11 L12 11 Q13 13 11 14 L8 14",
    impacto: "M12 2 L14 8 L20 5 L16 10 L22 12 L16 14 L20 19 L14 16 L12 22 L10 16 L4 19 L8 14 L2 12 L8 10 L4 5 L10 8 Z M12 9 A3 3 0 1 0 12.01 9 Z",
    bigorna: "M3 7 L17 7 Q21 7 21 10 L15 11 L15 15 L18 18 L6 18 L9 15 L9 11 Q4 11 3 7 Z M5 21 L19 21",
    gotas: "M8 3 Q12 9 12 12 Q12 15 8 15 Q4 15 4 12 Q4 9 8 3 Z M16 9 Q20 14 20 16.5 Q20 19.5 16.5 19.5 Q13 19.5 13 16.5 Q13 14 16 9 Z M9 18 Q10.5 20.5 9 21.5 Q7.5 20.5 9 18 Z",
    estaca: "M12 2 L16 17 L8 17 Z M12 2 L12 17 M3 21 L7 17 L17 17 L21 21 Z M9.5 11 L14.5 11",
    agulha: "M19 3 L6 16 L5 19 L8 18 L21 5 Z M17.5 4.5 L19.5 6.5 M5 19 Q2 17 4 14 Q7 11 10 14 Q13 17 16 14 Q19 11 21 13",
    mao_rancor: "M7 21 L7 12 L5 9 Q4 7 6 7 L8 9 L8 4 Q8 3 9 3 Q10 3 10 4 L10 9 L10 3 Q10 2 11.5 2 Q13 2 13 3 L13 9 L13 4 Q13 3 14.5 3 Q16 3 16 4 L16 10 L16 6 Q16 5 17.5 5 Q19 5 19 6 L19 14 Q19 21 13 21 Z M10 14 Q12 12 14 14 Q12 17 10 14 Z",
    grito: "M3 9 Q3 5 7 5 Q11 5 11 9 L11 13 Q11 17 7 17 Q3 17 3 13 Z M5 11 Q7 9 9 11 Q7 14 5 11 Z M14 8 Q16 11 14 14 M17 6 Q20 11 17 16 M20 4 Q24 11 20 18",
    casca: "M12 3 Q20 5 20 13 Q20 20 12 21 Q4 20 4 13 Q4 5 12 3 Z M12 3 L12 21 M8 5 Q6 12 8 20 M16 5 Q18 12 16 20 M4.5 11 L19.5 11",
    chama: "M12 2 Q18 8 17.5 14 Q17 20 12 21 Q7 20 6.5 15 Q6 11 9 8 Q9 12 11 13 Q10 7 12 2 Z M12 21 Q9.5 19 10.5 16 Q11.5 14 12 12 Q14.5 15 14 18 Q13.5 20 12 21 Z",
    sol: "M12 7 A5 5 0 1 0 12.01 7 Z M12 1 L12 4 M12 20 L12 23 M1 12 L4 12 M20 12 L23 12 M4.2 4.2 L6.3 6.3 M17.7 17.7 L19.8 19.8 M4.2 19.8 L6.3 17.7 M17.7 6.3 L19.8 4.2",
    cruz: "M9.5 3 L14.5 3 L14.5 9.5 L21 9.5 L21 14.5 L14.5 14.5 L14.5 21 L9.5 21 L9.5 14.5 L3 14.5 L3 9.5 L9.5 9.5 Z",
    bala: "M4 9 L13 9 Q20 9 21 12 Q20 15 13 15 L4 15 Z M7 9 L7 15 M10 9 L10 15 M1 10 L3 10 M1 14 L3 14 M0.5 12 L3 12",
    bomba: "M11 8 A7 7 0 1 0 11.01 8 Z M14.5 9 L17 6.5 M17 6.5 Q18 3 21 4 M19.5 2 L20.5 1 M22 5.5 L23 5 M8 12 Q9 10.5 11 10.5",
    placa: "M4 5 L20 5 L20 19 L4 19 Z M7 8 A1 1 0 1 0 7.01 8 Z M17 8 A1 1 0 1 0 17.01 8 Z M7 16 A1 1 0 1 0 7.01 16 Z M17 16 A1 1 0 1 0 17.01 16 Z M9 12 L15 12",
    garras: "M5 3 Q11 10 8 21 Q10 12 6 3 Z M10 2 Q17 10 13 21 Q15 11 11 2 Z M15 3 Q22 10 18 20 Q20 11 16 3 Z",
    dreno: "M9 4 Q14 11 14 14 Q14 18 9 18 Q4 18 4 14 Q4 11 9 4 Z M14 12 L21 12 M18 9 L21 12 L18 15 M16 19 Q19 21 21 18",
    coracao: "M12 20 Q3 14 3 9 Q3 4 7.5 4 Q10.5 4 12 7 Q13.5 4 16.5 4 Q21 4 21 9 Q21 14 12 20 Z M7 11 L10 11 L11 9 L13 14 L14 11 L17 11",
    pimenta: "M14 6 Q20 7 19 13 Q18 19 8 21 Q4 21 6 19 Q11 17 12 12 Q12.5 7 14 6 Z M14 6 Q14 3 17 2 M13 6 Q15 4.5 17 6",
    tigela: "M3 11 L21 11 Q21 18 14 20 L10 20 Q3 18 3 11 Z M9 20 L8 22 L16 22 L15 20 M9 8 Q8 6 9 4 M12 8 Q11 6 12 4 M15 8 Q14 6 15 4",
    prato: "M13 6 A7 7 0 1 0 13.01 6 Z M13 9 A4 4 0 1 0 13.01 9 Z M3 3 L3 9 Q3 11 4.5 11 L4.5 21 M1.5 3 L1.5 8 M6 3 L6 8 Q6 10 4.5 11",
    raio: "M14 2 L5 13 L11 13 L9 22 L19 9 L13 9 Z",
    explosao: "M12 9 A3 3 0 1 0 12.01 9 Z M12 5.5 A6.5 6.5 0 0 1 18.5 12 M12 18.5 A6.5 6.5 0 0 1 5.5 12 M3 3 L7 5.5 L5 6.5 Z M21 21 L17 18.5 L19 17.5 Z M21 3 L18.5 7 L17.5 5 Z M3 21 L5.5 17 L6.5 19 Z",
    tempestade: "M6 10 Q6 5 11 5 Q14 3 17 6 Q21 6 21 10 Q21 13 17 13 L7 13 Q4 13 6 10 Z M12 13 L9 18 L12 18 L10 22",
    vendaval: "M4 20 L18 4 L20 6 L6 22 Z M18 4 L21 2 M14 18 Q20 18 20 13 Q20 10 17 10 Q15 10 15 12",
    sol_nascente: "M2 17 L22 17 M6 17 A6 6 0 0 1 18 17 M12 6 L12 9 M5 9 L7 11 M19 9 L17 11 M2 21 L22 21",
    partemuros: "M3 4 L11 4 L11 8 L3 8 Z M3 8 L7 8 L7 12 L3 12 Z M7 8 L11 8 L11 12 M13 12 L19 12 Q21 12 21 14 L21 19 Q21 21 19 21 L14 21 Q12 21 12 19 Z M15 12 L15 15 M18 12 L18 15",
    couraca: "M5 4 L9 3 Q12 6 15 3 L19 4 L20 10 Q19 18 12 21 Q5 18 4 10 Z M12 7 L12 20 M7 10 L17 10",
    sismo: "M2 14 L22 14 M8 14 L10 17 L8 19 L11 22 M15 14 L14 17 L16 20 M4 10 Q8 6 12 10 Q16 6 20 10 M7 6 Q12 2 17 6",
    bola_brasa: "M12 10 A6 6 0 1 0 12.01 10 Z M7 7 Q6 3 9 2 Q9 5 11 4 Q12 1 15 2 Q14 5 17 6",
    muralha: "M3 21 L5 9 L8 21 Z M8 21 L11 5 L14 21 Z M14 21 L17 8 L20 21 Z M2 21 L22 21",
    cadeia: "M3 7 A3 3 0 1 0 3.01 7 Z M11 12 A3 3 0 1 0 11.01 12 Z M19 17 A3 3 0 1 0 19.01 17 Z M6 7 L8 12 M14 12 L16 17 M18 2 L15 7 L18 7 L15 11",
    pedra: "M12 2 L20 6 L19 15 L12 22 L5 15 L4 6 Z M8 8 L11 11 L9 15 M15 7 L14 12 L17 14",
    fenda: "M2 12 L22 12 M5 12 Q12 22 19 12 M8 12 L9 15 L10 12 M12 12 L13 16 L14 12 M16 12 L16.5 14 L17 12",
    dissolucao: "M9 2 L15 2 M10 2 L10 8 L5 16 Q4 19 7 19 L17 19 Q20 19 19 16 L14 8 L14 2 M8 19 Q8 22 9 22 M15 19 Q15 23 16 23 M7 14 L17 14",
    culpa: "M12 2 L12 8 M10 4 L14 4 M10 8 L14 8 L18 20 L6 20 Z M9 15 L15 15",
    coro: "M4 6 Q4 3 7 3 Q10 3 10 6 Q10 10 7 11 Q4 10 4 6 Z M14 6 Q14 3 17 3 Q20 3 20 6 Q20 10 17 11 Q14 10 14 6 Z M9 14 Q9 11 12 11 Q15 11 15 14 Q15 18 12 19 Q9 18 9 14 Z M6 7 L6 9 M16 7 L16 9 M11 15 L11 17",
    sentenca: "M4 8 L12 4 L14 8 L6 12 Z M9 6 L17 20 M14 18 L20 18 L20 21 L14 21 Z",
    bencao: "M3 13 Q3 19 12 20 Q21 19 21 13 Q17 15 12 15 Q7 15 3 13 Z M12 4 L12 11 M8.5 7.5 L15.5 7.5",
    coluna: "M9 2 L15 2 L17 20 L7 20 Z M4 22 L20 22 M12 6 L12 16",
    milagre: "M6 21 L6 6 Q6 2 12 2 Q18 2 18 6 L18 21 Z M9 21 L9 9 Q9 6 12 6 Q15 6 15 9 L15 21 M12 10 L12 18",
    torreta: "M8 9 L20 7 L20 11 L8 12 Z M10 12 L6 21 M10 12 L14 21 M10 12 L10 21 M4 10 L8 10",
    bobinas: "M8 4 L16 4 M8 20 L16 20 M8 6 Q16 7 8 8 Q16 9 8 10 Q16 11 8 12 Q16 13 8 14 Q16 15 8 16 Q16 17 8 18 M4 8 L2 10 M20 14 L22 12",
    bombarda: "M4 20 L10 20 L12 16 L6 16 Z M8 16 L18 6 L21 9 L11 19 M20 3 Q22 2 22 4",
    sede: "M4 6 L20 6 Q20 12 12 12 Q4 12 4 6 Z M8 6 L9 12 L10 6 M14 6 L15 12 L16 6 M9 14 Q10 17 9 18 Q8 17 9 14 M15 14 Q16 17 15 18 Q14 17 15 14",
    incansavel: "M12 21 Q3 15 3 9 Q3 4 7.5 4 Q10.5 4 12 7 Q13.5 4 16.5 4 Q21 4 21 9 Q21 15 12 21 Z M8 10 Q12 14 16 10 Q12 6 8 10",
    furia: "M3 12 Q12 4 21 12 Q12 20 3 12 Z M12 10 A2 2 0 1 0 12.01 10 Z M5 3 L8 7 M10 2 L11 6 M15 3 L14 7",
    banquete: "M2 12 L22 12 M5 12 L5 21 M19 12 L19 21 M7 9 Q7 5 10 5 Q13 5 13 9 Z M16 4 L16 9 M15 4 L15 6 M17 4 L17 6",
    pimenta_dragao: "M10 8 Q4 10 5 16 Q6 21 10 20 Q11 14 14 11 Q13 8 10 8 Z M10 8 Q10 5 13 4 M15 10 Q18 8 21 9 Q19 10 21 12 Q18 12 16 13",
    prato_mestre: "M3 17 L21 17 M5 17 Q5 9 12 9 Q19 9 19 17 M12 9 L12 7 M10 6 L14 6 M2 20 L22 20",
    rajada: "M3 6 L15 6 M11 3 L15 6 L11 9 M3 12 L19 12 M15 9 L19 12 L15 15 M3 18 L15 18 M11 15 L15 18 L11 21",
    barreira: "M12 3 L20 7.5 L20 16.5 L12 21 L4 16.5 L4 7.5 Z M12 8 L16 10.5 L16 13.5 L12 16 L8 13.5 L8 10.5 Z",
    torrente: "M2 9 Q8 7 14 9 Q20 11 22 9 M2 12 Q8 10 14 12 Q20 14 22 12 M2 15 Q8 13 14 15 Q20 17 22 15 M2 6 L2 18",
    cristal: "M12 2 L17 9 L12 22 L7 9 Z M7 9 L17 9 M12 2 L12 22 M4 14 L7 12 M20 14 L17 12",
    mao_sombra: "M7 21 L7 12 Q7 10 9 10 L9 5 Q9 3 10.5 3 Q12 3 12 5 L12 9 L12 4 Q12 2.5 13.5 2.5 Q15 2.5 15 4 L15 10 Q17 9 18 11 L16 17 Q15 21 11 21 Z M4 6 Q6 4 8 6 M16 18 Q19 20 21 18",
    aurora: "M2 18 L22 18 M5 18 A7 7 0 0 1 19 18 M12 4 L12 8 M5 8 L7.5 10.5 M19 8 L16.5 10.5 M2 13 L5 13.5 M22 13 L19 13.5",
    sol_julgador: "M12 7 A5 5 0 1 0 12.01 7 Z M12 2 L12 4 M12 20 L12 22 M2 12 L4 12 M20 12 L22 12 M5 5 L6.5 6.5 M17.5 17.5 L19 19 M19 5 L17.5 6.5 M6.5 17.5 L5 19 M12 10 L12 14 M10 12 L14 12",
    // SRD 5.2.1, Etapa 4, Lote M1 (os truques): glifos provisórios, um por técnica.
    brasa: "M4 21 L4 15 Q4 12 7 12 L17 12 Q20 12 20 15 L20 21 M12 2 Q16 6 15.5 8.5 Q15 11 12 11 Q9 11 8.5 8.5 Q8 6 10.5 4 Q10.5 7 12 7.5 Q12.5 5 12 2 Z",
    estalo: "M12 9 A3 3 0 1 0 12.01 9 Z M12 2 L12 6 M12 18 L12 22 M2 12 L6 12 M18 12 L22 12 M5 5 L8 8 M16 16 L19 19 M19 5 L16 8 M8 16 L5 19",
    geada: "M12 2 L12 22 M3.3 7 L20.7 17 M3.3 17 L20.7 7 M10 4 L12 6 L14 4 M10 20 L12 18 L14 20 M4 10 L6 11 L5 13 M20 14 L18 13 L19 11",
    escarnio: "M4 4 Q12 1 20 4 Q21 13 12 21 Q3 13 4 4 Z M7 9 L10 8 M14 8 L17 9 M7 14 Q12 18 17 13 Q12 15 7 14 Z",
    rumo: "M12 2 A10 10 0 1 0 12.01 2 Z M12 5 L14.5 12 L12 19 L9.5 12 Z M9.5 12 L14.5 12",
    toque_bobina: "M5 21 L5 13 Q5 11 7 11 L7 7 Q7 6 8 6 Q9 6 9 7 L9 11 L13 11 Q15 11 15 13 L15 21 M17 2 L14 7 L18 7 L15 12",
    peconha: "M4 4 Q8 3 9 7 L10 12 L7 10 Z M12 9 Q15 13 15 15 Q15 17.5 12.5 17.5 Q10 17.5 10 15 Q10 13 12 9 Z M17 13 Q19 16 19 17.5 Q19 19.5 17 19.5 Q15 19.5 15 17.5 Q15 16 17 13 Z M20 6 L22 5 M18 9 L21 9",
    madeira: "M16 2 L20 6 L8 18 L5 21 L3 19 L6 16 Z M12 10 L14 12 M9 13 L11 15 M15 5 Q13 3 11 5",
    fagulha: "M12 2 L13.5 10.5 L22 12 L13.5 13.5 L12 22 L10.5 13.5 L2 12 L10.5 10.5 Z M18 4 L19 6 L21 6.5 L19 7 L18 9 L17 7 L15 6.5 L17 6 Z",
    alvo: "M12 3 A9 9 0 1 0 12.01 3 Z M12 7 A5 5 0 1 0 12.01 7 Z M12 11 A1 1 0 1 0 12.01 11 Z M12 12 L21 3 M18 3 L21 3 L21 6",
    amparo: "M12 2 L20 5 Q20 15 12 22 Q4 15 4 5 Z M12 8 L12 16 M8 12 L16 12",
    gole: "M5 9 L17 9 L16 20 Q16 21 15 21 L7 21 Q6 21 6 20 Z M17 11 Q21 11 20.5 14 Q20 17 16.5 17 M9 2 Q8 4 9 6 M12 2 Q11 4 12 6 M15 2 Q14 4 15 6",
    lanterna: "M9 2 L15 2 M12 2 L12 5 M8 5 L16 5 L17 18 L7 18 Z M7 18 L17 18 L16 21 L8 21 Z M12 9 Q14 11 13.5 13 Q13 15 12 15 Q11 15 10.5 13 Q10 11 12 9 Z",
    maos_oficio: "M3 21 L11 13 M9 11 L13 15 M14 3 Q19 2 21 6 L18 6 L17 9 L20 10 Q18 14 14 12 L11 15 L9 13 L12 10 Q10 6 14 3 Z",
    folha: "M4 20 Q4 6 20 4 Q19 18 6 19 Z M4 20 L13 11 M9 15 L9 11 M12 12 L15 12",
    // SRD 5.2.1, Etapa 4, Lote M2 (círculo 1): glifos provisórios, um por técnica.
    onda_choque: "M4 10 L8 10 L8 14 L4 14 Z M10 7 Q13 12 10 17 M14 5 Q18 12 14 19 M18 3 Q23 12 18 21",
    bagas: "M8 11 A3 3 0 1 0 8.01 11 Z M16 11 A3 3 0 1 0 16.01 11 Z M12 17 A3 3 0 1 0 12.01 17 Z M12 8 L12 3 Q16 2 18 5 Q15 7 12 5",
    graxa: "M4 13 L14 13 L14 21 L4 21 Z M14 15 L19 10 L21 11 L16 17 Z M7 13 L7 10 L11 10 L11 13 M20 14 Q21 16 20.5 17 Q20 18 19.5 17 Q19 16 20 14 Z",
    lume: "M12 2 Q15 5 14 8 Q13 10 12 10 Q11 10 10 8 Q9 5 12 2 Z M12 10 L12 13 M3 15 Q7 13 12 16 Q17 13 21 15 L19 20 Q12 18 5 20 Z",
    selo_golpe: "M18 2 L22 2 L22 6 L9 19 L5 15 Z M5 15 L3 17 L7 21 L9 19 M14 7 A3 3 0 1 0 14.01 7 Z M2 21 L4 19",
    dardos: "M3 7 L15 7 M12 4 L15 7 L12 10 M5 12 L19 12 M16 9 L19 12 L16 15 M3 17 L15 17 M12 14 L15 17 L12 20",
    olho_torto: "M2 13 Q12 5 22 13 Q12 21 2 13 Z M12 10 A3 3 0 1 0 12.01 10 Z M4 6 L11 8 M13 8 L20 4",
    nausea: "M2 12 L7 12 M7 12 Q7 6 12 6 Q17 6 17 11 Q17 15 13 15 Q10 15 10 12 Q10 10 12 10 M17 11 L22 11",
    raizes: "M12 2 L12 12 M12 12 Q6 13 4 20 M12 12 Q18 13 20 20 M12 12 L12 21 M8 15 Q6 16 5 14 M16 15 Q18 16 19 14",
    esfera: "M12 3 A9 9 0 1 0 12.01 3 Z M4 9 Q12 12 20 9 M3.5 14 Q12 17 20.5 14 M7 5 Q12 7 17 5",
    casaca: "M8 3 L12 6 L16 3 L21 7 L18 10 L18 21 L6 21 L6 10 L3 7 Z M12 6 L12 21 M10 11 L10.01 11 M10 15 L10.01 15",
    bicho: "M6 9 L5 3 L9 6 Q12 5 15 6 L19 3 L18 9 Q20 14 12 20 Q4 14 6 9 Z M9 11 L9.01 11 M15 11 L15.01 11 M11 15 L12 16 L13 15",
    sussurro: "M3 12 Q7 9 11 12 Q7 15 3 12 Z M13 8 Q15 9 14 11 Q13 13 15 14 M17 6 Q20 8 18 11 Q16 14 19 17",
    peso: "M9 8 A3 3 0 1 1 15 8 M6 10 L18 10 L21 21 L3 21 Z M10 15 L14 15",
    revide: "M20 7 L8 7 Q3 7 3 12 Q3 17 8 17 L14 17 M17 4 L20 7 L17 10 M16 13 Q19 15 18 18 Q17 21 15 21 Q13 21 13 18 Q13 16 16 13 Z",
    ergue: "M3 4 L21 4 L21 15 L10 15 L5 20 L6 15 L3 15 Z M12 13 L12 7 M9 10 L12 7 L15 10",
    halo: "M6 4 Q12 1 18 4 Q12 7 6 4 Z M12 9 L19 11 Q19 18 12 22 Q5 18 5 11 Z",
    tregua: "M5 2 L5 22 M5 3 Q9 1 12 3 Q15 5 19 3 L19 12 Q15 14 12 12 Q9 10 5 12",
    consagrado: "M12 2 L14 5 L14 15 L10 15 L10 5 Z M7 15 L17 15 M12 15 L12 21 M4 5 L7 7 M20 5 L17 7 M3 11 L7 11 M21 11 L17 11",
    coragem: "M12 21 Q3 14 3 8 Q3 4 7 4 Q10 4 12 7 Q14 4 17 4 Q21 4 21 8 Q21 14 12 21 Z M12 10 Q14 12 13.5 14 Q13 16 12 16 Q11 16 10.5 14 Q10 12 12 10 Z",
    riso: "M10 6 A7 7 0 1 0 10.01 6 Z M6 11 L8 10 L10 11 M10 11 L12 10 L14 11 M6 15 Q10 19 14 15 Z M19 4 A1.5 1.5 0 1 0 19.01 4 Z M21 9 A1 1 0 1 0 21.01 9 Z",
    espinho: "M3 21 Q8 12 12 12 Q17 12 21 3 M7 15 L5 13 M10 12.5 L9 10 M14 11 L15 13.5 M17 8 L19 9 M18 6 L16 5",
    vaga_lume: "M6 6 L7 8 L9 9 L7 10 L6 12 L5 10 L3 9 L5 8 Z M16 4 L16.8 5.5 L18.5 6 L16.8 6.5 L16 8 L15.2 6.5 L13.5 6 L15.2 5.5 Z M14 14 L15 16 L17 17 L15 18 L14 20 L13 18 L11 17 L13 16 Z M20 12 L20.01 12 M8 17 L8.01 17",
    leque: "M12 21 L3 9 Q12 3 21 9 Z M12 21 L8 7 M12 21 L12 6 M12 21 L16 7 M5 7 Q6 4 8 5 M16 5 Q18 4 19 7",
    nevoa: "M3 9 Q5 6 8 9 Q5 12 3 9 Z M10 6 Q14 4 17 6 Q20 8 22 6 M10 10 Q14 8 17 10 Q20 12 22 10 M10 14 Q14 12 17 14 Q20 16 22 14 M6 18 Q10 16 13 18 Q16 20 19 18",
    oculto: "M10 3 A7 7 0 1 0 10.01 3 Z M15 15 L21 21 M5 10 Q10 6 15 10 Q10 14 5 10 Z M10 9 L10.01 9",
    veu: "M12 3 Q19 3 20 12 L20 21 L4 21 L4 12 Q5 3 12 3 Z M8 11 L10 11 M14 11 L16 11 M7 16 Q12 13 17 16",
    criado: "M3 7 L21 7 M6 7 Q6 4 12 4 Q18 4 18 7 M8 21 L8 14 Q8 12 10 12 L10 9 L12 9 L12 12 L14 12 Q16 12 16 14 L16 21",
    despensa: "M8 3 L16 3 L15 6 Q19 9 18 15 Q17 21 12 21 Q7 21 6 15 Q5 9 9 6 Z M12 10 Q14 13 14 14.5 Q14 16.5 12 16.5 Q10 16.5 10 14.5 Q10 13 12 10 Z",
    lebre: "M7 3 L12 3 L12 14 L20 16 L20 21 L5 21 L5 14 Z M12 8 Q17 5 21 6 Q18 8 16 8 Q19 9 20 11 Q16 11 12 10",
    conversa: "M3 4 L21 4 L21 15 L10 15 L5 20 L6 15 L3 15 Z M12 9 A2 2 0 1 0 12.01 9 Z M8 9 L8.01 9 M16 9 L16.01 9 M10 6.5 L10.01 6.5 M14 6.5 L14.01 6.5",
    // SRD 5.2.1, Etapa 4, Lote M3 (círculo 2): glifos provisórios, um por técnica.
    brado: "M3 9 Q6 5 10 9 Q6 13 3 9 Z M12 6 L15 9 L13 11 L17 14 M12 12 L16 17 L14 19 L18 22 M18 3 L20 7 L22 6",
    caldo: "M3 12 L21 12 Q21 20 12 20 Q3 20 3 12 Z M8 20 L16 20 L15 22 L9 22 Z M8 9 Q7 6 9 4 M12 9 Q11 6 13 4 M16 9 Q15 6 17 4",
    rede: "M3 3 L21 3 L21 21 L3 21 Z M3 9 L21 9 M3 15 L21 15 M9 3 L9 21 M15 3 L15 21 M9 9 L9.01 9 M15 15 L15.01 15",
    arma_lume: "M12 2 L14 5 L14 15 L10 15 L10 5 Z M7 15 L17 15 M12 15 L12 19 M5 21 Q12 18 19 21 M4 7 L6 8 M20 7 L18 8",
    turvo: "M8 4 A2 2 0 1 0 8.01 4 Z M8 7 L8 15 M5 10 L11 10 M8 15 L6 21 M8 15 L10 21 M14 7 L14 15 M17 10 L20 10 M14 15 L16 21 M18 6 L18 16",
    riscos: "M3 21 L19 5 M3 21 L21 12 M3 21 L12 3 M17 3 L21 5 L19 7 M20 10 L22 13 L19 14 M10 2 L14 3 L12 5",
    no_garganta: "M8 2 L8 22 M16 2 L16 22 M5 11 Q12 7 19 11 Q12 15 5 11 Z M12 9 L12 13 M10 14 L8 17 M14 14 L16 17",
    sangria: "M3 6 L15 6 Q19 6 19 10 L19 12 M17 16 Q19 19 19 20 Q19 22 17 22 Q15 22 15 20 Q15 19 17 16 Z M6 6 L6 10 M10 6 L10 10",
    casca_cerne: "M12 2 L20 5 Q20 15 12 22 Q4 15 4 5 Z M9 6 Q8 11 10 16 M14 5 Q16 10 14 18 M12 8 L12 13",
    talento: "M12 2 L13.5 5.5 L17 6 L14.5 8.5 L15 12 L12 10 L9 12 L9.5 8.5 L7 6 L10.5 5.5 Z M7 15 L17 15 L17 21 L7 21 Z M10 15 L10 21 M14 15 L14 21",
    empurra: "M2 8 L14 8 Q18 8 18 5 Q18 3 16 3 M2 12 L19 12 Q22 12 22 15 Q22 17 20 17 M2 16 L12 16 Q15 16 15 19 Q15 21 13 21",
    laco: "M7 7 A4 4 0 1 0 7.01 7 Z M17 17 A4 4 0 1 0 17.01 17 Z M10 10 Q12 12 14 14",
    cha: "M4 10 L16 10 L16 15 Q16 20 10 20 Q4 20 4 15 Z M16 12 Q20 12 20 14 Q20 16 16 16 M3 22 L17 22 M10 7 Q9 4 12 2 Q14 5 10 7",
    chapa: "M4 8 L20 8 L20 18 L4 18 Z M7 8 L7 18 M17 8 L17 18 M9 5 Q8 3 10 2 M13 5 Q12 3 14 2 M9 21 Q8 19 10 18 M15 21 Q14 19 16 18",
    gume: "M3 21 L17 7 L21 3 L20 9 L6 21 Z M13 11 Q15 9 17 11 Q15 13 13 11 Z M3 21 L5 19",
    sereno: "M12 3 A9 9 0 1 0 12.01 3 Z M7 10 Q9 12 10 10 M14 10 Q15 12 17 10 M8 15 Q12 17 16 15",
    facho: "M9 2 L15 2 L19 21 L5 21 Z M12 2 L12 21 M3 21 L21 21 M17 4 L17.01 4 M7 5 L7.01 5",
    roda_cura: "M12 3 A9 9 0 1 0 12.01 3 Z M12 8 L12 16 M8 12 L16 12 M5 6 L7 8 M19 6 L17 8 M5 18 L7 16 M19 18 L17 16",
    golpe_aceso: "M4 20 L13 11 M11 9 L15 13 L20 8 L16 4 Z M20 2 L21 4 M22 6 L20 6 M17 1 L17 3",
    halito: "M3 8 L9 6 L12 9 L12 14 L8 16 L3 14 Z M6 10 L6.01 10 M12 10 Q16 8 21 7 M12 12 Q17 12 22 12 M12 14 Q16 16 21 17",
    lamina_brasa: "M12 2 Q17 8 14 14 Q13 17 12 18 Q11 17 10 14 Q7 8 12 2 Z M8 18 L16 18 M12 18 L12 22",
    sem_rastro: "M6 16 Q4 18 6 20 Q8 22 9 19 Q10 16 6 16 Z M10 10 Q8 12 10 14 Q12 15 13 13 Q13 10 10 10 Z M15 5 L15.01 5 M18 3 L18.01 3 M17 7 L17.01 7",
    pe_no_ar: "M8 4 L12 4 L12 11 L17 12 L17 15 L7 15 Z M3 21 L21 21 M6 18 L8 18 M11 18 L13 18 M16 18 L18 18",
    brasa_rolante: "M12 9 A6 6 0 1 0 12.01 9 Z M9 13 Q12 10 15 13 M3 15 L6 15 M2 11 L5 11 M4 19 L7 18",
    agulha_mente: "M12 4 Q19 4 19 11 Q19 16 15 18 L15 21 L8 21 L8 18 Q5 16 5 11 Q5 4 12 4 Z M2 2 L11 11 M11 11 L9 10 M11 11 L10 9",
    copias: "M5 5 A2 2 0 1 0 5.01 5 Z M5 8 L5 16 M12 5 A2 2 0 1 0 12.01 5 Z M12 8 L12 16 M19 5 A2 2 0 1 0 19.01 5 Z M19 8 L19 16 M3 21 L21 21",
    veu_olhos: "M2 12 Q12 4 22 12 Q12 20 2 12 Z M2 10 L22 14 M2 14 L22 10",
    zona_muda: "M6 17 L6 11 Q6 5 12 5 Q18 5 18 11 L18 17 Z M4 17 L20 17 M10 20 L14 20 M3 3 L21 21",
    palavra_mansa: "M3 4 L21 4 L21 15 L10 15 L5 20 L6 15 L3 15 Z M8 12 Q12 6 17 7 Q14 10 9 11",
    breu: "M12 3 A9 9 0 1 0 12.01 3 Z M15 7 Q10 9 10 13 Q10 17 15 18 M6 12 L8 12",
    olhos_abertos: "M2 12 Q12 4 22 12 Q12 20 2 12 Z M12 9 A3 3 0 1 0 12.01 9 Z M12 2 L12 4 M5 4 L6 6 M19 4 L18 6",
    sumir: "M12 3 L12.01 3 M10 4 L10.01 4 M14 4 L14.01 4 M12 8 L12.01 8 M8 10 L8.01 10 M16 10 L16.01 10 M12 13 L12.01 13 M10 18 L10.01 18 M14 18 L14.01 18 M9 21 L9.01 21 M15 21 L15.01 21",
    tamanho: "M5 14 A1.5 1.5 0 1 0 5.01 14 Z M5 16 L5 20 M15 3 A3 3 0 1 0 15.01 3 Z M15 7 L15 15 M11 10 L19 10 M15 15 L12 21 M15 15 L18 21",
    chao_espinhos: "M2 20 L22 20 M3 20 L5 14 L7 20 M8 20 L10 12 L12 20 M13 20 L15 14 L17 20 M18 20 L20 13 L21 20",
    rastro: "M12 3 A9 9 0 1 0 12.01 3 Z M12 6 L14 12 L12 18 L10 12 Z M12 12 L12.01 12",
    verdade: "M12 3 L12 21 M4 7 L20 7 M4 7 L2 13 L6 13 Z M20 7 L18 13 L22 13 Z M8 21 L16 21 M12 4 L12.01 4",
    feicao: "M4 5 Q12 2 20 5 Q20 16 12 21 Q4 16 4 5 Z M12 3 L12 21 M7 10 L10 10 M14 10 L17 10 M7 15 Q9 17 11 15 M13 16 L17 16",
    recado: "M5 8 L19 8 L19 18 L5 18 Z M5 8 L12 14 L19 8 M5 10 Q1 8 2 4 Q5 6 5 8 M19 10 Q23 8 22 4 Q19 6 19 8",
    tranca: "M5 11 L15 11 L15 21 L5 21 Z M7 11 L7 7 Q7 3 10 3 Q13 3 13 7 L13 11 M10 15 L10 17 M17 6 A2 2 0 1 0 17.01 6 Z M19 6 L22 6 M21 6 L21 8",
    abrigo: "M12 2 Q16 12 12 22 Q8 12 12 2 Z M8 17 L12 11 L16 17 Z M12 11 L12 17",
    lume_perene: "M12 2 Q16 6 14 10 Q13 12 12 12 Q11 12 10 10 Q8 6 12 2 Z M12 6 L12 10 M8 14 L16 14 L14 18 L10 18 Z M7 21 L17 21 M12 18 L12 21",
    voz_prende: "M8 12 Q12 9 16 12 Q12 15 8 12 Z M3 5 Q2 8 4 9 M21 5 Q22 8 20 9 M3 19 Q2 16 4 15 M21 19 Q22 16 20 15",
    // SRD 5.2.1, Etapa 4, Lote M4 (círculo 3): glifos provisórios, um por técnica.
    pulso: "M12 21 Q3 14 3 8 Q3 4 7 4 Q10 4 12 7 Q14 4 17 4 Q21 4 21 8 Q21 14 12 21 Z M1 11 L5 11 M1 14 L4 14 M23 11 L19 11",
    fumaca_panela: "M3 13 L21 13 L19 21 L5 21 Z M1 13 L23 13 M7 10 Q5 7 8 5 Q6 3 8 1 M12 10 Q10 7 13 5 Q11 3 13 1 M17 10 Q15 7 18 5",
    descarga: "M3 9 A3 3 0 1 0 3.01 9 Z M6 12 L11 12 L9 15 L15 15 L13 18 L22 18 M2 15 L4 15 M2 18 L4 18",
    guardas_lume: "M12 9 A2 2 0 1 0 12.01 9 Z M12 12 L12 18 M9 14 L15 14 M4 6 Q6 3 5 1 Q8 4 4 6 Z M20 6 Q18 3 19 1 Q16 4 20 6 Z M12 23 Q10 21 12 19 Q14 21 12 23 Z",
    piscante: "M12 3 A2 2 0 1 0 12.01 3 Z M12 6 L12 14 M8 9 L12 9 M12 14 L9 21 M14 9 L14.01 9 M16 9 L16.01 9 M13 17 L13.01 17 M15 21 L15.01 21",
    areia_relogio: "M5 2 L19 2 M5 22 L19 22 M6 2 Q6 9 12 12 Q6 15 6 22 M18 2 Q18 9 12 12 Q18 15 18 22 M12 12 L12 18 M9 20 L15 20",
    praga: "M2 10 L14 10 Q16 10 16 12 Q16 14 14 14 L8 14 M14 10 L14 6 M20 15 Q22 18 22 19 Q22 21 20 21 Q18 21 18 19 Q18 18 20 15 Z",
    servo_osso: "M12 4 A2 2 0 1 0 12.01 4 Z M12 7 L12 16 M9 10 L15 10 M12 16 L9 22 M12 16 L15 22 M15 10 L19 4 M18 3 L20 5",
    mato: "M2 22 L22 22 M4 22 Q3 14 6 8 M7 22 Q8 15 5 10 M10 22 Q9 12 13 5 M13 22 Q15 14 11 9 M17 22 Q16 13 19 6 M20 22 Q21 16 18 11",
    parede_vento: "M4 22 L4 2 M20 22 L20 2 M7 20 Q10 16 7 12 Q4 8 7 4 M12 20 Q15 16 12 12 Q9 8 12 4 M17 20 Q20 16 17 12 Q14 8 17 4",
    colherada: "M8 3 A4 5 0 1 0 8.01 3 Z M10 12 L19 21 M17 4 L17 10 M14 7 L20 7",
    marca_armada: "M2 20 L22 20 M6 17 L12 8 L18 17 Z M12 11 L12 14 M5 6 L7 8 M19 6 L17 8 M12 2 L12 5",
    forro: "M4 4 L20 4 L18 20 L6 20 Z M4 4 L12 9 L20 4 M9 12 Q12 9 15 12 Q13 13 12 16 Q11 13 9 12 Z M3 21 L21 3",
    esperanca: "M7 22 L7 15 Q7 12 10 12 L14 12 Q17 12 17 15 L17 22 M12 12 Q10 9 12 7 Q14 5 12 3 Q10 1 12 0 M9 5 L9.01 5 M15 6 L15.01 6",
    circulo_cinza: "M12 3 L12.01 3 M18 5 L18.01 5 M21 11 L21.01 11 M20 17 L20.01 17 M15 21 L15.01 21 M9 21 L9.01 21 M4 17 L4.01 17 M3 11 L3.01 11 M6 5 L6.01 5 M12 9 L12 15 M9 12 L15 12",
    sopro_volta: "M2 20 L22 20 M4 20 L4 17 L18 17 L18 20 M6 15 A2 2 0 1 0 6.01 15 Z M14 4 Q18 4 18 8 M12 8 Q15 9 14 12 M10 10 Q12 12 11 14",
    nuvem_raios: "M6 11 Q2 11 2 8 Q2 5 6 5 Q7 2 11 2 Q15 2 16 5 Q21 5 21 8 Q21 11 17 11 Z M8 13 L6 17 L9 17 L7 22 M15 13 L13 17 L16 17 L14 22",
    corpo_nevoa: "M12 4 A2 2 0 1 0 12.01 4 Z M12 7 L12 13 M9 10 L15 10 M3 16 Q7 14 11 16 Q15 18 19 16 M5 20 Q9 18 13 20 Q17 22 21 20",
    nevasca: "M6 4 L6 10 M3 7 L9 7 M4 5 L8 9 M8 5 L4 9 M16 12 L16 18 M13 15 L19 15 M14 13 L18 17 M18 13 L14 17 M2 20 L10 18 M12 4 L22 2 M14 8 L22 7",
    desfazer_no: "M2 12 Q6 8 10 12 Q6 16 2 12 Z M10 12 Q14 6 22 6 M10 12 Q14 18 22 18 M17 4 L19 8 M17 20 L19 16",
    engolida: "M4 12 Q12 7 20 12 Q12 17 4 12 Z M4 12 L20 12 M3 3 L21 21 M12 2 L12 4 M12 20 L12 22",
    espiral: "M12 12 Q14 12 14 10 Q14 8 12 8 Q9 8 9 11 Q9 15 13 15 Q18 15 18 10 Q18 4 12 4 Q5 4 5 11 Q5 19 13 19 Q20 19 21 13",
    pavor: "M12 3 A9 9 0 1 0 12.01 3 Z M8 9 L8.01 9 M16 9 L16.01 9 M9 16 A3 2 0 1 0 9.01 16 Z M19 2 Q21 5 21 6 Q21 8 19 8 Q17 8 17 6 Q17 5 19 2 Z",
    matilha: "M2 10 L5 6 L6 9 L8 9 L9 6 L11 10 L9 14 L4 14 Z M13 12 L16 8 L17 11 L19 11 L20 8 L22 12 L20 16 L15 16 Z M5 20 L8 17 L9 19 L11 19 L12 17 L14 20",
    olho_distante: "M2 14 L14 8 L16 12 L4 18 Z M14 8 L20 5 L22 9 L16 12 M3 21 Q8 19 12 21 M19 14 Q21 16 19 18 Q17 16 19 14 Z",
    pes_agua: "M6 4 L10 4 L10 12 L14 13 L14 15 L5 15 Z M2 18 Q5 16 8 18 Q11 20 14 18 Q17 16 20 18 Q22 19 23 18 M2 22 Q5 20 8 22 Q11 24 14 22",
    pedra_esconde: "M2 2 L2 22 M2 6 L10 6 M2 12 L8 12 M2 18 L10 18 M10 2 L10 6 M8 12 L8 18 M15 8 A3 3 0 1 0 15.01 8 Z M13 8 L13.01 8 M17 8 L17.01 8 M14 11 L16 11",
    sol_bolso: "M5 13 L19 13 L18 22 L6 22 Z M5 13 Q12 16 19 13 M12 7 A3 3 0 1 0 12.01 7 Z M12 1 L12 3 M5 5 L7 6 M19 5 L17 6 M4 9 L6 9 M20 9 L18 9",
};

  // ------------------------------------------------------------------ utilidades
  // Erro de rede vira português (o navegador diz "Failed to fetch", "NetworkError…" ou "Load failed").
  const SEM_CONEXAO = "Sem conexão. Tente de novo.";
  function mensagemErro(erro) {
    const texto = String((erro && erro.message) || "");
    if (!texto || (erro && erro.name === "TypeError") || /failed to fetch|networkerror|load failed|network request failed/i.test(texto)) return SEM_CONEXAO;
    return texto;
  }
  function html(tag, classe, texto) {
    const no = document.createElement(tag);
    if (classe) no.className = classe;
    if (texto != null) no.textContent = texto;
    return no;
  }
  function svg(tag, attrs, filhos) {
    const no = document.createElementNS(NS, tag);
    Object.entries(attrs || {}).forEach(([k, v]) => no.setAttribute(k, String(v)));
    (filhos || []).forEach((f) => no.append(f));
    return no;
  }
  function icone(nome, classe) {
    const s = svg("svg", { class: "tec-ico" + (classe ? " " + classe : ""), viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" });
    s.append(svg("path", { d: ICONES[nome], "fill-rule": "evenodd" }));
    return s;
  }
  function botao(texto, classe, acao) {
    const b = html("button", classe, texto);
    b.type = "button";
    if (acao) b.addEventListener("click", acao);
    return b;
  }
  const sinal = (n) => (n >= 0 ? "+" : "−") + Math.abs(n);
  const abrev = (atributo) => ABREV[atributo] || atributo;
  const nomeDano = (d) => DANO[d] || d || "";
  const minusc = (s) => String(s || "").toLocaleLowerCase("pt-BR");
  // Texto com trechos em negrito: [["texto"], ["4d6 + Int", true], …] vira nós (sem innerHTML).
  function rico(classe, partes) {
    const p = html("p", classe);
    partes.forEach(([t, forte]) => { if (t) p.append(forte ? html("b", null, t) : document.createTextNode(t)); });
    return p;
  }
  // Destaca dados e números de uma descrição solta do catálogo ("+5 na defesa", "2d6 + Essência").
  function destacar(texto) {
    const partes = [];
    const re = /(\d+d\d+(?:\s*\+\s*(?:bônus|\d+|[A-ZÁ-Ú][a-zà-ú]+))?|[+-]\d+ na defesa)/g;
    let ultimo = 0;
    let m;
    while ((m = re.exec(texto))) {
      partes.push([texto.slice(ultimo, m.index)], [m[0], true]);
      ultimo = m.index + m[0].length;
    }
    partes.push([texto.slice(ultimo)]);
    return partes;
  }

  // ------------------------------------------------------------------ dados derivados (sem regra nova)
  function todas(dados) {
    return [...(dados.tecnicas || []), ...(dados.semPergaminho || [])];
  }
  function porId(dados, id) {
    return [...todas(dados), ...(dados.outrasVias || [])].find((t) => t.id === id) || null;
  }
  // Decisão 4 da Fase 1d: o catálogo mostra o custo base do círculo e, quando o herói paga outro, diz quanto.
  function custoBase(t) {
    return t.custoBase == null ? t.custoPe : t.custoBase;
  }
  function noDeck(dados, id) {
    return (dados.deck || []).includes(id);
  }
  function podeIrAoDeck(t) {
    return t.estado === "aprendida" || t.estado === "preparada";
  }
  // Resumo de uma linha para a carta, com o número em negrito (montado dos números do motor).
  function resumo(t) {
    const r = t.regra || {};
    const mod = r.somaMod ? " + " + abrev(r.atributo) : "";
    const dados = r.dados ? r.dados.qtd + "d" + r.dados.lados : "";
    if (t.modo === "ataque") return [["Ataque: "], [dados + mod, true], [" de " + nomeDano(r.dano) + "."]];
    if (t.modo === "area") return [[dados + mod, true], [" de " + nomeDano(r.dano) + " em até " + r.alvos + " alvos; " + r.salvarNome + " para metade."]];
    if (t.modo === "cura") return [["Cura "], [dados + mod, true], ["."]];
    if (t.modo === "vigor") return [["Ganha "], [dados + " + " + r.fixo, true], [" PV temporários."]];
    return destacar(String(t.efeito || ""));
  }
  function textoBusca(t) {
    const r = t.regra || {};
    return minusc([t.nome, t.efeito, t.tipo, t.modoNome, nomeDano(t.dano), t.viaNome, r.dados ? r.dados.qtd + "d" + r.dados.lados : "",
      resumo(t).map((p) => p[0]).join("")].join(" ")).normalize("NFD").replace(/[̀-ͯ]/g, "");
  }
  function rotuloAria(t, dados) {
    const custo = (custoBase(t) ? "custo " + custoBase(t) + " PE" : "truque, sem custo") + (t.custoNota ? ", " + t.custoNota : "");
    const estado = noDeck(dados, t.id) ? "no deck" : minusc(SELO_ESTADO[t.estado] || t.estado);
    return [t.nome, minusc(t.tipo), custo, estado].join(", ");
  }

  // ------------------------------------------------------------------ peças visuais
  // Gravura da técnica (manifesto). Falhou ou não tem: ícone provisório do naipe, sem ícone quebrado.
  // Mesmo desenho do inventário (tom, hachura a 45°, traço); fora dos glifos, o ícone do inventário.
  function glifo(nome) {
    if (!GLIFOS[nome]) return P().icone(nome);
    const d = GLIFOS[nome];
    const s = svg("svg", { class: "inv-icone tec-glifo", viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false", "data-glifo": nome });
    s.append(svg("path", { d, class: "ico-tom" }), svg("path", { d, class: "ico-hachura", fill: "url(#inv-ico-hachura)" }), svg("path", { d, class: "ico-traco" }));
    return s;
  }
  function figura(t, lado, agora) {
    const provisorio = () => glifo((t.arte && t.arte.provisorio) || "runa");
    const url = t.arte && t.arte.url;
    if (!url) return provisorio();
    const img = document.createElement("img");
    img.className = "arte-ia" + (url.includes("/img/tecnicas/") ? " tec-gravura" : "");
    const caminho = (l) => window.rpgArte.urlArte(url + "-" + l + ".webp");
    const cobre = (px) => [64, 128, 256].find((s) => s >= px) || 256;
    const srcset = [1, 2, 3].map((d) => caminho(cobre(lado * d)) + " " + d + "x").join(", ");
    img.width = lado;
    img.height = lado;
    img.alt = "";
    img.decoding = "async";
    img.addEventListener("error", () => img.replaceWith(provisorio()), { once: true });
    if (agora) {
      // Folha do celular e painel do detalhe: carrega na hora (o observador não dispara em painel fixo).
      img.loading = "eager";
      img.srcset = srcset;
      img.src = caminho(cobre(lado));
    } else {
      img.loading = "lazy";
      window.rpgArte.adiarImg(img, caminho(cobre(lado)), srcset);
    }
    return img;
  }
  function medalha(t, lado, agora) {
    const m = P().medalha({ id: t.id, nome: t.nome }, t.raridade, { figura: figura(t, lado, agora), naipe: t.naipe });
    m.classList.add("tec-medalha");
    if (t.arte && !t.arte.url) m.dataset.provisorio = "true";
    if (t.situacao === "bloqueado" || t.situacao === "sem_pergaminho") {
      m.dataset.bloqueada = "true";
      const cadeado = html("span", "tec-cadeado");
      cadeado.append(icone("cadeado"));
      m.append(cadeado);
    }
    return m;
  }
  function cera(t) {
    const selo = html("span", "tec-cera");
    selo.dataset.gratis = custoBase(t) ? "false" : "true";
    selo.setAttribute("aria-hidden", "true");
    selo.append(document.createTextNode(String(custoBase(t) || 0)), html("small", null, "PE"));
    return selo;
  }
  function seloEstado(t, dados) {
    const estado = noDeck(dados, t.id) ? "preparada" : t.estado;
    let texto = SELO_ESTADO[estado] || estado;
    if (estado === "bloqueada" && t.nivelLiberado) texto = "Nível " + t.nivelLiberado;
    if (estado === "descoberta" && t.situacao === "pronto") texto = "Pronta";
    const selo = html("span", "tec-estado", texto);
    selo.dataset.estado = estado;
    return selo;
  }
  function chips(t) {
    const linha = html("span", "tec-chips");
    const tempo = html("span", "tec-chip");
    tempo.append(icone(t.tempo === "Reação" ? "reacao" : "acao"), document.createTextNode(t.tempo));
    linha.append(tempo);
    if (t.alcance) {
      // Só aparece quando o catálogo tiver alcance (hoje vem nulo).
      const alcance = html("span", "tec-chip");
      alcance.append(icone("alcance"), document.createTextNode(t.alcance));
      linha.append(alcance);
    }
    const tipo = html("span", "tec-chip tec-chip-tipo", t.tipo);
    linha.append(tipo);
    return linha;
  }

  // Carta da grade.
  function carta(t, dados, estado, aoAbrir) {
    const b = botao("", "tec-carta", () => aoAbrir(t.id, b));
    b.dataset.raridade = t.raridade;
    b.dataset.id = t.id;
    b.dataset.situacao = t.situacao;
    if (estado.sel === t.id) b.setAttribute("aria-current", "true");
    b.setAttribute("aria-label", rotuloAria(t, dados));
    if (podeIrAoDeck(t)) {
      b.draggable = true;
      b.addEventListener("dragstart", (e) => {
        if (e.dataTransfer) { e.dataTransfer.setData("text/plain", t.id); e.dataTransfer.effectAllowed = "move"; }
      });
    }
    const topo = html("span", "tec-carta-topo");
    const lado = html("span", "tec-carta-selos");
    lado.append(cera(t), seloEstado(t, dados));
    topo.append(medalha(t, 48), lado);
    const nome = html("span", "tec-carta-nome", t.nome);
    const texto = rico("tec-carta-resumo", resumo(t));
    const fora = html("span", "tec-carta-corpo");
    fora.append(nome, chips(t), texto);
    // UX5-04 (L4): na grade densa do celular o selo some e o estado aparece numa linha sob o nome.
    fora.dataset.estado = lado.querySelector(".tec-estado").textContent;
    b.append(topo, fora);
    return b;
  }

  // ------------------------------------------------------------------ mão (deck)
  function mao(dados, estado, ctx) {
    const sec = html("section", "tec-mao");
    sec.dataset.naAba = "tecnicas";
    const cab = html("div", "tec-cab");
    const titulo = html("h4", "tec-rotulo", "Sua mão · deck " + dados.deck.length + "/" + dados.limiteDeck);
    titulo.id = "tec-mao-titulo";
    const salvo = html("span", "tec-salvo", ctx.salvo.texto);
    salvo.dataset.estado = ctx.salvo.estado;
    salvo.setAttribute("aria-live", "polite");
    cab.append(titulo, salvo);
    if (ctx.salvo.estado === "erro" && ctx.tentarDeNovo) {
      const de = botao("Tentar de novo", "tec-botao tec-tentar botao-contorno", () => ctx.tentarDeNovo());
      de.setAttribute("aria-label", "Tentar salvar o deck de novo");
      cab.append(de);
    }
    sec.setAttribute("aria-labelledby", titulo.id);
    const fila = html("ul", "tec-mao-fila");
    const vagas = Math.max(dados.limiteDeck, dados.deck.length);
    for (let i = 0; i < vagas; i += 1) {
      const li = html("li", "tec-vaga");
      const id = dados.deck[i];
      const t = id && porId(dados, id);
      if (t) {
        const c = botao("", "tec-mao-carta", () => ctx.abrir(t.id, c));
        c.dataset.raridade = t.raridade;
        c.dataset.id = t.id;
        c.setAttribute("aria-label", rotuloAria(t, dados));
        c.draggable = true;
        c.addEventListener("dragstart", (e) => { if (e.dataTransfer) e.dataTransfer.setData("text/plain", t.id); });
        c.append(cera(t), medalha(t, 56), html("span", "tec-mao-nome", t.nome), html("span", "tec-mao-tipo", t.tipo + " · " + t.tempo));
        li.append(c);
      } else {
        const vazia = botao("", "tec-vaga-livre", () => ctx.vagaLivre());
        vazia.setAttribute("aria-label", "Vaga livre no deck: escolha uma técnica aprendida");
        const mais = html("span", "tec-vaga-mais");
        mais.append(icone("mais"));
        vazia.append(mais, html("span", null, "Vaga livre"));
        li.append(vazia);
      }
      // Arrastar (desktop): solta numa vaga livre para pôr, numa carta para trocar.
      li.addEventListener("dragover", (e) => { e.preventDefault(); li.dataset.alvo = "true"; });
      li.addEventListener("dragleave", () => { delete li.dataset.alvo; });
      li.addEventListener("drop", (e) => {
        e.preventDefault();
        delete li.dataset.alvo;
        const solto = e.dataTransfer && e.dataTransfer.getData("text/plain");
        if (solto) ctx.soltarNaVaga(solto, i);
      });
      fila.append(li);
    }
    sec.append(cab, fila);
    if (!dados.deck.length) {
      sec.append(html("p", "tec-aviso", "Seu deck está vazio. Só técnicas do deck entram em missões e duelos: toque numa técnica aprendida e em “Pôr no deck”."));
    } else {
      sec.append(html("p", "tec-dica", "Só as técnicas da mão entram em missões e duelos. Toque numa carta para ver o detalhe e pôr ou tirar do deck, ou arraste até uma vaga."));
    }
    return sec;
  }

  // ------------------------------------------------------------------ trilha em constelação
  function trilha(dados, ctx) {
    const sec = html("section", "tec-trilha-sec");
    sec.dataset.naAba = "trilha"; // a Trilha só na aba Trilha (UX5-02, R11)
    const t = dados.trilha;
    const cab = html("div", "tec-cab");
    const titulo = html("h4", "tec-rotulo", t ? "Trilha · " + t.viaNome : "Trilha");
    titulo.id = "tec-trilha-titulo";
    cab.append(titulo);
    if (t) cab.append(html("span", "tec-cab-nota", "nível " + t.nivel + " · círculo " + t.circuloMax));
    sec.setAttribute("aria-labelledby", titulo.id);
    sec.append(cab);
    if (!t || !t.nos.length) {
      // Sem trilha para mostrar: a explicação aparece uma vez só, na aba Trilha (não repete em Técnicas).
      sec.dataset.naAba = "trilha";
      sec.append(html("p", "tec-aviso", "Este herói não tem Via, então não há trilha: as técnicas vêm da reserva de energia da classe. "
        + "A Via é escolhida na criação do herói (classes com energia) e traz técnicas que se abrem com o nível."));
      return sec;
    }
    const passo = 96;
    const largura = t.nos.length * passo + 24;
    const altura = 150;
    const pontos = t.nos.map((_, i) => [36 + i * passo, i % 2 ? 92 : 54]);
    const caminho = (pts) => pts.map((p, i) => (i ? "S " + ((pts[i - 1][0] + p[0]) / 2) + " " + p[1] + " " + p[0] + " " + p[1] : "M " + p[0] + " " + p[1])).join(" ");
    let ate = 0;
    t.nos.forEach((no, i) => { if (no.situacao === "feito" || no.situacao === "pronto") ate = i; });
    const rolo = html("div", "tec-trilha");
    rolo.tabIndex = 0;
    rolo.setAttribute("role", "group");
    rolo.setAttribute("aria-label", "Trilha da Via, role para o lado");
    const palco = html("div", "tec-trilha-palco");
    palco.style.width = largura + "px";
    palco.style.height = altura + "px";
    if (t.arte) {
      const marca = document.createElement("img");
      marca.className = "tec-trilha-marca";
      marca.alt = "";
      marca.width = 160;
      marca.height = 160;
      marca.loading = "lazy";
      marca.src = window.rpgArte.urlArte(t.arte + "-256.webp");
      marca.addEventListener("error", () => marca.remove(), { once: true });
      palco.append(marca);
    }
    const desenho = svg("svg", { class: "tec-trilha-linhas", viewBox: "0 0 " + largura + " " + altura, width: largura, height: altura, "aria-hidden": "true", focusable: "false" });
    desenho.append(
      svg("path", { d: caminho(pontos), class: "tec-trilha-depois" }),
      svg("path", { d: caminho(pontos.slice(0, ate + 1)), class: "tec-trilha-feito" }),
    );
    palco.append(desenho);
    const lista = html("ol", "tec-trilha-nos");
    t.nos.forEach((no, i) => {
      const li = html("li", "tec-no");
      li.dataset.situacao = no.situacao;
      li.style.left = pontos[i][0] + "px";
      li.style.top = pontos[i][1] + "px";
      const base = no.id ? porId(dados, no.id) : null;
      const alvo = base || { id: "", nome: no.nome, raridade: no.raridade, naipe: no.naipe, arte: null, situacao: no.situacao };
      const nivel = no.situacao === "pronto" ? "nível " + (no.nivel || 1) + " · pronta"
        : no.situacao === "sem_pergaminho" ? "na Árvore" : "nível " + (no.nivel || 1);
      const estadoFalado = { feito: "feita", pronto: "pronta para aprender", bloqueado: "bloqueada até o nível " + (no.nivel || 1), sem_pergaminho: "não aprendida" }[no.situacao];
      const dentro = html(base ? "button" : "span", "tec-no-alvo");
      if (base) {
        dentro.type = "button";
        dentro.addEventListener("click", () => ctx.abrir(base.id, dentro));
      }
      dentro.setAttribute(base ? "aria-label" : "title", no.nome + ", " + estadoFalado);
      const medal = html("span", "tec-no-medalha");
      medal.append(medalha(alvo, 38));
      if (no.situacao === "feito") {
        const ok = html("span", "tec-no-ok");
        ok.append(icone("check"));
        medal.append(ok);
      }
      dentro.append(medal, html("span", "tec-no-nome", no.nome), html("span", "tec-no-nivel", nivel));
      li.append(dentro);
      lista.append(li);
    });
    palco.append(lista);
    rolo.append(palco);
    sec.append(rolo);
    return sec;
  }

  function trilhaArquetipo(dados, ctx) {
    if (!dados.kit && !dados.kitPendente) return null;
    const sec = html("section", "tec-arquetipo");
    sec.dataset.naAba = "trilha mestres";
    if (dados.kit) {
      sec.append(html("h4", "tec-rotulo", "Trilha do arquétipo · " + dados.kit.arquetipo));
      const ul = html("ul", "tec-arquetipo-lista");
      dados.kit.trilha.forEach((passo) => {
        const li = html("li", null, passo.nome);
        li.dataset.feito = passo.liberado ? "true" : "false";
        const nota = html("span", "tec-cab-nota", passo.liberado ? "liberado" : "nível " + passo.nivel);
        if (passo.liberado) li.prepend(icone("check"));
        else li.prepend(icone("cadeado"));
        li.append(nota);
        ul.append(li);
      });
      sec.append(ul);
      if (dados.kit.itensSugeridos && dados.kit.itensSugeridos.length) {
        sec.append(html("p", "tec-dica", "Itens que combinam com você: " + dados.kit.itensSugeridos.join(", ") + "."));
      }
    } else {
      sec.append(html("h4", "tec-rotulo", "Poderes do arquétipo"));
      sec.append(botao("Receber poderes do arquétipo", "tec-botao botao-selo", () => ctx.acoes.kit()));
    }
    return sec;
  }

  // ------------------------------------------------------------------ filtros e grade
  function grade(dados, estado, ctx) {
    const sec = html("section", "tec-grade-sec");
    sec.dataset.naAba = "tecnicas";
    sec.setAttribute("aria-label", "Técnicas");
    const busca = html("label", "tec-busca");
    busca.append(icone("busca"));
    const campo = document.createElement("input");
    campo.type = "search";
    campo.className = "tec-busca-campo";
    campo.placeholder = "Buscar técnica, efeito ou dado…";
    campo.setAttribute("aria-label", "Buscar técnica, efeito ou dado");
    campo.value = estado.busca;
    campo.addEventListener("input", () => { estado.busca = campo.value; ctx.atualizarGrade(); });
    busca.append(campo);
    const filtros = html("div", "tec-filtros");
    filtros.setAttribute("role", "group");
    filtros.setAttribute("aria-label", "Filtrar por tipo");
    const lista = todas(dados);
    FILTROS.forEach(([id, nome]) => {
      const n = id === "todas" ? lista.length : lista.filter((t) => t.naipe === id).length;
      const f = botao("", "tec-filtro", () => { estado.filtro = id; ctx.render(); });
      f.setAttribute("aria-pressed", estado.filtro === id ? "true" : "false");
      if (id !== "todas") f.append(P().marcaNaipe(id));
      f.append(document.createTextNode(nome), html("span", "tec-filtro-n", String(n)));
      f.setAttribute("aria-label", nome + ", " + n + (n === 1 ? " técnica" : " técnicas"));
      filtros.append(f);
    });
    const corpo = html("div", "tec-grade");
    corpo.setAttribute("role", "list");
    sec.append(busca, filtros, corpo);
    ctx.preencherGrade = () => {
      const termo = minusc(estado.busca).normalize("NFD").replace(/[̀-ͯ]/g, "").trim();
      const vistas = lista
        .filter((t) => estado.filtro === "todas" || t.naipe === estado.filtro)
        .filter((t) => !termo || textoBusca(t).includes(termo))
        .sort((a, b) => (ORDEM_ESTADO[noDeck(dados, a.id) ? "preparada" : a.estado] - ORDEM_ESTADO[noDeck(dados, b.id) ? "preparada" : b.estado])
          || (a.situacao === "pronto" ? -1 : 0) - (b.situacao === "pronto" ? -1 : 0) || a.circulo - b.circulo || a.nome.localeCompare(b.nome, "pt-BR"));
      corpo.replaceChildren();
      if (!lista.length) {
        corpo.append(html("p", "tec-aviso", "Nenhuma técnica ainda. As da trilha da Via chegam com o nível; as outras se aprendem na Árvore."));
        return;
      }
      if (!vistas.length) corpo.append(html("p", "tec-aviso", "Nada com esse filtro ou busca na sua Via."));
      vistas.forEach((t) => {
        const item = html("div", "tec-grade-item");
        item.setAttribute("role", "listitem");
        item.append(carta(t, dados, estado, ctx.abrir));
        corpo.append(item);
      });
      // Decisão 4 da Fase 1d: "Outras Vias", em cinza, aparece na busca pelo nome (Lança de Luz inclusive).
      const outras = termo ? (dados.outrasVias || []).filter((t) => (estado.filtro === "todas" || t.naipe === estado.filtro)
        && textoBusca(t).includes(termo)) : [];
      if (!outras.length) return;
      // Fase 2, item 8: um rótulo por Via ("Outras Vias · Fé"), na ordem que o servidor manda (Via, círculo, nome).
      let viaAtual = null;
      outras.forEach((t) => {
        if (t.viaNome !== viaAtual) {
          viaAtual = t.viaNome;
          const titulo = html("p", "tec-rotulo tec-outras-vias", "Outras Vias" + (viaAtual ? " · " + viaAtual : ""));
          titulo.style.gridColumn = "1 / -1";
          corpo.append(titulo);
        }
        const item = html("div", "tec-grade-item tec-outra-via");
        item.style.opacity = "0.55";  // em cinza: técnica de outra Via, para achar pelo nome
        item.style.filter = "grayscale(1)";
        item.setAttribute("role", "listitem");
        item.append(carta(t, dados, estado, ctx.abrir));
        corpo.append(item);
      });
    };
    ctx.preencherGrade();
    return sec;
  }

  // ------------------------------------------------------------------ detalhe
  function dadoDesenhado(lados, texto) {
    const d = html("span", "tec-dado");
    d.dataset.lados = String(lados);
    d.setAttribute("aria-hidden", "true");
    const forma = svg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" });
    if (lados === 20) {
      forma.append(svg("polygon", { points: "12,1.5 21.5,7 21.5,17 12,22.5 2.5,17 2.5,7", class: "tec-dado-face" }),
        // Só as pontas das arestas (de cada vértice para dentro): o número fica livre, sem traço por cima.
        svg("path", { d: "M12 1.5 L12 4.6 M21.5 17 L18.8 15.4 M2.5 17 L5.2 15.4 M21.5 7 L18.8 8.6 M2.5 7 L5.2 8.6 M12 22.5 L12 19.4", class: "tec-dado-aresta" }));
    } else if (lados === 4) {
      forma.append(svg("polygon", { points: "12,2 22,20 2,20", class: "tec-dado-face" }));
    } else {
      forma.append(svg("rect", { x: 3, y: 3, width: 18, height: 18, rx: 3.5, class: "tec-dado-face" }));
    }
    d.append(forma, html("b", null, texto));
    return d;
  }
  function quadroRegra(t) {
    const r = t.regra || {};
    const box = html("div", "tec-regra");
    box.append(html("p", "tec-rotulo", "Regra · SRD 5.2"));
    const mod = sinal(r.mod);
    const dados = r.dados ? r.dados.qtd + "d" + r.dados.lados : "";
    const linhas = [];
    if (r.rolagem === "ataque") {
      linhas.push([["Ataque: "], ["d20 " + sinal(r.bonusAtaque), true], [" (" + r.atributoNome + " " + mod + ", proficiência +" + r.prof + ") contra a defesa."]]);
      linhas.push([["Acerto: "], [dados + " " + mod, true], [" de dano " + nomeDano(r.dano) + ". Crítico (20 natural) dobra os dados."]]);
    } else if (t.modo === "area") {
      linhas.push([["Até " + r.alvos + " alvos fazem resistência de "], [r.salvarNome, true], [" contra "], ["CD " + r.cd, true], ["."]]);
      linhas.push([["Falhou: "], [dados + " " + mod, true], [" de " + nomeDano(r.dano) + ". Passou: metade."]]);
    } else if (r.rolagem === "salvaguarda") {
      linhas.push([["O alvo faz resistência de "], [r.salvarNome, true], [" contra "], ["CD " + r.cd, true], ["."]]);
      if (dados) linhas.push([["Falhou: também leva "], [dados, true], [" de " + nomeDano(r.dano) + "."]]);
    } else if (t.modo === "cura") {
      linhas.push([["Cura "], [dados + " " + mod, true], [" (" + r.atributoNome + ")."]]);
    } else if (t.modo === "vigor") {
      linhas.push([["Ganha "], [dados + " + " + r.fixo, true], [" PV temporários. PV temporários não somam: fica o maior."]]);
    }
    linhas.forEach((l) => box.append(rico("tec-regra-linha", l)));
    if (!linhas.length) box.append(html("p", "tec-regra-linha", "Sem rolagem: o efeito descrito acima acontece."));
    if (r.dados) {
      const fila = html("div", "tec-regra-dados");
      if (r.rolagem === "ataque") fila.append(dadoDesenhado(20, "20"), html("span", "tec-regra-op", sinal(r.bonusAtaque) + " contra a defesa"));
      for (let i = 0; i < Math.min(r.dados.qtd, 8); i += 1) fila.append(dadoDesenhado(r.dados.lados, String(r.dados.lados)));
      const fixo = r.somaMod ? r.mod : r.fixo;
      if (fixo) fila.append(html("span", "tec-regra-op", sinal(fixo)));
      if (r.media != null) fila.append(html("span", "tec-regra-media", "média " + r.media));
      fila.setAttribute("aria-label", "Média " + r.media);
      box.append(fila);
    }
    if (t.usos) box.append(html("p", "tec-regra-linha", "Limite: " + t.usos.limite + " por " + String(t.usos.periodo).replace(/_/g, " ") + "."));
    return box;
  }
  function requisitos(t, dados) {
    const ul = html("ul", "tec-requisitos");
    const item = (ok, texto) => {
      const li = html("li", null);
      li.dataset.ok = ok ? "true" : "false";
      li.append(icone(ok ? "check" : "cadeado"), document.createTextNode(texto));
      ul.append(li);
    };
    const daVia = t.via === "*" || t.via === "" || t.via === dados.viaId;
    item(daVia || t.estado === "aprendida" || t.estado === "preparada", t.via === "*" ? "Qualquer Via" : t.via ? "Via " + (t.viaNome === "Grimório" ? "do Grimório" : t.viaNome) : "Energia da classe");
    if (t.circulo > 0) {
      const ok = t.circulo <= (dados.circuloMax || 0);
      item(ok, "Círculo " + t.circulo + (t.nivelLiberado ? " · liberado no nível " + t.nivelLiberado : ok ? " · liberado" : ""));
    }
    if (t.fonte === "pergaminho") {
      const estudado = t.estado !== "sem_pergaminho";
      item(estudado, estudado ? "Já descoberta" : "Só se aprende na Árvore");
    }
    return ul;
  }
  function detalhe(t, dados, ctx, emFolha) {
    const caixa = html("div", "tec-detalhe");
    caixa.dataset.raridade = t.raridade;
    const topo = html("div", "tec-det-topo");
    const textos = html("div", "tec-det-textos");
    const titulo = html("h3", "tec-det-nome", t.nome);
    titulo.id = emFolha ? "tec-folha-titulo" : "tec-painel-titulo";
    const selos = html("div", "tec-det-selos");
    const rar = P().seloRaridade({ raridade: t.raridade, raridadeNome: t.raridadeNome }, t.circulo ? "círculo " + t.circulo : "truque");
    selos.append(rar, seloEstado(t, dados));
    textos.append(titulo, selos);
    topo.append(medalha(t, 72, true), textos);
    if (ctx.fecharDetalhe) topo.append(P().botaoFecharDetalhe(ctx.fecharDetalhe));
    caixa.append(topo);
    const fatos = html("dl", "tec-fatos");
    [["Custo", (custoBase(t) ? custoBase(t) + " PE" : "Grátis") + (t.custoNota ? " · " + t.custoNota : "")], ["Tempo", t.tempo], ["Tipo", t.tipo]].concat(t.alcance ? [["Alcance", t.alcance]] : [])
      .forEach(([k, v]) => { const d = html("div"); d.append(html("dt", null, k), html("dd", null, v)); fatos.append(d); });
    caixa.append(fatos);
    // Descrição só quando o catálogo tem uma (as magias); nas outras, o quadro de regra já diz tudo.
    if (t.descricao) caixa.append(rico("tec-det-descricao", destacar(String(t.descricao))));
    caixa.append(quadroRegra(t));
    caixa.append(html("h4", "tec-rotulo", "Requisitos"), requisitos(t, dados));
    if (t.requisito && !podeIrAoDeck(t) && t.estado !== "sem_pergaminho") caixa.append(html("p", "tec-aviso", t.requisito));
    if (t.dano) {
      caixa.append(html("h4", "tec-rotulo", "Tipo de dano"));
      caixa.append(html("p", "tec-det-texto", nomeDano(t.dano).replace(/^./, (c) => c.toUpperCase()) + ": conta contra resistências e vulnerabilidades do alvo."));
    }
    caixa.append(html("h4", "tec-rotulo", "Fonte"));
    caixa.append(html("p", "tec-det-texto", t.fonte === "pergaminho"
      ? "Árvore de Habilidades. O pergaminho dela é de uso único em missão e não ensina."
      : "Trilha da Via" + (t.viaNome ? " · " + t.viaNome : "")));
    const voto = ctx.controleVoto ? ctx.controleVoto(t) : null;
    if (voto) caixa.append(voto);
    // Ações ao alcance do polegar (presas embaixo na folha).
    const acoes = html("div", "tec-det-acoes");
    const naMao = noDeck(dados, t.id);
    const aprender = botao("Aprender", "tec-botao tec-botao-primario botao-selo", () => ctx.aprender(t.id));
    aprender.dataset.foco = "aprender";
    aprender.disabled = !(t.estado === "descoberta" && t.situacao === "pronto");
    if (t.estado === "aprendida" || t.estado === "preparada") aprender.hidden = true;
    const deck = botao(naMao ? "Tirar do deck" : "Pôr no deck", "tec-botao botao-contorno", () => (naMao ? ctx.tirar(t.id) : ctx.por(t.id)));
    deck.dataset.foco = "deck";
    const cheio = !naMao && dados.deck.length >= dados.limiteDeck;
    deck.disabled = !podeIrAoDeck(t) || cheio;
    acoes.append(aprender, deck);
    caixa.append(acoes);
    let dica = "";
    if (t.estado === "descoberta" && t.situacao === "pronto") dica = "Aprender é grátis. Depois, toque em “Pôr no deck”.";
    else if (cheio && podeIrAoDeck(t)) dica = "Deck cheio (" + dados.deck.length + "/" + dados.limiteDeck + "): tire uma carta antes.";
    else if (!podeIrAoDeck(t)) dica = "Só técnica aprendida entra no deck.";
    else if (!naMao) dica = (dados.limiteDeck - dados.deck.length) + " vaga" + (dados.limiteDeck - dados.deck.length === 1 ? "" : "s") + " livre" + (dados.limiteDeck - dados.deck.length === 1 ? "" : "s") + " no deck.";
    if (dica) caixa.append(html("p", "tec-det-dica", dica));
    return caixa;
  }

  // ------------------------------------------------------------------ mestres e poderes
  function retrato(id, nome) {
    const moldura = html("span", "tec-retrato");
    if (!id) return moldura;
    const img = document.createElement("img");
    img.alt = "Retrato de " + nome;
    img.width = 64;
    img.height = 64;
    img.decoding = "async";
    img.loading = "lazy";
    const url = (l) => window.rpgArte.urlArte("/static/img/retratos/racas/" + id + "-" + l + ".webp");
    img.srcset = url(96) + " 1x, " + url(192) + " 2x, " + url(384) + " 3x";
    img.src = url(96);
    img.addEventListener("error", () => img.remove(), { once: true });
    moldura.append(img);
    return moldura;
  }
  function mestres(dados, ctx) {
    const sec = html("section", "tec-mestres");
    sec.dataset.naAba = "mestres";
    const cab = html("div", "tec-cab");
    const titulo = html("h4", "tec-rotulo", "Mestres");
    titulo.id = "tec-mestres-titulo";
    cab.append(titulo);
    if (typeof ctx.acoes.runas === "number") cab.append(html("span", "tec-cab-nota", "você tem " + rotuloRunas(ctx.acoes.runas)));
    sec.setAttribute("aria-labelledby", titulo.id);
    sec.append(cab);
    // Um aviso só quando nenhuma aula cabe nas Runas (UX-3): antes eram 11 botões repetindo "Faltam N Runas".
    const saldoRunas = ctx.acoes.runas;
    const aulasAbertas = (dados.instrutores || []).flatMap((m) => m.ensina || []).filter((a) => !a.jaTem);
    const semRunas = typeof saldoRunas === "number" && aulasAbertas.length > 0 && aulasAbertas.every((a) => saldoRunas < a.preco);
    if (semRunas) {
      const menor = Math.min(...aulasAbertas.map((a) => a.preco));
      const aviso = html("p", "tec-aviso-runas");
      aviso.append(html("span", null, maiuscula(faltamRunas(menor - saldoRunas)) + " para a aula mais barata (" + menor + "). Runas vêm das missões e da Loja. "));
      if (typeof window.abrirLoja === "function") {
        const loja = botao("Ver Loja", "tec-ver-loja botao-contorno", () => window.abrirLoja());
        aviso.append(loja);
      }
      sec.append(aviso);
    }
    const lista = html("ul", "tec-mestres-lista");
    (dados.instrutores || []).forEach((m) => {
      const li = html("li", "tec-mestre");
      const topo = html("div", "tec-mestre-topo");
      const textos = html("div", "tec-mestre-textos");
      const nome = m.nome.split(",")[0];
      textos.append(html("p", "tec-mestre-nome", m.nome), html("p", "tec-mestre-local", m.local), html("p", "tec-mestre-fala", "“" + m.fala + "”"));
      topo.append(retrato(m.retrato, nome), textos);
      li.append(topo);
      const aulas = html("ul", "tec-aulas");
      m.ensina.forEach((aula) => {
        const a = html("li", "tec-aula");
        const txt = html("div", "tec-aula-textos");
        txt.append(html("p", "tec-aula-nome", aula.nome));
        if (aula.regra) {
          const regra = html("p", "tec-aula-regra", aula.regra);
          regra.title = aula.regra; // no computador a regra fica numa linha; o texto inteiro aparece ao passar o mouse
          txt.append(regra);
        }
        // Sem Runas para a aula: o botão diz quanto falta e não treina (aria-disabled: continua no Tab para ser lido).
        const saldo = ctx.acoes.runas;
        const falta = !aula.jaTem && typeof saldo === "number" && saldo < aula.preco ? aula.preco - saldo : 0;
        const rotulo = aula.jaTem ? "Já sabe" : falta ? (semRunas ? rotuloRunas(aula.preco) : maiuscula(faltamRunas(falta))) : "Treinar · " + aula.preco;
        const b = botao(rotulo, "tec-botao tec-treinar botao-contorno", () => { if (!falta && !aula.jaTem && ctx.acoes.treinar) ctx.acoes.treinar(m.id, aula, nome); });
        b.disabled = !!aula.jaTem;
        if (falta) {
          b.setAttribute("aria-disabled", "true");
          b.dataset.falta = String(falta);
        }
        b.setAttribute("aria-label", aula.jaTem ? aula.nome + ": já aprendido"
          : falta ? "Treinar " + aula.nome + " com " + nome + " custa " + rotuloRunas(aula.preco) + ": " + faltamRunas(falta)
          : "Treinar " + aula.nome + " com " + nome + " por " + rotuloRunas(aula.preco));
        a.append(txt, b);
        aulas.append(a);
      });
      li.append(aulas);
      // No computador (≥ 75rem) cada mestre mostra 3 aulas; as outras ficam atrás de "Mais N aulas", para a aba
      // Técnicas caber em menos de 2 telas (reteste do ajuste de 10/12). No celular a lista continua inteira.
      if (aulas.children.length > 3 && window.matchMedia && window.matchMedia("(min-width: 75rem)").matches) {
        const mais = document.createElement("details");
        mais.className = "tec-aulas-mais";
        const resto = html("ul", "tec-aulas");
        Array.from(aulas.children).slice(3).forEach((x) => resto.append(x));
        mais.append(html("summary", null, "Mais " + resto.children.length + (resto.children.length === 1 ? " aula" : " aulas")), resto);
        li.append(mais);
      }
      lista.append(li);
    });
    if (!lista.childElementCount) sec.append(html("p", "tec-aviso", "Nenhum mestre por perto."));
    else {
      // UX5-04 (L4): os mestres ficam num carrossel; o cabeçalho diz quantos são.
      lista.setAttribute("aria-label", "Mestres, role para o lado");
      lista.tabIndex = 0;
      titulo.append(" ", html("span", "tec-mestres-conta", "· " + lista.childElementCount));
      sec.append(lista);
    }
    return sec;
  }
  // Fontes de Poder, Chamado do Poço e Habilidades: saem da lista de técnicas e moram aqui, sem perder texto.
  function poderes(dados) {
    const sec = html("section", "tec-poderes");
    sec.dataset.naAba = "mestres";
    const fontes = dados.fontes || [];
    const habilidades = dados.habilidades || [];
    if (!fontes.length && !habilidades.length) return null;
    sec.append(html("h4", "tec-rotulo", "Seus poderes"));
    const bloco = (titulo, itens, extra) => {
      if (!itens.length) return;
      const d = document.createElement("details");
      d.className = "tec-poder-grupo";
      // No computador (≥ 75rem) os grupos começam fechados: a aba Técnicas cabe em menos de 2 telas, e o resumo
      // "Fontes de poder · 3" já diz o que há dentro (reteste do ajuste de 10/12).
      d.open = !(window.matchMedia && window.matchMedia("(min-width: 75rem)").matches);
      d.append(html("summary", null, titulo + " · " + itens.length));
      const ul = html("ul", "tec-poder-lista");
      itens.forEach((p) => {
        const li = html("li", "tec-poder");
        li.append(html("p", "tec-poder-nome", p.nome), html("p", "tec-poder-regra", p.regra));
        if (p.comoUsar) li.append(html("p", "tec-poder-como", p.comoUsar));
        if (extra) extra(p, li);
        ul.append(li);
      });
      d.append(ul);
      sec.append(d);
    };
    bloco("Fontes de poder", fontes, (fonte, li) => {
      if (fonte.sombras && fonte.sombras.limite) {
        // Pastor de Sombras: as sombras guardadas e o limite do nível (app/engine/sombras.py).
        const g = fonte.sombras.guardadas || [];
        li.append(html("p", "tec-poder-sombras", "Guardadas (" + g.length + " de " + fonte.sombras.limite + "): " + (g.length ? g.join(" · ") : "nenhuma ainda")));
      }
      if (fonte.id !== "missoes_diarias" || !dados.chamado) return;
      // Chamado do Poço (static/chamado.js): objetivos do dia com o XP de cada um e a carga da restauração.
      const c = window.rpgChamado ? window.rpgChamado.card(dados.chamado) : null;
      if (!c) return;
      li.append(html("p", "tec-chamado-titulo", c.titulo));
      const ul = html("ul", "tec-chamado");
      c.objetivos.forEach((o) => {
        const item = html("li", null, o.texto);
        item.dataset.feito = o.feito ? "true" : "false";
        ul.append(item);
      });
      li.append(ul, html("p", "tec-chamado-carga", c.carga));
      if (c.extra) li.append(html("p", "tec-chamado-extra", c.extra));
    });
    bloco("Habilidades", habilidades);
    return sec;
  }

  // ------------------------------------------------------------------ cabeçalho do celular
  // Só no celular (CSS): a aba Técnicas vira uma tela própria, com a mão visível sem rolar.
  // PE: só o máximo (fora de missão não existe PE atual na API; o estado "sem PE" fica pendente).
  function topo(dados, ctx) {
    const heroi = ctx.acoes.heroi;
    if (!heroi) return null;
    const cab = html("header", "tec-topo");
    if (ctx.acoes.voltar) {
      const volta = botao("", "tec-voltar botao-icone", () => ctx.acoes.voltar());
      volta.setAttribute("aria-label", "Voltar para " + heroi.nome);
      volta.append(svg("svg", { class: "tec-ico", viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" }, [
        svg("path", { d: "M15 4 L7 12 L15 20", fill: "none", stroke: "currentColor", "stroke-width": 2.2, "stroke-linecap": "round", "stroke-linejoin": "round" }),
      ]));
      // Reteste 10/12: a seta não fica solta; o nome do herói vai ao lado, como o "‹ Heróis" da tela do herói.
      volta.append(html("span", "tec-voltar-nome", heroi.nome));
      cab.append(volta);
    }
    // UX5-02 (R11): o hub já mostra o herói (retrato, nome, nível) e a mão já diz "deck N/M"; o topo das
    // Técnicas fica só com o Voltar do celular.
    if (!cab.childElementCount) return null;
    return cab;
  }

  // ------------------------------------------------------------------ folha inferior (celular)
  function folhaDe(host) {
    let folha = host.querySelector("dialog.tec-folha");
    if (folha) return folha;
    folha = document.createElement("dialog");
    folha.className = "tec-folha gravura";
    folha.setAttribute("aria-labelledby", "tec-folha-titulo");
    const alca = html("div", "tec-folha-alca");
    alca.setAttribute("aria-hidden", "true");
    const corpo = html("div", "tec-folha-corpo");
    folha.append(alca, corpo);
    // Toque fora (no fundo) fecha; arrastar a alça para baixo também.
    folha.addEventListener("click", (e) => { if (e.target === folha) folha.close(); });
    let y0 = null;
    alca.addEventListener("pointerdown", (e) => { y0 = e.clientY; if (alca.setPointerCapture) alca.setPointerCapture(e.pointerId); });
    alca.addEventListener("pointermove", (e) => {
      if (y0 == null) return;
      const dy = Math.max(0, e.clientY - y0);
      folha.style.transform = dy ? "translateY(" + dy + "px)" : "";
    });
    const soltar = (e) => {
      if (y0 == null) return;
      const dy = e.clientY - y0;
      y0 = null;
      folha.style.transform = "";
      if (dy > 80) folha.close();
    };
    alca.addEventListener("pointerup", soltar);
    alca.addEventListener("pointercancel", soltar);
    host.append(folha);
    return folha;
  }

  // ------------------------------------------------------------------ estado da tela
  const estados = new WeakMap();
  function estadoDe(host) {
    if (!estados.has(host)) estados.set(host, { aba: "tecnicas", filtro: "todas", busca: "", sel: null, salvo: { estado: "ok", texto: "salvo sozinho" }, origem: null });
    return estados.get(host);
  }
  const desktop = () => typeof window.matchMedia === "function" && window.matchMedia("(min-width: 75rem)").matches;

  // acoes: { deck(ids) → Promise, aprender(id) → Promise, treinar(instrutorId, aula, nome), kit(), voto(id, restricao),
  //          avisar(texto, tipo), runas }
  function renderizar(host, dados, acoes) {
    if (!host) return;
    const estado = estadoDe(host);
    host._dadosTecnicas = dados;
    host._acoesTecnicas = acoes || {};
    const folhaAberta = host.querySelector("dialog.tec-folha[open]");
    if (!dados) {
      // Sem dados: ou falta escolher o herói, ou a carga falhou (aí com "Tentar de novo").
      const aviso = html("div", "tec-erro-carga");
      const erro = acoes && acoes.erro;
      aviso.append(html("p", "tec-aviso", erro ? mensagemErro(erro) : "Escolha um personagem."));
      if (erro && acoes.recarregar) {
        aviso.setAttribute("role", "alert");
        aviso.append(botao("Tentar de novo", "tec-botao tec-tentar botao-contorno", () => acoes.recarregar()));
      }
      host.replaceChildren(aviso);
      return;
    }
    const ctx = { acoes: acoes || {}, salvo: estado.salvo };
    ctx.render = () => renderizar(host, host._dadosTecnicas, host._acoesTecnicas);
    ctx.atualizarGrade = () => ctx.preencherGrade && ctx.preencherGrade();
    ctx.abrir = (id, origem) => {
      estado.sel = id;
      estado.origem = origem && origem.dataset ? origem.dataset.id || id : id;
      if (desktop()) { ctx.render(); return; }
      mostrarFolha(host, dados, ctx, id);
    };
    ctx.vagaLivre = () => {
      estado.filtro = "todas";
      estado.aba = "tecnicas";
      ctx.render();
      const alvo = host.querySelector(".tec-carta[data-situacao=\"feito\"]");
      if (alvo && alvo.scrollIntoView) alvo.scrollIntoView({ block: "center", behavior: "smooth" });
      if (alvo) alvo.focus();
      if (ctx.acoes.avisar) ctx.acoes.avisar("Escolha uma técnica aprendida e toque em “Pôr no deck”.");
    };
    // Deck: muda na hora, salva sozinho e volta ao que era se a rede falhar.
    const salvarDeck = (novo) => {
      const antes = [...dados.deck];
      dados.deck = novo;
      estado.salvo = { estado: "salvando", texto: "salvando…" };
      ctx.render();
      const fim = Promise.resolve(ctx.acoes.deck ? ctx.acoes.deck(novo) : null);
      return fim.then(() => {
        estado.salvo = { estado: "ok", texto: "salvo sozinho" };
        const atual = host._dadosTecnicas || dados;
        renderizar(host, atual, host._acoesTecnicas);
      }).catch((erro) => {
        dados.deck = antes;
        estado.salvo = { estado: "erro", texto: "não salvou", tentar: novo };
        renderizar(host, dados, host._acoesTecnicas);
        if (ctx.acoes.avisar) ctx.acoes.avisar(mensagemErro(erro) + " O deck voltou ao que era.", "erro");
      });
    };
    // "Tentar de novo" (ao lado de "não salvou"): manda de novo o deck que não salvou.
    ctx.tentarDeNovo = estado.salvo.tentar ? () => salvarDeck(estado.salvo.tentar) : null;
    ctx.por = (id) => {
      if (noDeck(dados, id)) return null;
      if (dados.deck.length >= dados.limiteDeck) {
        if (ctx.acoes.avisar) ctx.acoes.avisar("Deck cheio (" + dados.deck.length + "/" + dados.limiteDeck + "): tire uma carta antes.", "erro");
        return null;
      }
      return salvarDeck([...dados.deck, id]);
    };
    ctx.tirar = (id) => salvarDeck(dados.deck.filter((x) => x !== id));
    ctx.soltarNaVaga = (id, i) => {
      const t = porId(dados, id);
      if (!t || !podeIrAoDeck(t)) {
        if (ctx.acoes.avisar) ctx.acoes.avisar("Só técnica aprendida entra no deck.", "erro");
        return null;
      }
      const novo = dados.deck.filter((x) => x !== id);
      if (i < novo.length) novo.splice(i, 1, id);
      else if (novo.length < dados.limiteDeck) novo.push(id);
      else return null;
      return salvarDeck(novo);
    };
    ctx.aprender = (id) => Promise.resolve(ctx.acoes.aprender ? ctx.acoes.aprender(id) : null);
    ctx.controleVoto = acoes && acoes.controleVoto ? (t) => acoes.controleVoto(t) : null;

    const raiz = html("div", "tec-hub");
    raiz.dataset.aba = estado.aba;
    if (!dados.usaTecnicas) raiz.dataset.semTecnicas = "true";

    // Cabeçalho do celular (como no mockup): voltar, retrato, nome, PE máximo, deck e círculo.
    const cabecalho = topo(dados, ctx);
    if (cabecalho) raiz.dataset.comTopo = "true";
    // Resumo do topo.
    const resumoTopo = html("div", "tec-resumo");
    if (dados.usaTecnicas) {
      [["Círculo", String(dados.circuloMax || 0)], ["Nível", String(dados.nivel || 1)]]
        .forEach(([k, v]) => { const s = html("span", "tec-conta"); s.append(document.createTextNode(k + " "), html("b", null, v)); resumoTopo.append(s); });
    }
    // Abas internas (celular e tablet). No desktop, as três colunas aparecem juntas.
    const n = todas(dados).length;
    const abas = html("div", "tec-abas");
    abas.setAttribute("role", "tablist");
    abas.setAttribute("aria-label", "Seções das técnicas");
    const ABAS = [["tecnicas", "Técnicas", n], ["trilha", "Trilha", null], ["mestres", "Mestres", (dados.instrutores || []).length]];
    const botoesAba = ABAS.map(([id, nome, conta]) => {
      const b = botao("", "tec-aba", () => { estado.aba = id; ctx.render(); const f = host.querySelector(".tec-aba[aria-selected=\"true\"]"); if (f) f.focus(); });
      b.setAttribute("role", "tab");
      b.id = "tec-aba-" + id;
      b.setAttribute("aria-selected", estado.aba === id ? "true" : "false");
      b.setAttribute("aria-controls", "tec-colunas");
      b.tabIndex = estado.aba === id ? 0 : -1;
      b.append(document.createTextNode(nome));
      if (conta != null) b.append(html("span", "tec-aba-n", String(conta)));
      return b;
    });
    abas.addEventListener("keydown", (e) => {
      const i = ABAS.findIndex(([id]) => id === estado.aba);
      const passo = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (!passo) return;
      e.preventDefault();
      estado.aba = ABAS[(i + passo + ABAS.length) % ABAS.length][0];
      ctx.render();
      const f = host.querySelector(".tec-aba[aria-selected=\"true\"]");
      if (f) f.focus();
    });
    abas.append(...botoesAba);

    const colunas = html("div", "tec-colunas");
    colunas.id = "tec-colunas";
    colunas.setAttribute("role", "tabpanel");
    colunas.setAttribute("aria-labelledby", "tec-aba-" + estado.aba);
    const esquerda = html("div", "tec-col tec-col-mao");
    const centro = html("div", "tec-col tec-col-centro");
    const direita = html("aside", "tec-col tec-col-detalhe");
    direita.setAttribute("aria-label", "Detalhe da técnica");

    if (dados.usaTecnicas) {
      esquerda.append(mao(dados, estado, ctx));
      centro.append(trilha(dados, ctx));
      const arq = trilhaArquetipo(dados, ctx);
      if (arq) centro.append(arq);
      centro.append(grade(dados, estado, ctx));
    } else {
      const aviso = html("section", "tec-sem");
      aviso.dataset.naAba = "tecnicas trilha";
      aviso.append(html("p", "tec-aviso", "Esta ficha não usa técnicas (sem Via nem reserva de energia, ou traço Nulo). Os mestres ainda ensinam habilidades."));
      centro.append(aviso);
      const arq = trilhaArquetipo(dados, ctx);
      if (arq) centro.append(arq);
    }
    esquerda.append(mestres(dados, ctx));
    const pod = poderes(dados);
    if (pod) esquerda.append(pod);

    // Painel do detalhe (desktop): a selecionada, ou a primeira da mão, ou a primeira da grade.
    const lista = todas(dados);
    const escolhida = porId(dados, estado.sel) || porId(dados, dados.deck[0]) || lista[0];
    if (dados.usaTecnicas && escolhida) {
      direita.append(html("p", "tec-rotulo tec-det-cab", "Detalhe da técnica"));
      direita.append(detalhe(escolhida, dados, ctx, false));
    } else {
      direita.append(html("p", "tec-aviso", dados.usaTecnicas ? "Escolha uma técnica para ver o detalhe." : ""));
    }
    colunas.append(esquerda, centro, direita);

    const srd = html("p", "tec-srd");
    srd.append(document.createTextNode("Regras: SRD 5.2.1 · CC BY 4.0 · "));
    const link = html("a", null, "créditos");
    link.href = "#credito-srd";
    srd.append(link);

    if (cabecalho) raiz.append(cabecalho);
    raiz.append(resumoTopo, abas, colunas, srd);
    // A folha (<dialog>) nunca sai do lugar: um <dialog> modal tirado do DOM perde o fundo escuro, o foco
    // preso e a camada de cima, e volta como um bloco solto embaixo da barra. Só o resto é trocado.
    const folha = host.querySelector("dialog.tec-folha");
    Array.from(host.children).forEach((no) => { if (no !== folha) no.remove(); });
    host.prepend(raiz);
    host.classList.add("tecnicas-hub");
    // Folha aberta continua aberta com os dados novos (depois de aprender ou pôr no deck).
    if (folhaAberta && estado.sel && !desktop()) mostrarFolha(host, dados, ctx, estado.sel);
  }

  const dentroDe = (pai, no) => { for (let n = no; n; n = n.parentNode) if (n === pai) return true; return false; };
  function mostrarFolha(host, dados, ctx, id) {
    const t = porId(dados, id);
    if (!t) return;
    const folha = folhaDe(host);
    const corpo = folha.querySelector(".tec-folha-corpo");
    // Re-renderizar com a folha aberta (pôr ou tirar do deck, aprender) troca só o conteúdo:
    // a folha continua modal, na mesma rolagem e com o foco no mesmo botão.
    const jaAberta = folha.open;
    const rolagem = corpo.scrollTop || 0;
    const ativo = document.activeElement;
    const chave = jaAberta && ativo && dentroDe(folha, ativo) && ativo.dataset ? ativo.dataset.foco : null;
    ctx.fecharDetalhe = () => folha.close();
    corpo.replaceChildren(detalhe(t, dados, ctx, true));
    ctx.fecharDetalhe = null;
    if (!jaAberta) abrirFolha(host, folha);
    corpo.scrollTop = jaAberta ? rolagem : 0;
    const alvo = (chave && corpo.querySelector("[data-foco=\"" + chave + "\"]")) || corpo.querySelector(".fechar-detalhe");
    if (alvo && alvo.focus) alvo.focus({ preventScroll: true });
  }
  // Voltar do celular fecha a folha (em vez de sair do site): um passo no histórico enquanto ela está aberta.
  function abrirFolha(host, folha) {
    const estado = estadoDe(host);
    const h = window.history;
    const comHistorico = !!(h && h.pushState && window.addEventListener);
    let porVoltar = false;
    const aoVoltar = () => { porVoltar = true; if (folha.open) folha.close(); };
    folha.onclose = () => {
      if (comHistorico) {
        window.removeEventListener("popstate", aoVoltar);
        if (!porVoltar && h.state && h.state.rpgTecFolha) h.back();
      }
      // Foco volta para a carta que abriu.
      const sel = "[data-id=\"" + estado.origem + "\"]";
      const volta = host.querySelector(".tec-carta" + sel) || host.querySelector(".tec-mao-carta" + sel);
      if (volta && volta.focus) volta.focus();
    };
    if (folha.showModal) folha.showModal();
    else folha.open = true;
    if (comHistorico) {
      h.pushState({ rpgTecFolha: true }, "");
      window.addEventListener("popstate", aoVoltar);
    }
  }

  window.rpgTecnicas = {
    renderizar,
    mensagemErro, pecas: { glifo, GLIFOS, carta, resumo, quadroRegra, detalhe, medalha, figura, rotuloAria, textoBusca, destacar },
  };
})();
